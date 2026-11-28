"""Round 9: Unicode, disk collection, codec and output rollback checks."""
from html import escape
import os
import random
import unicodedata
import pytest
from fontTools.ttLib import TTFont
from cnfont.charset import unique_characters, collect_files, read_text
from cnfont.subsetter import subset_font
from cnfont.errors import CnfontError


@pytest.mark.parametrize("seed", range(150))
def test_scalar_chunk_collection_matches_independent_category_oracle(seed):
    rng = random.Random(0x9400 + seed)
    chars = [chr(rng.randrange(0x110000)) for _ in range(70)] + list("中😀\x00\ud800\u200d\u0301")
    rng.shuffle(chars)
    text = "".join(chars) * 2
    chunks = [text[i:i + 1 + seed % 17] for i in range(0, len(text), 1 + seed % 17)]
    expected = "".join(dict.fromkeys(c for c in text if unicodedata.category(c) not in {"Cc", "Cs"}))
    assert unique_characters(iter(chunks)) == expected
    assert unique_characters(expected) == expected


@pytest.mark.parametrize("seed", range(100))
def test_directory_order_entities_bom_and_ignored_suffixes(seed, tmp_path):
    rng = random.Random(0x9500 + seed)
    text = "".join(rng.choice("中A😀<>&\"'\u0301\u200d\u00a0") for _ in range(40))
    (tmp_path / "b.TXT").write_text("\ufefftail" + str(seed), encoding="utf-8")
    (tmp_path / "a.HTML").write_text(f'<p title="ignored">{escape(text)}</p><!--ignored-->', encoding="utf-8")
    (tmp_path / "0.bin").write_bytes(b"not text")
    expected = "".join(dict.fromkeys(text + "tail" + str(seed)))
    assert collect_files([tmp_path]) == expected


@pytest.mark.parametrize("seed", range(80))
def test_font_outputs_reopen_with_exact_cmap_and_escaped_css(seed, font_path, tmp_path):
    rng = random.Random(0x9600 + seed)
    present = "".join(rng.sample(list("ABCXYZ中国文字，。 "), 6))
    fmt = ("ttf", "woff", "woff2")[seed % 3]
    family = f'Family "中\\{seed}<&'
    report = subset_font(font_path, present + "😀", tmp_path / "out", output_format=fmt,
                         css_name=family, output_name=f"字体 {seed}%")
    with TTFont(report.font_path) as font:
        assert set(font.getBestCmap()) == set(map(ord, present))
    assert report.requested == present + "😀" and report.present == present and report.missing == "😀"
    assert report.family == family
    css = report.css_path.read_text()
    assert "<" not in css and "&" in css and "%25" in css and "%20" in css
    assert report.subset_size == report.font_path.stat().st_size
    assert not list((tmp_path / "out").glob(".cnfont-*"))


@pytest.mark.parametrize("seed", range(80))
def test_utf8_and_gb18030_decoding_with_exact_byte_limits(seed, tmp_path):
    rng = random.Random(0x9700 + seed)
    text = "".join(rng.choice("中文ABC𠀀😀，\n") for _ in range(40))
    data = text.encode(("utf-8-sig", "gb18030")[seed % 2])
    path = tmp_path / "source.txt"
    path.write_bytes(data)
    assert read_text(path, len(data)) == text
    with pytest.raises(CnfontError, match="size limit"):
        read_text(path, len(data) - 1)


@pytest.mark.parametrize("seed", range(40))
def test_second_output_failure_restores_existing_pair(seed, font_path, tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    fmt = ("ttf", "woff", "woff2")[seed % 3]
    target, css = out / f"subset.{fmt}", out / "font.css"
    old_font, old_css = f"old font {seed}".encode(), f"old css {seed}".encode()
    target.write_bytes(old_font)
    css.write_bytes(old_css)
    replace = os.replace
    def fail_css(source, destination):
        if destination == css:
            raise OSError("injected stylesheet publication failure")
        return replace(source, destination)
    monkeypatch.setattr(os, "replace", fail_css)
    with pytest.raises(CnfontError, match="publication failure"):
        subset_font(font_path, "中国ABC", out, output_name="subset", output_format=fmt)
    assert target.read_bytes() == old_font and css.read_bytes() == old_css
    assert sorted(p.name for p in out.iterdir()) == sorted([target.name, css.name])
