"""``africc populate`` — byte-range-fetch WARC records from the released index.

The released index (``africc-urls.parquet``) carries, per document, the Common
Crawl WARC pointer: ``warc_filename`` + ``warc_record_offset`` +
``warc_record_length`` (+ ``url`` and ``crawl``). For each row we issue a single
HTTP Range request against ``data.commoncrawl.org`` and parse exactly that one
record — no whole-WARC download, no re-fetch of the origin site.

Common Crawl's CloudFront throttles sustained per-IP load with HTTP 403. We mirror
``cc-downloader``'s politeness: bounded retries with exponential backoff + jitter,
honouring ``Retry-After``. Keep ``--workers`` modest (≤ 24); higher concurrency
trips the 403 wall and *lowers* throughput.
"""
from __future__ import annotations

import io
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

USER_AGENT = "africc/1.0 cc-warc-fetcher (+https://github.com/dsfsi/africc)"
WARC_BASE = "https://data.commoncrawl.org"
_RETRY_STATUS = {403, 429, 500, 502, 503, 504}
SHARD_DOCS = 10000

DEFAULT_INDEX_REPO = "dsfsi/africc"
DEFAULT_INDEX_FILE = "africc-urls.parquet"


def _resolve_index(urls):
    """Return a local parquet path. ``urls`` may be a local file, an HF dataset id
    (``dsfsi/africc`` or ``dsfsi/africc/sub/file.parquet``), an ``hf://`` URL, or
    None — in which case the released default index is downloaded from the Hub."""
    if urls and os.path.exists(urls):
        return urls
    repo, filename = DEFAULT_INDEX_REPO, DEFAULT_INDEX_FILE
    if urls:
        s = urls[len("hf://datasets/"):] if urls.startswith("hf://datasets/") else urls
        s = s[len("hf://"):] if s.startswith("hf://") else s
        parts = s.strip("/").split("/")
        if s.endswith(".parquet") and len(parts) >= 3:
            repo, filename = "/".join(parts[:2]), "/".join(parts[2:])
        elif len(parts) == 2:
            repo = s
        else:
            raise SystemExit(f"--urls: not a local file or HF dataset id: {urls!r}")
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        raise SystemExit("resolving the index from the Hugging Face Hub needs "
                         "huggingface_hub (pip install huggingface_hub), or pass a "
                         "local --urls parquet path")
    print(f"resolving index {repo}/{filename} from the Hugging Face Hub ...", flush=True)
    return hf_hub_download(repo_id=repo, filename=filename, repo_type="dataset")


def _fetch_one(row, timeout=60, retries=6):
    """Range-fetch one WARC record. Returns (html|None, error|None)."""
    import requests
    from warcio.archiveiterator import ArchiveIterator

    off = int(row["warc_record_offset"])
    length = int(row["warc_record_length"])
    url = f"{WARC_BASE}/{row['warc_filename']}"
    headers = {"User-Agent": USER_AGENT, "Range": f"bytes={off}-{off + length - 1}"}
    r, last_err = None, None
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, headers=headers, timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            last_err, r = f"{type(exc).__name__}: {exc}", None
        else:
            if r.status_code in (200, 206):
                break
            last_err = f"HTTP {r.status_code}"
            if r.status_code not in _RETRY_STATUS:
                return None, last_err
        if attempt < retries:
            wait = min(15.0, 0.75 * (2 ** attempt)) + random.random()
            if r is not None and r.headers.get("Retry-After"):
                try:
                    wait = max(wait, float(r.headers["Retry-After"]))
                except ValueError:
                    pass
            time.sleep(min(wait, 20.0))
    if r is None or r.status_code not in (200, 206):
        return None, last_err or "retries exhausted"
    try:
        for rec in ArchiveIterator(io.BytesIO(r.content)):
            if rec.rec_type != "response":
                continue
            ctype = (rec.http_headers.get_header("Content-Type") if rec.http_headers else "") or ""
            if "html" not in ctype.lower() and "text/" not in ctype.lower():
                return None, f"non-html: {ctype}"
            return rec.content_stream().read().decode("utf-8", errors="replace"), None
    except Exception as exc:  # noqa: BLE001
        return None, f"warc parse: {type(exc).__name__}: {exc}"
    return None, "no response record"


