"""``africc`` command-line interface: populate · extract · tokenise.

    africc populate --urls africc-urls.parquet --output ./raw --workers 16 --resume
    africc extract  --input ./raw --output ./corpus \
        --lid afrolid:UBC-NLP/afrolid_1.5@34d2292 \
        --lid glotlid:cis-lmu/glotlid@85cd671 \
        --accept any-african --pivots eng,fra,por,ara,arb \
        --clean --min-chars 300 --alpha-ratio 0.45 --dedup content-hash
    africc tokenise --input ./corpus --output ./tokens --tokeniser google/gemma-4-E2B

``--input``/``--output`` are the canonical flags; ``--in``/``--out`` are accepted
aliases. Any knob can also come from a TOML file via ``--config`` (command-line
flags override the config). See ``examples/africc.toml``.
"""
from __future__ import annotations

import argparse
import sys

from . import __version__


def build_parser():
    """Return ``(parser, {subcommand: subparser})``."""
    p = argparse.ArgumentParser(
        prog="africc",
        description="Rebuild the AfriCC African Common Crawl corpus from released indices.")
    p.add_argument("--version", action="version", version=f"africc {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    def add_config(sp):
        sp.add_argument("--config", help="TOML config of defaults (see examples/africc.toml)")

    pop = sub.add_parser("populate", help="byte-range-fetch WARC records from the index")
    pop.add_argument("-u", "--urls", default=None,
                     help="index of WARC pointers: a local parquet, an HF dataset id "
                          "(e.g. dsfsi/africc), or an hf:// URL. "
                          "Default: download dsfsi/africc from the Hugging Face Hub")
    pop.add_argument("-o", "--output", "--out", dest="out", required=True,
                     help="output dir for raw HTML shards")
    pop.add_argument("--workers", type=int, default=16,
                     help="concurrent fetchers (keep <=24 to respect the CC 403 wall)")
    pop.add_argument("--languages", default=None,
                     help="comma-separated ISO-639-3 codes to fetch, e.g. hau,yor; "
                          "default: all languages in the index")
    pop.add_argument("--sources", default=None,
                     help="comma-separated source names to fetch, e.g. africc; "
                          "default: all sources in the index")
    pop.add_argument("--resume", action="store_true", help="skip records already fetched")
    add_config(pop)

    ext = sub.add_parser("extract", help="HTML -> clean African-language text")
    ext.add_argument("-i", "--input", "--in", dest="in_dir", required=True,
                     help="dir of raw HTML shards")
    ext.add_argument("-o", "--output", "--out", dest="out", required=True,
                     help="output dir for the corpus")
    ext.add_argument("--lid", action="append", default=[], metavar="name:repo@rev",
                     help="LID model, e.g. afrolid:UBC-NLP/afrolid_1.5@34d2292 (repeatable)")
    ext.add_argument("--accept", default="any-african", choices=["any-african"],
                     help="acceptance rule")
    ext.add_argument("--pivots", default="eng,fra,por,ara,arb",
                     help="comma-separated pivot languages to drop")
    ext.add_argument("--clean", action="store_true",
                     help="run trafilatura extraction + length/alpha filters")
    ext.add_argument("--min-chars", dest="min_chars", type=int, default=300)
    ext.add_argument("--alpha-ratio", dest="alpha_ratio", type=float, default=0.45)
    ext.add_argument("--dedup", default="content-hash", choices=["content-hash", "none"])
    add_config(ext)

    tok = sub.add_parser("tokenise", help="tokenise the corpus (Gemma-4)")
    tok.add_argument("-i", "--input", "--in", dest="in_dir", required=True,
                     help="dir of corpus JSONL")
    tok.add_argument("-o", "--output", "--out", dest="out", required=True,
                     help="output dir for token shards")
    tok.add_argument("--tokeniser", default="google/gemma-4-E2B", help="HF tokenizer id")
    add_config(tok)

    src = sub.add_parser("sources", help="print the pinned data/model manifest")
    src.add_argument("--json", action="store_true", help="print the manifest as JSON")

    return p, {"populate": pop, "extract": ext, "tokenise": tok}


def main(argv=None) -> int:
    parser, subs = build_parser()

    # Pre-scan for --config so its values become the subparser's defaults
    # (command-line flags, parsed next, override them).
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--config")
    known, _ = pre.parse_known_args(argv)
    if known.config:
        from .config import load_config
        cfg = load_config(known.config)
        for name, sp in subs.items():
            section = cfg.get(name)
            if isinstance(section, dict):
                try:
                    sp.set_defaults(**section)
                except Exception as e:  # noqa: BLE001
                    raise SystemExit(f"config [{name}]: {e}")

    args = parser.parse_args(argv)
    if args.command == "populate":
        from . import populate
        return populate.run(args)
    if args.command == "extract":
        from . import extract
        return extract.run(args)
    if args.command == "tokenise":
        from . import tokenise
        return tokenise.run(args)
    if args.command == "sources":
        from . import sources
        return sources.run(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
