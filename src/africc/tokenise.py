"""``africc tokenise`` — tokenise the extracted corpus with the Gemma-4 tokenizer.

Matches the corpus recipe: ``add_special_tokens=False`` plus a single appended EOS
per document, documents under the minimum character length skipped. Writes parquet
shards of ``{id, language, input_ids, n_tokens}`` plus a tokenise_stats.json with
the per-language token mix — the numbers the paper reports.
"""
from __future__ import annotations

import glob
import json
import os
import time
from collections import Counter

SHARD_DOCS = 50000
MIN_CHARS = 300


def _iter_corpus(in_dir):
    paths = sorted(glob.glob(os.path.join(in_dir, "*.jsonl")))
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    yield json.loads(ln)
                except Exception:  # noqa: BLE001
                    continue


def run(args) -> int:
    import pyarrow as pa
    import pyarrow.parquet as pq
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.tokeniser)
    eos = tok.eos_token_id
    os.makedirs(args.out, exist_ok=True)

    by_lang = Counter()
    n_in = n_kept = n_tokens = 0
    shard = []
    shard_idx = 0
    t0 = time.time()

    def flush():
        nonlocal shard, shard_idx
        if not shard:
            return
        tbl = pa.table({
            "id": [r["id"] for r in shard],
            "language": [r["language"] for r in shard],
            "input_ids": [r["input_ids"] for r in shard],
            "n_tokens": [r["n_tokens"] for r in shard],
        })
        pq.write_table(tbl, os.path.join(args.out, f"tokens_{shard_idx:05d}.parquet"),
                       compression="zstd")
        shard_idx += 1
        shard = []

    for rec in _iter_corpus(args.in_dir):
        n_in += 1
        text = (rec.get("text") or "").strip()
        if len(text) < MIN_CHARS:
            continue
        ids = tok(text, add_special_tokens=False).input_ids
        if eos is not None:
            ids = ids + [eos]
        lang = rec.get("language") or "und"
        shard.append({"id": rec.get("id"), "language": lang,
                      "input_ids": ids, "n_tokens": len(ids)})
        by_lang[lang] += len(ids)
        n_kept += 1
        n_tokens += len(ids)
        if len(shard) >= SHARD_DOCS:
            flush()
        if n_in % 5000 == 0:
            print(f"  {n_in:,} in | kept {n_kept:,} | {n_tokens:,} tokens | "
                  f"{n_in/max(1e-9, time.time()-t0):.0f} doc/s", flush=True)
    flush()

    stats = {"tokeniser": args.tokeniser, "docs_in": n_in, "docs_kept": n_kept,
             "tokens_total": n_tokens, "n_languages": len(by_lang),
             "by_language_tokens": dict(by_lang.most_common())}
    with open(os.path.join(args.out, "tokenise_stats.json"), "w") as fh:
        json.dump(stats, fh, indent=1)
    print(f"tokenise done: {n_kept:,} docs / {n_tokens:,} tokens / "
          f"{len(by_lang)} languages -> {args.out}", flush=True)
    return 0
