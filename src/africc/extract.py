"""``africc extract`` — HTML → clean African-language text.

Pipeline, per raw record:
  1. trafilatura main-content extraction (drops nav/boilerplate/ads).
  2. clean filters: minimum character length, minimum alphabetic ratio.
  3. two-model LID (AfroLID + GlotLID), ``any-african`` acceptance; pivot
     languages (eng/fra/por/ara/arb by default) are dropped — they are the
     separate pivot track, not African-language content.
  4. content-hash dedup (md5 of the first 600 characters) across the run.

Writes one JSONL corpus with ``{id, url, crawl, language, source, text,
afrolid, glotlid, glotlid_prob}`` per kept document, plus an extract_stats.json.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import time

from .lid import Consensus, ModelSpec

_ALPHA = re.compile(r"[^\W\d_]", re.UNICODE)


def _alpha_ratio(text: str) -> float:
    if not text:
        return 0.0
    return sum(1 for ch in text if _ALPHA.match(ch)) / len(text)


def _iter_raw(in_dir):
    for shard in sorted(glob.glob(os.path.join(in_dir, "raw_*.jsonl"))):
        with open(shard, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    yield json.loads(ln)
                except Exception:  # noqa: BLE001
                    continue


def run(args) -> int:
    import trafilatura

    lids = {}
    for spec in args.lid:
        ms = ModelSpec.parse(spec)
        lids[ms.name] = ms
    if "afrolid" not in lids or "glotlid" not in lids:
        raise SystemExit("extract needs both --lid afrolid:… and --lid glotlid:…")
    consensus = Consensus(lids["afrolid"], lids["glotlid"])

    pivots = {p.strip().lower() for p in args.pivots.split(",") if p.strip()}
    os.makedirs(args.out, exist_ok=True)
    out_path = os.path.join(args.out, "corpus.jsonl")

    seen = set()
    n_in = n_text = n_short = n_pivot = n_notaf = n_dup = n_kept = 0
    t0 = time.time()
    with open(out_path, "w", encoding="utf-8") as out:
        for rec in _iter_raw(args.in_dir):
            n_in += 1
            html = rec.get("html")
            if not html:
                continue
            text = trafilatura.extract(html, include_comments=False,
                                       include_tables=False, favor_precision=True) if args.clean else html
            if not text:
                continue
            text = text.strip()
            n_text += 1
            if args.clean:
                if len(text) < args.min_chars:
                    n_short += 1
                    continue
                if _alpha_ratio(text) < args.alpha_ratio:
                    n_short += 1
                    continue
            pred = consensus.predict(text)
            if pred.language in pivots or (pred.afrolid in pivots) or (pred.glotlid in pivots):
                n_pivot += 1
                continue
            if args.accept == "any-african" and not pred.accepted:
                n_notaf += 1
                continue
            if args.dedup == "content-hash":
                h = hashlib.md5(text[:600].encode("utf-8", "ignore")).hexdigest()
                if h in seen:
                    n_dup += 1
                    continue
                seen.add(h)
            out.write(json.dumps({
                "id": rec.get("id"), "url": rec.get("url"), "crawl": rec.get("crawl"),
                "language": pred.language, "source": "africc", "text": text,
                "afrolid": pred.afrolid, "glotlid": pred.glotlid,
                "glotlid_prob": pred.glotlid_prob,
            }, ensure_ascii=False) + "\n")
            n_kept += 1
            if n_in % 1000 == 0:
                print(f"  {n_in:,} in | kept {n_kept:,} | "
                      f"{n_in/max(1e-9, time.time()-t0):.1f} doc/s", flush=True)

    stats = {"docs_in": n_in, "extracted": n_text, "dropped_short_or_nonalpha": n_short,
             "dropped_pivot": n_pivot, "dropped_non_african": n_notaf,
             "dropped_duplicate": n_dup, "kept": n_kept,
             "pivots": sorted(pivots), "accept": args.accept, "dedup": args.dedup,
             "min_chars": args.min_chars, "alpha_ratio": args.alpha_ratio}
    with open(os.path.join(args.out, "extract_stats.json"), "w") as fh:
        json.dump(stats, fh, indent=1)
    print(f"extract done: kept {n_kept:,}/{n_in:,} -> {out_path}", flush=True)
    return 0
