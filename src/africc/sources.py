"""``africc sources`` — print the reproducibility manifest (pinned data + models).

Reads the packaged ``sources.toml`` and prints each source/model with its pinned
revision, plus a ready-to-run ``load_dataset(..., revision=...)`` snippet for the
external corpora. ``--json`` prints the manifest as JSON.
"""
from __future__ import annotations

import json
import os

_PKG = os.path.join(os.path.dirname(__file__), "sources.toml")
_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                     "sources.toml")


def _load():
    try:
        import tomllib  # py3.11+
    except ModuleNotFoundError:
        import tomli as tomllib  # type: ignore
    path = _PKG if os.path.exists(_PKG) else _ROOT
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def run(args) -> int:
    m = _load()
    if getattr(args, "json", False):
        print(json.dumps(m, indent=2))
        return 0

    print("AfriCC reproducibility manifest\n" + "=" * 32)
    print("\nModels (pinned by revision):")
    for name, d in m.get("models", {}).items():
        print(f"  {name:16s} {d['repo']}@{d['revision'][:12]}  — {d.get('role','')}")

    print("\nCorpus sources:")
    for name, d in m.get("sources", {}).items():
        if d.get("kind") == "africc-index":
            print(f"  {name:16s} gated index {d['index_repo']}  "
                  f"→ reconstruct with: {d['reconstruct']}")
        else:
            rev = d["revision"]
            split = f', split="{d["split"]}"' if d.get("split") else ""
            print(f"  {name:16s} {d['repo']}@{rev[:12]}")
            print(f'  {"":16s}   load_dataset("{d["repo"]}", revision="{rev}"{split})')
    print("\nThe five external corpora are fetched from their own upstream releases "
          "at the\nrevisions above; africc does not redistribute them.")
    return 0
