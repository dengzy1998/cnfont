"""Report arithmetic and readable missing-character diagnostics."""

import pytest

from cnfont.charset import collect_files
from cnfont.report import describe_missing, reduction_percent
from cnfont.subsetter import subset_font


@pytest.mark.parametrize("original,subset,expected", [(1000, 250, 75.0), (1000, 1000, 0.0), (1000, 1250, -25.0), (0, 0, 0.0), (0, 100, 0.0), (3, 1, 200 / 3)])
def test_percentage(original, subset, expected):
    assert reduction_percent(original, subset) == pytest.approx(expected)


@pytest.mark.parametrize("sizes", [(-1, 10), (10, -1)])
def test_negative_sizes_rejected(sizes):
    with pytest.raises(ValueError):
        reduction_percent(*sizes)


def test_report_character_and_glyph_accounting(font_path, tmp_path):
    report = subset_font(font_path, "中国龙龙A", tmp_path / "out", output_format="ttf")
    assert len(report.present) + len(report.missing) == len(report.requested) == 4
    assert report.present == "中国A"
    assert report.missing == "龙"
    assert report.kept_glyphs == 4  # three characters plus .notdef
    assert report.kept_glyphs <= report.total_glyphs
    assert report.percent_saved == pytest.approx((1 - report.subset_size / report.original_size) * 100)
    assert f"{report.percent_saved:.2f}%" in report.render()
    assert "U+9F99" in report.render()


def test_file_controls_do_not_hide_real_missing_characters(font_path, tmp_path):
    source = tmp_path / "document.txt"
    source.write_bytes("中\n国\t龙\r\n \r".encode("utf-8"))
    report = subset_font(font_path, collect_files([source]), tmp_path / "out", output_format="ttf")
    assert report.requested == "中国龙 "
    assert report.present == "中国 "
    assert report.missing == "龙"
    assert "Missing chars: '龙' (U+9F99)" in report.render()


def test_long_missing_list_is_truncated():
    characters = "".join(chr(cp) for cp in range(0x4E00, 0x4E00 + 25))
    message = describe_missing(characters)
    assert "25 total; first 20 shown" in message
    assert characters[19] in message
    assert characters[20] not in message


def test_missing_controls_use_safe_representations():
    assert "\\n" in describe_missing("\n")
    assert "U+000A" in describe_missing("\n")
    assert describe_missing("") == "none"


@pytest.mark.parametrize("codepoint", range(0x4E00, 0x4E64))
def test_missing_character_diagnostics_preserve_unicode_codepoints(codepoint):
    char = chr(codepoint)
    message = describe_missing(char)
    assert repr(char) in message
    assert f"U+{codepoint:04X}" in message
