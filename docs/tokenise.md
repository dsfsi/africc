# `africc tokenise`

Tokenise the extracted corpus with the Gemma-4 tokenizer.

Each document is tokenised with `add_special_tokens=False` plus a single appended
EOS — the exact recipe behind the AfriCC token counts. Documents under the
minimum character length are skipped. Output is parquet shards plus a per-language
token-count summary.

```bash
africc tokenise --input ./corpus --output ./tokens --tokeniser google/gemma-4-E2B
# short flags:
africc tokenise -i ./corpus -o ./tokens
```

Needs the tokenise extra: `pip install "africc[tokenise]"`.

## Arguments

| flag | aliases | type / default | required | description |
|---|---|---|---|---|
| `--input` | `-i`, `--in` | path | **yes** | Directory of corpus JSONL from `extract` (reads every `*.jsonl`; each line needs `text` and, ideally, `language`). |
| `--output` | `-o`, `--out` | path | **yes** | Output directory for token shards (`tokens_NNNNN.parquet`) + `tokenise_stats.json`. |
| `--tokeniser` | | HF id, `google/gemma-4-E2B` | no | Hugging Face tokenizer id. The corpus recipe uses the Gemma-4 tokenizer; override only to compare tokenizers. |
| `--config` | | path | no | TOML defaults for `tokeniser` (see [`examples/africc.toml`](../examples/africc.toml)). Command-line flags override it. |

## Fixed behaviour (matches the corpus recipe)

- `add_special_tokens=False`, then one EOS id appended per document.
- Documents shorter than **300 characters** are skipped (same gate as `extract`),
  so counts stay consistent if `extract` cleaning was skipped upstream.
- Language is taken from each record's `language` field (`und` if missing).

## Output

`<output>/tokens_NNNNN.parquet` — columns `id`, `language`, `input_ids` (list of
int token ids), `n_tokens`. Shards roll over every 50,000 documents.

`<output>/tokenise_stats.json`:

```json
{"tokeniser": "google/gemma-4-E2B", "docs_in": N, "docs_kept": N,
 "tokens_total": N, "n_languages": N, "by_language_tokens": {"som": 1527, ...}}
```

## Notes

- Some tokenizers are gated on the Hugging Face Hub; you may need to accept the
  model's terms and set `HF_TOKEN` the first time.
- Token ids are int32-compatible (Gemma-4's vocab is ~262K).
