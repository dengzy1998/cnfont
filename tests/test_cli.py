"""End-to-end CLI behavior, combined inputs, usage and friendly failures."""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from fontTools.ttLib import TTFont

from cnfont.cli import main


def test_end_to_end_default_woff2(font_path, tmp_path, capsys):
    output = tmp_path / "out"
    assert main(["subset", str(font_path), "--text", "中国A", "-o", str(output)]) == 0
    font = output / "fixture-subset.woff2"
    css = output / "font.css"
    assert font.exists() and css.exists()
    report = capsys.readouterr()
    assert "Size:" in report.out and "Glyphs kept:" in report.out and "Requested chars: 3" in report.out
    assert str(font) in report.out and str(css) in report.out
    assert report.err == ""
    with TTFont(font) as loaded:
        assert loaded.flavor == "woff2"


def test_sources_and_literals_union(font_path, tmp_path, capsys):
    source = tmp_path / "page.html"
    source.write_text("<p>国A</p>", encoding="utf-8")
    output = tmp_path / "out"
    result = main(["subset", str(font_path), "--text", "中A", "--from", str(source), "--format", "ttf", "-o", str(output)])
    assert result == 0
    with TTFont(output / "fixture-subset.ttf") as font:
        assert set(font.getBestCmap()) == set(map(ord, "中国A"))


@pytest.mark.parametrize("source_kind", ["text", "file", "directory"])
@pytest.mark.parametrize("fail_on_missing", [False, True])
def test_controls_are_not_requested_or_reported_missing(
    font_path, tmp_path, capsys, source_kind, fail_on_missing
):
    text = "中\n国\tA\r\n \r\x7f\x85"
    if source_kind == "text":
        source_args = ["--text", text]
    else:
        source = tmp_path / "source.txt"
        source.write_bytes(text.encode("utf-8"))
        source_args = ["--from", str(source if source_kind == "file" else tmp_path)]
    output = tmp_path / "out"
    args = ["subset", str(font_path), *source_args, "--format", "ttf", "-o", str(output)]
    if fail_on_missing:
        args.append("--fail-on-missing")
    assert main(args) == 0
    streams = capsys.readouterr()
    assert streams.err == ""
    assert "Requested chars: 4; present: 4; missing: 0" in streams.out
    assert "Missing chars: none" in streams.out
    with TTFont(output / "fixture-subset.ttf") as font:
        assert set(font.getBestCmap()) == set(map(ord, "中国A "))


def test_combined_presets_sources_and_repeated_options(font_path, tmp_path, monkeypatch):
    source = tmp_path / "source.txt"
    source.write_text("国", encoding="utf-8")
    fake_report = Mock()
    fake_report.render.return_value = "report"
    worker = Mock(return_value=fake_report)
    monkeypatch.setattr("cnfont.cli.subset_font", worker)
    args = ["subset", str(font_path), "--text", "中", "--text", "A", "--from", str(source), "--preset", "symbols", "--preset", "gb2312-1", "-o", str(tmp_path)]
    assert main(args) == 0
    chars = worker.call_args.args[1]
    assert chars.startswith("中A国")
    assert {"中", "国", "A", "、", "。", "啊"} <= set(chars)
    assert len(chars) == len(set(chars))


def test_multiple_from_paths_and_directories(font_path, tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / "a.vue").write_text("中", encoding="utf-8")
    other = tmp_path / "notes.txt"
    other.write_text("国", encoding="utf-8")
    output = tmp_path / "out"
    assert main(["subset", str(font_path), "--from", str(project), str(other), "--format", "ttf", "-o", str(output)]) == 0
    with TTFont(output / "fixture-subset.ttf") as font:
        assert set(font.getBestCmap()) == set(map(ord, "中国"))


