"""Two-model language identification: AfroLID + GlotLID.

Faithful standalone port of the AfriCC acceptance signal. Both backends load
lazily on first use and are cached. Model repos and pinned revisions are supplied
by the caller (``--lid name:repo@rev``) so a run is reproducible against exact
model versions.

AfroLID (UBC-NLP/afrolid_1.5) is a transformer sequence-classifier that emits
African-language labels only. GlotLID (cis-lmu/glotlid) is a fastText model over
~2000 world languages whose labels are ``iso639-3_script`` (the script tag is
stripped). The ``any-african`` acceptance rule keeps a document if either model
returns an African label (with the dialect/macrolanguage overlay applied for
agreement).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ._african_iso import AFROLID_ACCEPT, is_african


@dataclass
class ModelSpec:
    name: str
    repo: str
    revision: Optional[str] = None

    @classmethod
    def parse(cls, spec: str) -> "ModelSpec":
        """Parse ``name:repo@revision`` (revision optional)."""
        if ":" not in spec:
            raise ValueError(f"--lid must be name:repo[@rev], got {spec!r}")
        name, rest = spec.split(":", 1)
        repo, _, rev = rest.partition("@")
        return cls(name=name.strip().lower(), repo=repo.strip(), revision=(rev.strip() or None))


@dataclass
class LIDPrediction:
    afrolid: Optional[str] = None
    glotlid: Optional[str] = None
    glotlid_prob: Optional[float] = None
    language: Optional[str] = None     # the accepted label
    agreement: bool = False
    accepted: bool = False


class _AfroLID:
    def __init__(self, spec: ModelSpec):
        self.spec = spec
        self.ok = False
        self._tok = self._mdl = self._cfg = None
        self._device = "cpu"

    def load(self) -> bool:
        try:
            import os, torch
            from huggingface_hub import snapshot_download
            from transformers import (PreTrainedTokenizerFast,
                                      AutoModelForSequenceClassification, AutoConfig)
            dev = os.environ.get("AFRICC_LID_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
            self._device = dev
            cache = snapshot_download(self.spec.repo, revision=self.spec.revision)
            self._tok = PreTrainedTokenizerFast(tokenizer_file=str(Path(cache) / "tokenizer.json"))
            self._mdl = AutoModelForSequenceClassification.from_pretrained(cache).eval().to(dev)
            self._cfg = AutoConfig.from_pretrained(cache)
            self.ok = True
        except Exception as e:  # pragma: no cover - needs model weights
            print(f"WARNING: could not load AfroLID ({self.spec.repo}): {e}", flush=True)
        return self.ok

    def detect(self, text: str) -> Optional[str]:
        if not self.ok:
            return None
        import torch
        enc = self._tok(text, return_tensors="pt", truncation=True, max_length=256)
        enc = {k: v.to(self._device) for k, v in enc.items()}
        with torch.no_grad():
            logits = self._mdl(**enc).logits
        return self._cfg.id2label.get(int(logits.argmax(-1).item()))


class _GlotLID:
    def __init__(self, spec: ModelSpec, filename: str = "model_v3.bin"):
        self.spec = spec
        self.filename = filename
        self.ok = False
        self._model = None

    def load(self) -> bool:
        try:
            import fasttext, numpy as np
            from huggingface_hub import hf_hub_download
            path = hf_hub_download(repo_id=self.spec.repo, filename=self.filename,
                                   revision=self.spec.revision)
            fasttext.FastText.eprint = lambda *_a, **_kw: None
            _FT = fasttext.FastText._FastText
            if not getattr(_FT, "_africc_np2_patched", False):   # numpy-2 compat
                def _predict_np2(self, text, k=1, threshold=0.0, on_unicode_error="strict"):
                    def _check(s):
                        if s.find("\n") != -1:
                            raise ValueError("predict processes one line at a time")
                        return s + "\n"
                    text = _check(text)
                    preds = self.f.predict(text, k, threshold, on_unicode_error)
                    probs, labels = (zip(*preds) if preds else ([], ()))
                    return labels, np.asarray(probs)
                _FT.predict = _predict_np2
                _FT._africc_np2_patched = True
            self._model = fasttext.load_model(path)
            self.ok = True
        except Exception as e:  # pragma: no cover - needs model weights
            print(f"WARNING: could not load GlotLID ({self.spec.repo}): {e}", flush=True)
        return self.ok

    def detect(self, text: str):
        """Return ``(iso639-3, prob)`` or ``(None, None)``."""
        if not self.ok or not text:
            return None, None
        clean = text.replace("\n", " ").strip()
        if not clean:
            return None, None
        try:
            labels, probs = self._model.predict(clean, k=1)
        except Exception:  # noqa: BLE001
            return None, None
        if not labels:
            return None, None
        iso = labels[0].replace("__label__", "").split("_")[0]
        return iso, float(probs[0])


class Consensus:
    """AfroLID + GlotLID with the ``any-african`` acceptance rule."""

    def __init__(self, afrolid: ModelSpec, glotlid: ModelSpec, glotlid_threshold: float = 0.5):
        self.afro = _AfroLID(afrolid)
        self.glot = _GlotLID(glotlid)
        self.glotlid_threshold = glotlid_threshold
        self._loaded = False

    def load(self):
        if not self._loaded:
            self.afro.load()
            self.glot.load()
            self._loaded = True
        return self.afro.ok or self.glot.ok

    def predict(self, text: str) -> LIDPrediction:
        self.load()
        afro = self.afro.detect(text) if self.afro.ok else None
        glot, glot_p = self.glot.detect(text) if self.glot.ok else (None, None)
        p = LIDPrediction(afrolid=afro, glotlid=glot, glotlid_prob=glot_p)

        afro_af = is_african(afro)              # AfroLID only emits African labels
        glot_af = is_african(glot)
        if afro and glot:
            accepted_set = AFROLID_ACCEPT.get(glot, {glot})
            p.agreement = afro == glot or afro in accepted_set or glot in AFROLID_ACCEPT.get(afro, {afro})

        # any-african: accept if either model names an African language.
        if afro_af and glot_af:
            p.accepted = True
            p.language = afro if p.agreement else afro            # prefer AfroLID label
        elif afro_af:
            p.accepted = True
            p.language = afro
        elif glot_af and (glot_p or 0.0) >= self.glotlid_threshold:
            p.accepted = True
            p.language = glot
        return p
