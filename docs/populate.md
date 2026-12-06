# `africc populate`

Byte-range-fetch the WARC records named in a released AfriCC index.

The index (`africc-urls.parquet`) holds, per document, its Common Crawl WARC
pointer. For each row `populate` issues **one HTTP Range request** against
`https://data.commoncrawl.org` and parses exactly that record — no whole-WARC
download, no re-fetch of the origin site. HTML bodies are written as JSONL shards.

```bash
africc populate --urls africc-urls.parquet --output ./raw --workers 16 --resume
# short flags:
africc populate -u africc-urls.parquet -o ./raw --workers 16 --resume
```

## Arguments

| flag | aliases | type / default | required | description |
|---|---|---|---|---|
| `--urls` | `-u` | path / HF id | no | Index of WARC pointers: a local parquet, an HF dataset id (e.g. `dsfsi/africc`), or an `hf://datasets/<repo>/<file>.parquet` URL. **Default:** download `dsfsi/africc` from the Hugging Face Hub (needs access while the dataset is gated/private). |
| `--output` | `-o`, `--out` | path | **yes** | Output directory for the raw HTML shards (`raw_NNNNN.jsonl`). Created if absent. |
| `--workers` | | int, `16` | no | Concurrent fetchers. **Keep ≤ 24** — Common Crawl's CloudFront throttles higher concurrency with HTTP 403, which *lowers* throughput. |
| `--languages` | | csv, all | no | Only fetch these ISO-639-3 codes, e.g. `hau,yor`. Filters the index on its `language` column before fetching. |
| `--sources` | | csv, all | no | Only fetch these sources, e.g. `africc`. Filters the index on its `source` column before fetching. |
| `--resume` | | flag, off | no | Skip records already fetched, read from `<output>/_done.txt`. Safe to re-run after an interruption. |
| `--config` | | path | no | TOML file supplying defaults for `workers` / `resume` (see [`examples/africc.toml`](../examples/africc.toml)). Command-line flags override it. |

## Selective reconstruction

To rebuild only part of the corpus, filter by language and/or source — the index
carries `language` and `source` columns:

```bash
# only Hausa and Yoruba, AfriCC source
africc populate --urls africc-urls.parquet --output ./raw \
  --languages hau,yor --sources africc
```

External sources (HPLT, MADLAD-400, WURA, GlotCC-v1, FineWeb-2) are **not** in this
index — they are obtained from their own upstream releases at the versions pinned
in the sources manifest; see the repo README.

## Required columns in the index

The parquet must contain at least:

| column | meaning |
|---|---|
| `warc_filename` | WARC file path on `data.commoncrawl.org` |
| `warc_record_offset` | byte offset of the record |
| `warc_record_length` | byte length of the record |

Optional, carried through to the output when present: `id`, `url`, `crawl`.
If `id` is absent, a stable id is derived from `warc_filename:offset`.

## Output

`<output>/raw_NNNNN.jsonl` — one JSON object per fetched record:

```json
{"id": "...", "url": "https://…", "crawl": "CC-MAIN-2025-51", "html": "<!doctype html>…"}
```

Shards roll over every 10,000 records. `<output>/_done.txt` records every
attempted id (success or failure) for `--resume`.

## Politeness and failures

Each record is retried with exponential backoff + jitter on transient statuses
(403/429/5xx), honouring any `Retry-After` header — the same politeness as Common
Crawl's `cc-downloader`. A record that still fails after retries is counted as an
error and skipped (its id is still written to `_done.txt` so `--resume` won't
retry it forever); the run continues. Non-HTML records are skipped.

## Notes

- Running from AWS `us-east-1` is free; from other networks you pay egress on
  ~tens of KB per record.
- Fetching is network-bound, so the practical ceiling is the 403 wall, not CPU.
  If you see rising 403s, lower `--workers`.
