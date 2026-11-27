"""Actual fontTools subsetting, containers, CSS, errors and TTC support."""

from unittest.mock import Mock

import pytest
from fontTools.ttLib import TTFont

from cnfont.errors import CnfontError
from cnfont.subsetter import font_family, load_font, make_css, subset_font


@pytest.mark.parametrize("output_format", ["ttf", "woff", "woff2"])
def test_subset_roundtrip_and_cmap(font_path, tmp_path, output_format):
    report = subset_font(font_path, "中国A龙", tmp_path / "out", output_format=output_format)
    with TTFont(font_path) as original, TTFont(report.font_path) as result:
        requested = set(map(ord, "中国A龙"))
        original_cmap = set(original.getBestCmap())
        result_cmap = set(result.getBestCmap())
        assert result_cmap <= requested & original_cmap
        assert result_cmap == requested & original_cmap
        assert result.flavor == (None if output_format == "ttf" else output_format)
        assert result.sfntVersion == "\x00\x01\x00\x00"
        assert ".notdef" in result.getGlyphOrder()


def test_ttf_shrinks(font_path, tmp_path):
    report = subset_font(font_path, "中A", tmp_path / "out", output_format="ttf")
    assert report.font_path.stat().st_size < font_path.stat().st_size
    assert report.subset_size == report.font_path.stat().st_size
    assert report.original_size == font_path.stat().st_size


def test_css_default_family_and_filename(font_path, tmp_path):
    report = subset_font(font_path, "中", tmp_path / "out", output_format="ttf")
    css = report.css_path.read_text(encoding="utf-8")
    assert "@font-face" in css
    assert "Tiny Chinese Test" in css
    assert report.font_path.name in css
    assert 'format("truetype")' in css
    assert "font-display: swap" in css


def test_custom_family_and_output_name(font_path, tmp_path):
    report = subset_font(font_path, "中", tmp_path, output_format="ttf", css_name="My Font", output_name="site")
    assert report.font_path.name == "site.ttf"
    assert 'font-family: "My Font"' in report.css_path.read_text()


def test_css_escapes_strings_and_encodes_urls():
    css = make_css('Font"\\\nX', "my font.woff2", "woff2")
    assert 'Font\\"\\\\\\a X' in css
    assert 'url("my%20font.woff2")' in css


def test_cff_css_format():
    assert 'format("opentype")' in make_css("Test", "out.ttf", "ttf", is_cff=True)


def test_typographic_family_preferred(font_path):
    with TTFont(font_path) as font:
        font["name"].setName("Preferred Family", 16, 3, 1, 0x409)
        assert font_family(font, "Fallback") == "Preferred Family"


def test_family_fallback(font_path):
    with TTFont(font_path) as font:
        del font["name"]
        assert font_family(font, "Fallback") == "Fallback"


def test_missing_glyph_reports_without_failure(font_path, tmp_path):
    report = subset_font(font_path, "龙中龙", tmp_path, output_format="ttf")
    assert report.missing == "龙"
    assert report.present == "中"


def test_fail_on_missing_writes_nothing(font_path, tmp_path):
    output = tmp_path / "output"
    with pytest.raises(CnfontError, match="missing 1 requested characters"):
        subset_font(font_path, "中龙", output, output_format="ttf", fail_on_missing=True)
    assert not output.exists()


def test_all_missing_keeps_notdef(font_path, tmp_path):
    report = subset_font(font_path, "龙", tmp_path, output_format="ttf")
    assert report.present == ""
    assert report.missing == "龙"
    with TTFont(report.font_path) as font:
        assert not font.getBestCmap()
        assert font.getGlyphOrder() == [".notdef"]


def test_empty_characters_rejected(font_path, tmp_path):
    with pytest.raises(CnfontError, match="empty charset"):
        subset_font(font_path, "", tmp_path)


def test_invalid_output_format(font_path, tmp_path):
    with pytest.raises(CnfontError, match="unsupported output format"):
        subset_font(font_path, "中", tmp_path, output_format="svg")


@pytest.mark.parametrize("name", ["", "..", ".", "../escape", "sub/name", "sub\\name", "bad\x00", "bad\n"])
def test_invalid_output_name(font_path, tmp_path, name):
    with pytest.raises(CnfontError, match="filename stem"):
        subset_font(font_path, "中", tmp_path, output_name=name)


def test_refuses_input_overwrite(font_path):
    before = font_path.read_bytes()
    with pytest.raises(CnfontError, match="overwrite"):
        subset_font(font_path, "中", font_path.parent, output_format="ttf", output_name=font_path.stem)
    assert font_path.read_bytes() == before


