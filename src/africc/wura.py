"""Load WURA (castorini/wura) without its removed dataset-loading script.

WURA ships a loading script (``wura.py``); ``datasets>=3`` refuses to run dataset
scripts, so ``load_dataset("castorini/wura", …)`` fails even with
``trust_remote_code=True``. The corpus itself is plain document-level JSONL, one
file per language at ``documents-v1.0/{train,eval}/<iso>.jsonl`` with fields
``headline``, ``content`` (the text), ``category``, ``url``. This helper downloads
the requested file at the pinned revision and loads it as JSON, bypassing the
script — so it works on any modern ``datasets``.

    from africc import load_wura
    ds = load_wura("hau", split="train")        # datasets Dataset
    print(ds[0]["content"])
"""
from __future__ import annotations

WURA_REPO = "castorini/wura"

# Languages present in WURA documents-v1.0 (20).
WURA_LANGUAGES = (
    "afr", "amh", "arz", "eng", "fra", "hau", "ibo", "kin", "mlg", "nya",
    "orm", "por", "sna", "som", "sot", "swa", "tir", "xho", "yor", "zul",
)


def _pinned_revision():
    try:
        from .sources import _load
        return _load()["sources"]["wura"]["revision"]
    except Exception:
        return "main"


def load_wura(language, split="train", revision=None, streaming=False, token=None):
    """Return a ``datasets`` Dataset of WURA documents for one language/split.

    ``language`` is an ISO-639-3 code in :data:`WURA_LANGUAGES`; ``split`` is
    ``"train"`` or ``"eval"``. Needs ``datasets`` and ``huggingface_hub``.
    """
    if split not in ("train", "eval"):
        raise ValueError("split must be 'train' or 'eval'")
    if language not in WURA_LANGUAGES:
        raise ValueError(f"{language!r} not in WURA; choose from {', '.join(WURA_LANGUAGES)}")
    from huggingface_hub import hf_hub_download
    from datasets import load_dataset
    rev = revision or _pinned_revision()
    path = hf_hub_download(WURA_REPO, f"documents-v1.0/{split}/{language}.jsonl",
                           repo_type="dataset", revision=rev, token=token)
    # a single data_files path loads under the "train" split name regardless
    return load_dataset("json", data_files=path, split="train", streaming=streaming)
