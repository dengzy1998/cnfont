"""Round-8 Unicode boundaries, HTML text oracles and real font round trips."""

from html import escape
import random
from unicodedata import category
from urllib.parse import unquote

import pytest
from fontTools.ttLib import TTFont

from cnfont.charset import collect_files, strip_html, unique_characters
from cnfont.subsetter import make_css, subset_font


@pytest.mark.parametrize("seed", range(120))
def test_unicode_boundary_windows_keep_exact_first_seen_scalar_order(seed):
    rng = random.Random(0x8300 + seed)
    boundaries = [0, 0x20, 0x7F, 0xA0, 0x300, 0x2000, 0xD800, 0xE000,
                  0xFEFF, 0xFFFF, 0x10000, 0x323B0, 0x33480, 0x10FFFF]
    points = [max(0, min(0x10FFFF, rng.choice(boundaries) + rng.randrange(-8, 9))) for _ in range(80)]
    source = "".join(map(chr, points))
    expected = ""
    for char in source:
        if category(char) not in {"Cc", "Cs"} and char not in expected:
            expected += char
    assert unique_characters([source[:17], "", source[17:], source]) == expected
    assert unique_characters(iter(expected)) == expected


@pytest.mark.parametrize("seed", range(100))
def test_html_entity_and_file_collection_match_plain_text_oracle(seed, tmp_path):
    rng = random.Random(0x8400 + seed)
    text = "".join(rng.choice("中日かな한A😀𠀀\U000323b0<>&\"'\u0301\u200d\u00a0") for _ in range(80))
    first, second = text[:40], text[40:]
    html = f'<article title="hidden"><!--ignored--><p>{escape(first)}</p><b>{escape(second)}</b></article>'
    assert strip_html(html) == text
    source = tmp_path / "source.HTML"
    source.write_text(html, encoding="utf-8")
    assert collect_files([source]) == unique_characters(text)


@pytest.mark.parametrize("seed", range(60))
def test_real_font_cmap_report_and_css_agree(seed, font_path, tmp_path):
    rng = random.Random(0x8500 + seed)
    requested = "".join(rng.choice("ABCD中国文字，。龙😀\U000323b0\u0301\u200d\x00\n") for _ in range(40))
    output_format = ("ttf", "woff", "woff2")[seed % 3]
    result = subset_font(font_path, [requested[:20], requested[20:]], tmp_path / "out",
                         output_format=output_format, output_name=f"字体 {seed}#%")
    with TTFont(font_path) as original, TTFont(result.font_path) as emitted:
        cmap, retained = original.getBestCmap(), emitted.getBestCmap()
        expected = unique_characters(requested)
        assert result.requested == expected
        assert result.present == "".join(c for c in expected if ord(c) in cmap)
        assert result.missing == "".join(c for c in expected if ord(c) not in cmap)
        assert set(retained) == set(map(ord, result.present))
        assert result.kept_glyphs == len(emitted.getGlyphOrder())
    assert result.subset_size == result.font_path.stat().st_size
    css = result.css_path.read_text(encoding="utf-8")
    url = css.split('url("', 1)[1].split('")', 1)[0]
    assert unquote(url) == result.font_path.name
    assert not list(result.font_path.parent.glob(".cnfont-*"))


@pytest.mark.parametrize("seed", range(50))
def test_css_filename_percent_encoding_is_reversible(seed):
    rng = random.Random(0x8600 + seed)
    filename = "".join(rng.choice("a中😀 #?%&\"'()\\") for _ in range(30)) + ".woff2"
    css = make_css("家族", filename, "woff2")
    url = css.split('url("', 1)[1].split('")', 1)[0]
    assert unquote(url) == filename
    assert all(c not in url for c in '\\" #?()')
