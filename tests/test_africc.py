"""Unit tests that need no model weights or network."""
import json
import subprocess
import sys

from africc.lid import ModelSpec
from africc._african_iso import is_african, AFROLID_ACCEPT
from africc.extract import _alpha_ratio


def test_cli_help_runs():
    out = subprocess.run([sys.executable, "-m", "africc.cli", "--help"],
                         capture_output=True, text=True)
    assert out.returncode == 0
    assert "populate" in out.stdout and "extract" in out.stdout and "tokenise" in out.stdout


def test_modelspec_parse_with_revision():
    ms = ModelSpec.parse("afrolid:UBC-NLP/afrolid_1.5@34d2292")
    assert ms.name == "afrolid"
    assert ms.repo == "UBC-NLP/afrolid_1.5"
    assert ms.revision == "34d2292"


def test_modelspec_parse_without_revision():
    ms = ModelSpec.parse("glotlid:cis-lmu/glotlid")
    assert ms.repo == "cis-lmu/glotlid"
    assert ms.revision is None


def test_african_set():
    assert is_african("hau") and is_african("swh") and is_african("yor")
    assert not is_african("eng") and not is_african("deu")
    assert not is_african(None)


def test_overlay_pairs():
    assert "xho" in AFROLID_ACCEPT["zul"]
    assert "run" in AFROLID_ACCEPT["kin"]


def test_alpha_ratio():
    assert _alpha_ratio("hello world") > 0.8
    assert _alpha_ratio("12345 67890") < 0.1
    assert _alpha_ratio("") == 0.0


def test_version_importable():
    import africc
    assert africc.__version__