def _csv_set(value):
    if not value:
        return None
    return {v.strip() for v in value.split(",") if v.strip()}


def _rows(urls_path, languages=None, sources=None):
    import pyarrow.parquet as pq
    import pyarrow.compute as pc
    need = ["warc_filename", "warc_record_offset", "warc_record_length"]
    tbl = pq.read_table(urls_path)
    cols = set(tbl.column_names)
    missing = [c for c in need if c not in cols]
    if missing:
        raise SystemExit(f"index {urls_path} is missing columns: {missing}")

    langs, srcs = _csv_set(languages), _csv_set(sources)
    if langs:
        if "language" not in cols:
            raise SystemExit("--languages given but the index has no 'language' column")
        tbl = tbl.filter(pc.is_in(tbl.column("language"), value_set=pa_array(langs)))
    if srcs:
        if "source" not in cols:
            raise SystemExit("--sources given but the index has no 'source' column")
        tbl = tbl.filter(pc.is_in(tbl.column("source"), value_set=pa_array(srcs)))

    keep = [c for c in ("id", "url", "crawl", "language", "source", *need) if c in cols]
    return tbl.select(keep).to_pylist()


def pa_array(values):
    import pyarrow as pa
    return pa.array(sorted(values))


def _doc_id(row):
    return str(row.get("id") or row.get("url") or
               f"{row['warc_filename']}:{row['warc_record_offset']}")


def run(args) -> int:
    index_path = _resolve_index(getattr(args, "urls", None))
    rows = _rows(index_path, getattr(args, "languages", None), getattr(args, "sources", None))
    if getattr(args, "languages", None) or getattr(args, "sources", None):
        print(f"populate: filtered index to {len(rows):,} rows "
              f"(languages={args.languages or 'all'}, sources={args.sources or 'all'})",
              flush=True)
    os.makedirs(args.out, exist_ok=True)
    done_path = os.path.join(args.out, "_done.txt")
    done = set()
    if args.resume and os.path.exists(done_path):
        with open(done_path) as fh:
            done = {ln.strip() for ln in fh if ln.strip()}
    todo = [r for r in rows if _doc_id(r) not in done]
    print(f"populate: {len(rows):,} records, {len(todo):,} to fetch "
          f"({len(done):,} already done) · {args.workers} workers", flush=True)
    if args.workers > 24:
        print("  NOTE: >24 workers trips Common Crawl's 403 wall; capping politeness is advised.",
              flush=True)

    shard_idx = _next_shard(args.out)
    writer = _ShardWriter(args.out, shard_idx)
    done_fh = open(done_path, "a")
    ok = err = 0
    t0 = time.time()
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(_fetch_one, r): r for r in todo}
            for i, fut in enumerate(as_completed(futs), 1):
                row = futs[fut]
                html, error = fut.result()
                did = _doc_id(row)
                if html:
                    writer.write({"id": did, "url": row.get("url"),
                                  "crawl": row.get("crawl"), "html": html})
                    ok += 1
                else:
                    err += 1
                done_fh.write(did + "\n")
                if i % 500 == 0:
                    done_fh.flush()
                    print(f"  {i:,}/{len(todo):,} | ok {ok:,} err {err:,} | "
                          f"{i/max(1e-9, time.time()-t0):.1f} rec/s", flush=True)
    finally:
        writer.close()
        done_fh.close()
    print(f"populate done: {ok:,} html, {err:,} failed -> {args.out}", flush=True)
    return 0


class _ShardWriter:
    def __init__(self, out, start_idx):
        self.out, self.idx, self.n, self.fh = out, start_idx, 0, None
        self._open()

    def _open(self):
        self.fh = open(os.path.join(self.out, f"raw_{self.idx:05d}.jsonl"), "w", encoding="utf-8")

    def write(self, rec):
        self.fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.n += 1
        if self.n >= SHARD_DOCS:
            self.fh.close()
            self.idx += 1
            self.n = 0
            self._open()

    def close(self):
        if self.fh:
            self.fh.close()


def _next_shard(out):
    import glob
    existing = glob.glob(os.path.join(out, "raw_*.jsonl"))
    return len(existing)
