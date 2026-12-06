# africc

Rebuild the **AfriCC** African Common Crawl corpus from released indices.

AfriCC is a cleaned, language-identified Common Crawl corpus for African
languages. We **do not redistribute the crawled text**. Instead we release, per
document, its Common Crawl **WARC pointer** (`warc_filename` + byte offset +
length + `crawl` id) and this tool; you re-fetch the exact records from Common
Crawl and reproduce the corpus locally — the index and the released artifact are
the same object.

Two reasons for releasing indices rather than text:

- **Ethics/safety.** Re-shipping raw web text would redistribute whatever
  personal data, unvetted, or sensitive content the pages contain. Keeping the
  release to pointers + code means each user fetches the content themselves,
  under their own responsibility, and we are not the redistributor.
- **Per-source licences.** AfriCC integrates several upstream corpora, each under
  its own terms; some do not permit us to redistribute their text. Document ids
  and provenance are retained so a source's documents can be filtered on request,
  and the datacard states the governing terms per source.

```
pip install africc            # core (populate)
pip install "africc[all]"     # + language ID and tokenisation
```

## Usage

```bash
# 1. Fetch the WARC records named in the released index (byte-range, resumable).
africc populate \
  --urls africc-urls.parquet \
  --output ./raw --workers 16 --resume

# 2. Extract clean African-language text (trafilatura + two-model LID + dedup).
africc extract --input ./raw --output ./corpus \
  --lid afrolid:UBC-NLP/afrolid_1.5@34d2292 \
  --lid glotlid:cis-lmu/glotlid@85cd671 \
  --accept any-african \
  --pivots eng,fra,por,ara,arb \
  --clean --min-chars 300 \
  --alpha-ratio 0.45 \
  --dedup content-hash

# 3. Tokenise with the Gemma-4 tokenizer.
africc tokenise --input ./corpus \
  --output ./tokens \
  --tokeniser google/gemma-4-E2B
```

Every command takes `-i`/`--input` (alias `--in`), `-o`/`--output` (alias
`--out`), and `--config <file.toml>` to supply the knobs from a file (command-line
flags override it). See [`examples/africc.toml`](examples/africc.toml).

## Documentation

Per-command reference, with every argument explained:

- [`docs/populate.md`](docs/populate.md) — fetch WARC records
- [`docs/extract.md`](docs/extract.md) — HTML → clean African text (LID, dedup)
- [`docs/tokenise.md`](docs/tokenise.md) — Gemma-4 tokenisation
- [`docs/sources.md`](docs/sources.md) — pinned data/model versions (`africc sources`)
- [`docs/ethics-and-licensing.md`](docs/ethics-and-licensing.md) — release model, ethics/PII, licensing, takedown

## Reproducing the full corpus

AfriCC = the AfriCC crawl (released here as a gated WARC-pointer index) + five
external corpora (FineWeb-2, MADLAD-400, HPLT-v2, WURA, GlotCC-v1), all pinned to
definite versions. Print the manifest, with a `load_dataset(..., revision=…)`
snippet per external source:

```bash
africc sources           # or: africc sources --json
```

Rebuild only part of the corpus by language and/or source:

```bash
africc populate --urls africc-urls.parquet --output ./raw --languages hau,yor --sources africc
```

## What each stage does

| stage | input | output | notes |
|---|---|---|---|
| `populate` | released index parquet | `raw/raw_*.jsonl` (`{id, url, crawl, html}`) | one HTTP Range request per record; bounded retries + backoff that honour `Retry-After`. Keep `--workers ≤ 24` — Common Crawl's CloudFront throttles higher concurrency with HTTP 403, which *lowers* throughput. `--resume` skips records already fetched. |
| `extract` | `raw/` | `corpus/corpus.jsonl` + `extract_stats.json` | trafilatura main-content extraction; `--min-chars` and `--alpha-ratio` filters; **AfroLID + GlotLID** two-model LID with the `any-african` acceptance rule; pivot languages dropped; `content-hash` dedup (md5 of the first 600 chars). |
| `tokenise` | `corpus/` | `tokens/tokens_*.parquet` + `tokenise_stats.json` | Gemma-4 tokenizer, `add_special_tokens=False` plus one appended EOS per document; per-language token mix. |

## Reproducibility

Language-ID models are pinned by revision in the `--lid` flags so a run is
reproducible against exact model versions:

- **AfroLID** — [`UBC-NLP/afrolid_1.5`](https://huggingface.co/UBC-NLP/afrolid_1.5)
  (transformer classifier; African-language labels only).
- **GlotLID** — [`cis-lmu/glotlid`](https://huggingface.co/cis-lmu/glotlid)
  (fastText; `iso639-3_script` labels, script tag stripped).

The `any-african` rule keeps a document when either model names an African
language (with a dialect/macrolanguage overlay for close varieties such as
zul↔xho, run↔kin, aka↔twi↔fat). Pivot languages (English/French/Portuguese/
Arabic) are **dropped** here — they are the separate pivot track, not
African-language content.

## Design notes

- **Byte-range, not whole-WARC.** Records are scattered sparsely across WARC
  files, so `africc populate` fetches each record with a single HTTP Range
  request rather than downloading whole WARC files.
- **Indices, not text.** The release is WARC pointers + code + (separately) the
  human annotations keyed to document ids.

## License

Apache-2.0. See [LICENSE](LICENSE). Note that the **re-fetched Common Crawl
content** remains subject to Common Crawl's terms of use and the originating
sites' rights; this license covers the `africc` code only.

## Citation

If you use AfriCC, please cite the corpus paper (see the project page). This
repository is maintained by the [Data Science for Social Impact](https://dsfsi.github.io/)
group at the University of Pretoria.
