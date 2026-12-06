"""``africc`` command-line interface: populate · extract · tokenise.

    africc populate --urls africc-urls.parquet --out ./raw --workers 16 --resume
    africc extract  --in ./raw --out ./corpus \
        --lid afrolid:UBC-NLP/afrolid_1.5@34d2292 \
        --lid glotlid:cis-lmu/glotlid@85cd671 \
        --accept any-african --pivots eng,fra,por,ara,arb \
        --clean --min-chars 300 --alpha-ratio 0.45 --dedup content-hash
    africc tokenise --in ./corpus --out ./tokens --tokeniser google/gemma-4-E2B
"""
from __future__ import annotations

import argparse
import sys

from . import __version__


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="africc",
        description="Rebuild the AfriCC African Common Crawl corpus from released indices.")
    p.add_argument("--version", action="version", version=f"africc {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    pop = sub.add_parser("populate", help="byte-range-fetch WARC records from the index")
    pop.add_argument("--urls", required=True, help="released index parquet (WARC pointers)")
    pop.add_argument("--out", required=True, help="output dir for raw HTML shards")
    pop.add_argument("--workers", type=int, default=16,
                     help="concurrent fetchers (keep <=24 to respect the CC 403 wall)")
    pop.add_argument("--resume", action="store_true", help="skip records already fetched")

    ext = sub.add_parser("extract", help="HTML -> clean African-language text")
    ext.add_argument("--in", dest="in_dir", required=True, help="dir of raw HTML shards")
    ext.add_argument("--out", required=True, help="output dir for the corpus")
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

    tok = sub.add_parser("tokenise", help="tokenise the corpus (Gemma-4)")
    tok.add_argument("--in", dest="in_dir", required=True, help="dir of corpus JSONL")
    tok.add_argument("--out", required=True, help="output dir for token shards")
    tok.add_argument("--tokeniser", default="google/gemma-4-E2B",
                     help="HF tokenizer id")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "populate":
        from . import populate
        return populate.run(args)
    if args.command == "extract":
        from . import extract
        return extract.run(args)
    if args.command == "tokenise":
        from . import tokenise
        return tokenise.run(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
