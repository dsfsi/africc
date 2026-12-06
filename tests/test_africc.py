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


def test_resolve_index_local_and_parsing(tmp_path, monkeypatch):
    from africc import populate
    # local file passes through untouched
    p = tmp_path / "idx.parquet"
    p.write_bytes(b"x")
    assert populate._resolve_index(str(p)) == str(p)

    # HF ids / urls resolve to (repo, filename) via hf_hub_download
    calls = {}
    import huggingface_hub
    monkeypatch.setattr(huggingface_hub, "hf_hub_download",
                        lambda **kw: (calls.update(kw=kw), "/tmp/dl.parquet")[1])
    populate._resolve_index(None)
    assert calls["kw"]["repo_id"] == "dsfsi/africc"
    assert calls["kw"]["filename"] == "africc-urls.parquet"
    populate._resolve_index("org/ds")
    assert calls["kw"]["repo_id"] == "org/ds"
    populate._resolve_index("hf://datasets/org/ds/sub/f.parquet")
    assert calls["kw"]["repo_id"] == "org/ds" and calls["kw"]["filename"] == "sub/f.parquet"


def test_populate_filters_by_language_and_source(tmp_path):
    import pyarrow as pa, pyarrow.parquet as pq
    from africc.populate import _rows
    p = tmp_path / "idx.parquet"
    pq.write_table(pa.table({
        "url": ["u1", "u2", "u3"],
        "language": ["hau", "yor", "hau"],
        "source": ["africc", "africc", "hplt"],
        "warc_filename": ["w", "w", "w"],
        "warc_record_offset": [0, 1, 2],
        "warc_record_length": [10, 10, 10],
    }), p)
    assert len(_rows(str(p))) == 3
    assert {r["url"] for r in _rows(str(p), languages="hau")} == {"u1", "u3"}
    assert {r["url"] for r in _rows(str(p), sources="africc")} == {"u1", "u2"}
    assert {r["url"] for r in _rows(str(p), languages="hau", sources="africc")} == {"u1"}


def test_load_wura_validation_and_pin(monkeypatch):
    import africc
    from africc import wura
    import pytest
    with pytest.raises(ValueError):
        africc.load_wura("hau", split="bogus")
    with pytest.raises(ValueError):
        africc.load_wura("zzz")  # not a WURA language
    # uses the pinned revision + the documents-v1.0/<split>/<iso>.jsonl path
    rev = wura._pinned_revision()
    assert len(rev) == 40
    datasets = pytest.importorskip("datasets")
    captured = {}
    import huggingface_hub
    monkeypatch.setattr(huggingface_hub, "hf_hub_download",
                        lambda *a, **k: (captured.update(k), "/tmp/x.jsonl")[1])
    monkeypatch.setattr(datasets, "load_dataset", lambda *a, **k: "DS")
    assert africc.load_wura("hau", split="eval") == "DS"
    assert captured["revision"] == rev
    assert "documents-v1.0/eval/hau.jsonl" in captured["filename"]


def test_sources_manifest_loads_and_pins():
    from africc.sources import _load
    m = _load()
    # all five external corpora pinned to a 40-hex revision
    for name in ("fineweb-2", "madlad-400", "hplt-v2", "wura", "glotcc-v1"):
        rev = m["sources"][name]["revision"]
        assert len(rev) == 40 and all(c in "0123456789abcdef" for c in rev)
    assert m["sources"]["africc"]["kind"] == "africc-index"
    for mdl in ("afrolid", "glotlid", "tokeniser"):
        assert len(m["models"][mdl]["revision"]) == 40


def test_example_config_parses():
    from africc.config import load_config
    import os
    root = os.path.dirname(os.path.dirname(__file__))
    cfg = load_config(os.path.join(root, "examples", "africc.toml"))
    assert cfg["extract"]["min_chars"] == 300
    assert cfg["populate"]["workers"] == 16
    assert len(cfg["extract"]["lid"]) == 2