@pytest.mark.parametrize("fail,expected", [(False, 0), (True, 1)])
def test_missing_glyph_exit_status(font_path, tmp_path, capsys, fail, expected):
    args = ["subset", str(font_path), "--text", "中龙", "--format", "ttf", "-o", str(tmp_path / "out")]
    assert main(args + (["--fail-on-missing"] if fail else [])) == expected
    streams = capsys.readouterr()
    assert "龙" in (streams.err if fail else streams.out)
    assert "Traceback" not in streams.err


@pytest.mark.parametrize("texts", [[], ["--text", ""]])
def test_empty_charset(font_path, tmp_path, capsys, texts):
    assert main(["subset", str(font_path), *texts, "-o", str(tmp_path)]) == 1
    assert "cnfont: empty charset" in capsys.readouterr().err


def test_nonexistent_font(tmp_path, capsys):
    assert main(["subset", str(tmp_path / "missing.ttf"), "--text", "中", "-o", str(tmp_path)]) == 1
    error = capsys.readouterr().err
    assert error.startswith("cnfont: ")
    assert "font file does not exist" in error
    assert "Traceback" not in error


def test_nonexistent_source(font_path, tmp_path, capsys):
    assert main(["subset", str(font_path), "--from", str(tmp_path / "missing.txt"), "-o", str(tmp_path)]) == 1
    assert "cnfont: source path does not exist" in capsys.readouterr().err


@pytest.mark.parametrize("arguments", [[], ["unknown"], ["subset"], ["subset", "font.ttf", "--format", "svg", "-o", "out"], ["subset", "font.ttf", "--preset", "bogus", "-o", "out"], ["subset", "font.ttf", "--font-index", "-1", "-o", "out"], ["subset", "font.ttf", "--font-index", "abc", "-o", "out"], ["subset", "font.ttf", "--text", "中"]])
def test_usage_errors_exit_two(arguments):
    with pytest.raises(SystemExit) as error:
        main(arguments)
    assert error.value.code == 2


@pytest.mark.parametrize("arguments", [["--help"], ["subset", "--help"], ["--version"]])
def test_help_and_version(arguments):
    with pytest.raises(SystemExit) as result:
        main(arguments)
    assert result.value.code == 0


def test_font_index_cli_plumbing(font_path, tmp_path, monkeypatch):
    fake_report = Mock()
    fake_report.render.return_value = "report"
    worker = Mock(return_value=fake_report)
    monkeypatch.setattr("cnfont.cli.subset_font", worker)
    assert main(["subset", str(font_path), "--text", "中", "--font-index", "2", "-o", str(tmp_path)]) == 0
    assert worker.call_args.kwargs["font_index"] == 2


def test_real_ttc_cli(ttc_path, tmp_path):
    output = tmp_path / "out"
    assert main(["subset", str(ttc_path), "--text", "中", "--font-index", "1", "--format", "ttf", "-o", str(output)]) == 0
    assert "Second Test Family" in (output / "font.css").read_text()


def test_python_module_entrypoint(font_path, tmp_path):
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(root / "src") + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run([sys.executable, "-m", "cnfont", "subset", str(font_path), "--text", "中国", "--format", "ttf", "-o", str(tmp_path / "out")], env=env, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert "Requested chars: 2" in result.stdout


def test_custom_output_names_via_cli(font_path, tmp_path):
    output = tmp_path / "out"
    assert main(["subset", str(font_path), "--text", "中国", "--css-name", "Site Chinese", "--output-name", "site-cn", "--format", "woff", "--output", str(output)]) == 0
    assert (output / "site-cn.woff").exists()
    assert 'font-family: "Site Chinese"' in (output / "font.css").read_text()


def test_malformed_font_has_no_traceback(tmp_path, capsys):
    path = tmp_path / "broken.ttf"
    path.write_bytes(b"\x00\x01\x00\x00")
    assert main(["subset", str(path), "--text", "中", "-o", str(tmp_path / "out")]) == 1
    error = capsys.readouterr().err
    assert error.startswith("cnfont: ")
    assert "Traceback" not in error
