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


def test_input_output_aliases_parse():
    from africc.cli import build_parser
    parser, _ = build_parser()
    for flag in ("--input", "--in", "-i"):
        a = parser.parse_args(["extract", flag, "raw", "-o", "corpus",
                               "--lid", "afrolid:x/y", "--lid", "glotlid:a/b"])
        assert a.in_dir == "raw" and a.out == "corpus"


def test_config_defaults_applied(tmp_path):
    cfg = tmp_path / "africc.toml"
    cfg.write_text(
        '[tokenise]\ntokeniser = "my/tok"\n'
        '[extract]\nmin_chars = 500\nclean = true\n')
    from africc.cli import main
    # tokenise reads [tokenise]; a CLI flag would override, but we omit it here.
    import africc.tokenise as T
    captured = {}
    T.run = lambda args: captured.update(vars(args)) or 0  # type: ignore
    main(["tokenise", "-i", "corpus", "-o", "tokens", "--config", str(cfg)])
    assert captured["tokeniser"] == "my/tok"


def test_example_config_parses():
    from africc.config import load_config
    import os
    root = os.path.dirname(os.path.dirname(__file__))
    cfg = load_config(os.path.join(root, "examples", "africc.toml"))
    assert cfg["extract"]["min_chars"] == 300
    assert cfg["populate"]["workers"] == 16
    assert len(cfg["extract"]["lid"]) == 2