def test_empty_css_name(font_path, tmp_path):
    with pytest.raises(CnfontError, match="family name cannot be empty"):
        subset_font(font_path, "中", tmp_path, css_name=" ")


def test_missing_font(tmp_path):
    with pytest.raises(CnfontError, match="font file does not exist"):
        load_font(tmp_path / "missing.ttf")


def test_invalid_font_data(tmp_path):
    path = tmp_path / "bad.ttf"
    path.write_bytes(b"This is not a font.")
    with pytest.raises(CnfontError, match="cannot load font"):
        load_font(path)


def test_unsupported_outline_flavour(font_path, monkeypatch):
    mock_font = Mock(sfntVersion="bad")
    monkeypatch.setattr("cnfont.subsetter.TTFont", Mock(return_value=mock_font))
    with pytest.raises(CnfontError, match="unsupported font flavour"):
        load_font(font_path)
    mock_font.close.assert_called_once()


def test_font_index_forwarded_to_fonttools(ttc_path, monkeypatch):
    real_font = TTFont(ttc_path, fontNumber=1)
    mock = Mock(return_value=real_font)
    monkeypatch.setattr("cnfont.subsetter.TTFont", mock)
    font = load_font(ttc_path, font_index=1)
    try:
        assert mock.call_count == 1
        assert mock.call_args.kwargs == {"fontNumber": 1}
        assert mock.call_args.args[0].getvalue() == ttc_path.read_bytes()
    finally:
        font.close()


def test_negative_font_index(font_path):
    with pytest.raises(CnfontError, match="nonnegative"):
        load_font(font_path, -1)


def test_real_ttc_face_selection(ttc_path, tmp_path):
    report = subset_font(ttc_path, "中国", tmp_path / "out", output_format="ttf", font_index=1)
    assert report.family == "Second Test Family"
    with TTFont(report.font_path) as font:
        assert set(font.getBestCmap()) == set(map(ord, "中国"))


def test_real_ttc_invalid_index(ttc_path):
    with pytest.raises(CnfontError, match="cannot load font"):
        load_font(ttc_path, 10)


@pytest.mark.parametrize("source_format", ["woff", "woff2"])
def test_compressed_input_to_ttf(font_path, tmp_path, source_format):
    compressed = tmp_path / f"input.{source_format}"
    with TTFont(font_path) as font:
        font.flavor = source_format
        font.save(compressed)
    report = subset_font(compressed, "中A", tmp_path / "out", output_format="ttf")
    with TTFont(report.font_path) as font:
        assert font.flavor is None
        assert set(font.getBestCmap()) == set(map(ord, "中A"))


def test_output_io_failure_is_friendly(font_path, tmp_path):
    output = tmp_path / "not-a-directory"
    output.touch()
    with pytest.raises(CnfontError, match="cannot subset font"):
        subset_font(font_path, "中", output, output_format="ttf")


def test_font_closed_when_subsetting_fails(font_path, tmp_path, monkeypatch):
    font = TTFont(font_path)
    closer = Mock(wraps=font.close)
    monkeypatch.setattr(font, "close", closer)
    monkeypatch.setattr("cnfont.subsetter.load_font", Mock(return_value=font))
    with pytest.raises(CnfontError):
        subset_font(font_path, "龙", tmp_path, fail_on_missing=True)
    closer.assert_called_once()


@pytest.mark.parametrize("output_format", ["ttf", "woff", "woff2"])
def test_cff_output_preserves_outlines_and_sfnt_version(otf_path, tmp_path, output_format):
    report = subset_font(otf_path, "中", tmp_path / "out", output_format=output_format)
    with TTFont(report.font_path) as font:
        assert font.sfntVersion == "OTTO"
        assert "CFF " in font
        assert font.flavor == (None if output_format == "ttf" else output_format)
        assert set(font.getBestCmap()) == {ord("中")}
    if output_format == "ttf":
        assert 'format("opentype")' in report.css_path.read_text()


