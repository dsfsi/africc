# `africc sources` — reproducibility manifest

AfriCC is built from six corpus sources and three models, each **pinned to a
definite version**. The pins live in [`sources.toml`](../sources.toml) (shipped
inside the package) and are printed by:

```bash
africc sources          # human-readable, with load_dataset snippets
africc sources --json   # machine-readable
```

## Models

| model | repo | role |
|---|---|---|
| AfroLID | `UBC-NLP/afrolid_1.5` | LID (African-language transformer classifier) |
| GlotLID | `cis-lmu/glotlid` | LID (fastText, 2000+ languages) |
| tokeniser | `google/gemma-4-E2B` | tokeniser for the token counts |
| topic classifier | `dsfsi/africc-topic-classifier` | AfroXLMR-base fine-tuned on MasakhaNEWS |

Each is pinned by commit revision in `sources.toml`; `extract` takes the LID pins
on the command line as `--lid name:repo@rev`.

## Corpus sources

| source | how to get it |
|---|---|
| **AfriCC** (our crawl) | gated index `dsfsi/africc` → reconstruct with `africc populate · extract · tokenise` |
| FineWeb-2 | `HuggingFaceFW/fineweb-2` at the pinned revision |
| MADLAD-400 (clean) | `allenai/MADLAD-400` at the pinned revision |
| HPLT v2 (cleaned) | `HPLT/HPLT2.0_cleaned` at the pinned revision |
| WURA | `castorini/wura` at the pinned revision |
| GlotCC-v1 | `cis-lmu/GlotCC-V1` at the pinned revision |

Only the AfriCC crawl is released as an index here. The other five are external
corpora — `africc sources` prints the exact `load_dataset(..., revision=...)` call
for each; africc does not redistribute them.

## A note on the pins

The dataset revisions were resolved on 2026-12-06 (each repo's `main` at that
date). The original harvest did not record per-dataset revision SHAs, so these pin
the corpus to a definite, reproducible version going forward — they are not
guaranteed byte-identical to the harvest-time snapshot. If you need exact-snapshot
reproduction, cross-check the project's data-quality ledger before relying on them.
