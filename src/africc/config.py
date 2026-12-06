"""Load an africc TOML config.

A config file groups the pipeline knobs by subcommand:

    [populate]
    workers = 16
    resume  = true

    [extract]
    lid         = ["afrolid:UBC-NLP/afrolid_1.5@34d2292",
                   "glotlid:cis-lmu/glotlid@85cd671"]
    accept      = "any-african"
    pivots      = "eng,fra,por,ara,arb"
    clean       = true
    min_chars   = 300
    alpha_ratio = 0.45
    dedup       = "content-hash"

    [tokenise]
    tokeniser = "google/gemma-4-E2B"

Keys match the long-flag names (``min_chars`` ↔ ``--min-chars``). Per-run paths
(``--urls`` / ``--in`` / ``--out``) stay on the command line. Anything passed on
the command line overrides the config.
"""
from __future__ import annotations

from typing import Any, Dict


def load_config(path: str) -> Dict[str, Any]:
    """Parse a TOML config into ``{section: {key: value}}``."""
    try:
        import tomllib  # Python 3.11+
    except ModuleNotFoundError:  # Python 3.9 / 3.10
        import tomli as tomllib  # type: ignore
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    if not isinstance(data, dict):
        raise SystemExit(f"config {path}: top level must be a table")
    return data