def test_layout_closure_and_kerning_preserved(font_path, tmp_path):
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

    with TTFont(font_path) as font:
        addOpenTypeFeaturesFromString(font, """
            feature kern { pos uni0041 uni0042 -60; } kern;
            feature liga { sub uni0041 uni0042 by unused0; } liga;
        """)
        font.save(tmp_path / "layout.ttf")
    report = subset_font(tmp_path / "layout.ttf", "AB", tmp_path / "out", output_format="ttf")
    with TTFont(report.font_path) as font:
        assert set(font.getBestCmap()) == set(map(ord, "AB"))
        cmap = font.getBestCmap()
        ligature = font["GSUB"].table.LookupList.Lookup[0].SubTable[0].ligatures[cmap[ord("A")]][0]
        assert ligature.Component == [cmap[ord("B")]]
        assert ligature.LigGlyph in font.getGlyphOrder()
        assert ligature.LigGlyph not in set(cmap.values())
        assert "kern" in [item.FeatureTag for item in font["GPOS"].table.FeatureList.FeatureRecord]
        assert "liga" in [item.FeatureTag for item in font["GSUB"].table.FeatureList.FeatureRecord]
        assert len(font.getGlyphOrder()) == 4


def test_staging_failure_preserves_existing_outputs(font_path, tmp_path, monkeypatch):
    output = tmp_path / "out"
    output.mkdir()
    target = output / "fixture-subset.woff2"
    target.write_bytes(b"existing font")
    css = output / "font.css"
    css.write_text("existing css")
    def failed_save(self, path):
        path.write_bytes(b"partial staged font")
        raise OSError("disk full")
    monkeypatch.setattr(TTFont, "save", failed_save)
    with pytest.raises(CnfontError, match="disk full"):
        subset_font(font_path, "中", output)
    assert target.read_bytes() == b"existing font"
    assert css.read_text() == "existing css"
    assert sorted(path.name for path in output.iterdir()) == ["fixture-subset.woff2", "font.css"]


def test_fail_on_missing_preserves_existing_outputs(font_path, tmp_path):
    report = subset_font(font_path, "中", tmp_path / "out", output_format="ttf")
    before = {path.name: path.read_bytes() for path in report.font_path.parent.iterdir()}
    with pytest.raises(CnfontError):
        subset_font(font_path, "龙", report.font_path.parent, output_format="ttf", fail_on_missing=True)
    assert {path.name: path.read_bytes() for path in report.font_path.parent.iterdir()} == before


@pytest.mark.parametrize("data", [b"", b"\x00\x01\x00\x00", b"\x00\x01\x00\x00" + b"\xff" * 8])
def test_truncated_fonts_are_friendly(tmp_path, data):
    path = tmp_path / "truncated.ttf"
    path.write_bytes(data)
    with pytest.raises(CnfontError, match="cannot load font"):
        load_font(path)


@pytest.mark.parametrize("index", [None, "0", 0.5, float("nan"), float("inf"), True, False])
def test_api_font_index_must_be_nonnegative_integer(font_path, index):
    with pytest.raises(CnfontError, match="nonnegative integer"):
        load_font(font_path, index)


def test_report_uses_loaded_snapshot_after_input_replaced(font_path, tmp_path, monkeypatch):
    import cnfont.subsetter as module

    original_size = font_path.stat().st_size
    real_load = module.load_font

    def replace_after_load(path, index):
        font = real_load(path, index)
        path.write_bytes(b"replaced")
        return font

    monkeypatch.setattr(module, "load_font", replace_after_load)
    result = subset_font(font_path, "中A", tmp_path / "out", output_format="ttf")
    assert result.original_size == original_size
    with TTFont(result.font_path) as subset:
        assert set(subset.getBestCmap()) == set(map(ord, "中A"))


@pytest.mark.parametrize("characters", ["中A", "中A中", "龙中A", "😀A中", "A\n中", "国，中A"])
@pytest.mark.parametrize("output_format", ["ttf", "woff", "woff2"])
def test_report_accounting_matches_emitted_cmap(font_path, tmp_path, characters, output_format):
    from cnfont.charset import unique_characters

    result = subset_font(font_path, characters, tmp_path / "out", output_format=output_format)
    assert result.requested == unique_characters(characters)
    assert set(result.present).isdisjoint(result.missing)
    assert set(result.present) | set(result.missing) == set(result.requested)
    with TTFont(result.font_path) as font:
        assert set(font.getBestCmap()) == set(map(ord, result.present))
    assert result.subset_size == result.font_path.stat().st_size


@pytest.mark.parametrize("control", ["\x7f", "\x80", "\x85", "\x9f"])
def test_output_names_reject_all_unicode_control_characters(font_path, tmp_path, control):
    output = tmp_path / "out"
    with pytest.raises(CnfontError, match="filename stem"):
        subset_font(font_path, "中", output, output_name="name" + control)
    assert not output.exists()
