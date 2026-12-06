# `africc extract`

Turn fetched HTML into clean, language-identified African-language text.

Per record the stage runs: trafilatura main-content extraction → length/alpha
filters → two-model LID (AfroLID + GlotLID) with the `any-african` acceptance
rule → pivot-language drop → content-hash dedup.

```bash
africc extract --input ./raw --output ./corpus \
  --lid afrolid:UBC-NLP/afrolid_1.5@34d2292 \
  --lid glotlid:cis-lmu/glotlid@85cd671 \
  --accept any-african --pivots eng,fra,por,ara,arb \
  --clean --min-chars 300 --alpha-ratio 0.45 --dedup content-hash
```

Needs the LID extra: `pip install "africc[lid]"`.

## Arguments

| flag | aliases | type / default | required | description |
|---|---|---|---|---|
| `--input` | `-i`, `--in` | path | **yes** | Directory of raw HTML shards from `populate` (`raw_*.jsonl`). |
| `--output` | `-o`, `--out` | path | **yes** | Output directory for the corpus (`corpus.jsonl` + `extract_stats.json`). |
| `--lid` | | `name:repo@rev`, repeatable | **yes** (both) | A LID model. Give **two**: `afrolid:…` and `glotlid:…`. The `@rev` pins the model revision for reproducibility; omit it to use the latest. |
| `--accept` | | `any-african` | no | Acceptance rule. `any-african`: keep a document if **either** model names an African language (dialect/macrolanguage overlay applied). |
| `--pivots` | | csv, `eng,fra,por,ara,arb` | no | Pivot languages to **drop**. Pivot (non-African) text is the separate pivot track, not African-language corpus content. |
| `--clean` | | flag, off | no | Run trafilatura extraction plus the `--min-chars` and `--alpha-ratio` filters. Without it, the raw HTML body is passed through (not recommended). |
| `--min-chars` | | int, `300` | no | Drop documents with fewer than this many characters (after extraction). |
| `--alpha-ratio` | | float, `0.45` | no | Drop documents whose fraction of alphabetic characters is below this (filters menus, number dumps, markup noise). |
| `--dedup` | | `content-hash` \| `none`, `content-hash` | no | `content-hash`: drop repeats by md5 of the first 600 characters, across the whole run. `none`: keep all. |
| `--config` | | path | no | TOML defaults for any of the above (see [`examples/africc.toml`](../examples/africc.toml)). Command-line flags override it. |

## The two models and the `any-african` rule

- **AfroLID** (`UBC-NLP/afrolid_1.5`) — transformer classifier; emits
  African-language labels only.
- **GlotLID** (`cis-lmu/glotlid`) — fastText over ~2000 world languages; its
  `iso639-3_script` labels have the script tag stripped (`swh_Latn` → `swh`).

A document is **kept** when either model names an African language; the recorded
`language` prefers the AfroLID label. A dialect/macrolanguage overlay treats close
varieties as agreement (zul↔xho, run↔kin, sot↔nso↔tsn, aka↔twi↔fat, bam↔dyu,
swh↔swc, efi↔ibo). Pivot labels (`--pivots`) are dropped even if a model also
proposes an African one. Model weights download on first use and are cached; set
`HF_HUB_OFFLINE=1` to use a warm cache, `AFRICC_LID_DEVICE=cpu|cuda[:N]` to pick
the device (default: CUDA if available).

## Output

`<output>/corpus.jsonl` — one kept document per line:

```json
{"id": "...", "url": "...", "crawl": "...", "language": "som", "source": "africc",
 "text": "…clean text…", "afrolid": "som", "glotlid": "som", "glotlid_prob": 0.98}
```

`<output>/extract_stats.json` — counts for the run: `docs_in`, `extracted`,
`dropped_short_or_nonalpha`, `dropped_pivot`, `dropped_non_african`,
`dropped_duplicate`, `kept`, plus the settings used.
