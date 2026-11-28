"""Round 11: generated Unicode/source probes and public error contracts."""

from html import unescape
import random
from inspect import signature
from urllib.parse import unquote

from fontTools.ttLib import TTFont

import pytest

from cnfont.charset import strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.report import reduction_percent
from cnfont.subsetter import _css_string, _output_stem, subset_font


@pytest.mark.parametrize("seed", range(220))
def test_round11_unique_characters_is_ordered_and_filters_controls(seed):
    rng = random.Random(0xC110 + seed)
    chunks = ["".join(rng.choice("中A😀\u0301\u200d\n\t\r\ud800\ufeff") for _ in range(rng.randrange(1, 80)))
              for _ in range(rng.randrange(1, 8))]
    result = unique_characters(iter(chunks))
    expected = []
    for char in "".join(chunks):
        if char in "\n\t\r\ud800":
            continue
        if char not in expected:
            expected.append(char)
    assert result == "".join(expected)
    assert "\ud800" not in result and "\n" not in result


@pytest.mark.parametrize("seed", range(180))
def test_round11_html_entities_and_unicode_text_are_collected(seed):
    rng = random.Random(0xC220 + seed)
    text = "".join(rng.choice("中文A😀\u0301& ") for _ in range(rng.randrange(1, 120)))
    html = f'<div data-x="{text}"><!-- hidden {text} -->{text}&amp;&#x4E2D;</div>'
    result = strip_html(html)
    assert "data-x" not in result and "hidden" not in result
    assert result == unescape(text + "&amp;&#x4E2D;")
    assert all(char not in result for char in "<>")


@pytest.mark.parametrize("seed", range(120))
def test_round11_safe_output_stems_accept_reversible_unicode_names(seed):
    value = f"site-{seed}-中😀"
    assert _output_stem(value) == value
    assert _output_stem(value + ".woff2") == value + ".woff2"


@pytest.mark.parametrize("seed", range(100))
def test_round11_css_string_escapes_controls_without_losing_text(seed):
    value = f'Font {seed}"\\\n\t<family>'
    escaped = _css_string(value)
    assert '\\"' in escaped and "\\\\" in escaped and "\\a " in escaped
    assert "\\9 " in escaped
    assert "<" not in escaped and ">" not in escaped


@pytest.mark.parametrize("seed", range(120))
def test_round11_report_reduction_is_symmetric_for_generated_sizes(seed):
    original = seed * 7919
    subset = (seed * 3571) % 100000
    value = reduction_percent(original, subset)
    if original:
        assert value == pytest.approx(100 * (original - subset) / original)
    else:
        assert value == 0


@pytest.mark.parametrize("name", ["unique_characters", "strip_html", "reduction_percent", "subset_font",
                                   "_css_string", "_output_stem"])
def test_round11_public_signature_inventory_is_stable(name):
    namespace = {**globals()}
    assert signature(namespace[name]).parameters


def test_round11_invalid_utf8_css_family_is_friendly(font_path, tmp_path):
    with pytest.raises(CnfontError, match="valid UTF-8"):
        subset_font(font_path, "中", tmp_path, output_format="ttf", css_name="bad\ud800")


def test_round11_non_string_css_family_is_friendly(font_path, tmp_path):
    with pytest.raises(CnfontError, match="family name must be a string"):
        subset_font(font_path, "中", tmp_path, output_format="ttf", css_name=123)



INVALID_FAMILIES = ["bad" + chr(0xD800 + index * 43) for index in range(32)] + [
    123, 0, False, 1.5, b"family", [], {}, ("family",),
]


@pytest.mark.parametrize("family", INVALID_FAMILIES)
@pytest.mark.parametrize("existing", [False, True])
def test_round11_invalid_family_is_rejected_before_subsetting_and_writes(
        family, existing, font_path, tmp_path, monkeypatch):
    out = tmp_path / "out"
    if existing:
        out.mkdir()
        (out / "result.ttf").write_bytes(b"original font")
        (out / "font.css").write_bytes(b"original css")
    before = font_path.read_bytes()
    def unexpected_worker(*args, **kwargs):
        raise AssertionError("invalid family reached the expensive subset worker")
    monkeypatch.setattr("cnfont.subsetter.subset.Subsetter", unexpected_worker)
    with pytest.raises(CnfontError, match="CSS family name"):
        subset_font(font_path, "中", out, output_format="ttf", output_name="result", css_name=family)
    assert font_path.read_bytes() == before
    if existing:
        assert {p.name: p.read_bytes() for p in out.iterdir()} == {
            "result.ttf": b"original font", "font.css": b"original css"}
    else:
        assert not out.exists()


@pytest.mark.parametrize("seed", range(24))
@pytest.mark.parametrize("fmt", ["ttf", "woff", "woff2"])
def test_round11_valid_unicode_family_survives_real_font_output(seed, fmt, font_path, tmp_path):
    family = f"字族😀e\u0301 {seed}"
    name = f"字体 {seed}%"
    report = subset_font(font_path, ["中A", "国中", "😀"], tmp_path / "out",
                         output_format=fmt, output_name=name, css_name=family)
    assert report.family == family
    assert report.requested == "中A国😀" and report.present == "中A国" and report.missing == "😀"
    with TTFont(report.font_path) as reopened:
        assert set(reopened.getBestCmap()) == {ord(char) for char in "中A国"}
        assert len(reopened.getGlyphOrder()) == report.kept_glyphs
    css = report.css_path.read_text(encoding="utf-8")
    assert f'font-family: "{family}";' in css
    url = css.split('url("', 1)[1].split('")', 1)[0]
    assert unquote(url) == report.font_path.name
    assert report.subset_size == report.font_path.stat().st_size
