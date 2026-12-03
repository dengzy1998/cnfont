"""Round 17: Unicode fuzzing, malformed sources and dependency boundaries."""
from html import escape
from pathlib import Path
import random

import pytest

from cnfont.charset import collect_files, read_text, strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import load_font, make_css


UNICODE = "国中A😀e\u0301\u200d\u2067\u2028\u2029\ue000\ufffe\U000323b0\u3400\uff01"
NOISE = "<>/\\&;#\x00\x01\x1f\x7f\t\r\n"


@pytest.mark.parametrize("seed", range(800))
def test_chunked_unicode_collection_matches_scalar_oracle(seed):
    rng = random.Random(0x170101 + seed)
    value = "".join(rng.choice(UNICODE + NOISE) for _ in range(seed % 160))
    chunks = []
    position = 0
    while position < len(value):
        width = 1 + rng.randrange(11)
        chunks.append(value[position:position + width])
        position += width
    # The production contract filters all Cc/Cs categories; derive the oracle
    # without depending on its implementation helper.
    from unicodedata import category
    expected = "".join(dict.fromkeys(char for char in value if category(char) not in {"Cc", "Cs"}))
    assert unique_characters(chunks) == expected
    assert unique_characters(iter(chunks)) == expected


@pytest.mark.parametrize("seed", range(700))
def test_incremental_html_parser_matches_plain_text_and_entity_oracle(seed):
    rng = random.Random(0x170102 + seed)
    value = "".join(rng.choice(UNICODE) for _ in range(1 + seed % 60))
    html = ("<!-- hidden -->" + f'<div title="{escape(value, quote=True)}">'
            + escape(value) + f"<script>{escape(value)}</script><style>{escape(value)}</style></div>")
    pieces = []
    position = 0
    while position < len(html):
        width = 1 + rng.randrange(13)
        pieces.append(html[position:position + width])
        position += width
    from cnfont.charset import _HTMLText
    parser = _HTMLText()
    for piece in pieces:
        parser.feed(piece)
    parser.close()
    expected = value + value + value
    assert "".join(parser.parts) == expected
    assert strip_html(html) == expected


@pytest.mark.parametrize("seed", range(700))
def test_utf8_and_gb18030_source_decoding_is_strict_and_stable(seed, tmp_path):
    rng = random.Random(0x170103 + seed)
    value = "".join(rng.choice("中文测试" + UNICODE[:5]) for _ in range(1 + seed % 50))
    utf8 = tmp_path / "source.txt"
    utf8.write_bytes(value.encode("utf-8"))
    assert read_text(utf8) == value
    legacy = tmp_path / "legacy.txt"
    legacy.write_bytes(value.encode("gb18030"))
    assert read_text(legacy) == value
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff")
    with pytest.raises(CnfontError):
        read_text(bad)


@pytest.mark.parametrize("seed", range(700))
def test_recursive_collection_order_and_symlink_exclusion_are_repeatable(seed, tmp_path):
    rng = random.Random(0x170104 + seed)
    root = tmp_path / "root"
    root.mkdir()
    expected = []
    for name in ("a", "b", "z"):
        directory = root / name
        directory.mkdir()
        for index in range(3):
            value = "".join(rng.choice(UNICODE[:8]) for _ in range(1 + rng.randrange(12)))
            (directory / f"{index}.txt").write_text(value, encoding="utf-8")
            expected.append((name, f"{index}.txt", value))
        (directory / "ignored.bin").write_bytes(b"not text")
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    (root / "escape.txt").symlink_to(outside)
    ordered = "".join(value for name, filename, value in sorted(expected))
    assert collect_files([root]) == unique_characters(ordered)
    assert collect_files([root]) == collect_files([root])


@pytest.mark.parametrize("seed", range(700))
def test_css_metadata_escaping_never_emits_raw_markup_or_controls(seed):
    rng = random.Random(0x170105 + seed)
    family = "字体" + "".join(rng.choice(UNICODE + NOISE + '"\\<>') for _ in range(35))
    filename = "子集 #?%😀.woff2"
    css = make_css(family, filename, "woff2")
    assert "<" not in css and ">" not in css and "\x00" not in css
    assert css.count("@font-face") == 1
    assert css.count("font-display: swap;") == 1
    assert "src: url(\"" in css and "format(\"woff2\")" in css


@pytest.mark.parametrize("seed", range(700))
def test_font_loader_rejects_explicit_symlinks_before_opening_the_target(seed, font_path, tmp_path):
    link = tmp_path / f"font-{seed}.ttf"
    link.symlink_to(font_path)
    with pytest.raises(CnfontError, match="symlink"):
        load_font(link)
    assert link.is_symlink()


@pytest.mark.parametrize("seed", range(700))
def test_random_font_byte_mutations_are_usable_or_friendly(seed, font_path):
    rng = random.Random(0x170106 + seed)
    data = bytearray(font_path.read_bytes())
    for _ in range(1 + seed % 6):
        data[rng.randrange(len(data))] = rng.randrange(256)
    font_path.write_bytes(data)
    try:
        font = load_font(font_path)
    except CnfontError:
        return
    with font:
        assert font.getGlyphOrder()
        assert font.getBestCmap() is None or isinstance(font.getBestCmap(), dict)


@pytest.mark.parametrize("seed", range(1200))
def test_full_unicode_range_collection_filters_only_controls_and_surrogates(seed):
    from unicodedata import category
    rng = random.Random(0x173001 + seed)
    value = "".join(chr(rng.randrange(0x110000)) for _ in range(64))
    value += "\x00\x1f\x7f\ud800\udfff\u200d\u0301"
    expected = "".join(dict.fromkeys(c for c in value if category(c) not in {"Cc", "Cs"}))
    assert unique_characters([value[:17], "", value[17:], value]) == expected
    assert unique_characters(expected) == expected


@pytest.mark.parametrize("seed", range(1200))
def test_unicode_css_resource_url_decodes_to_exact_original_filename(seed):
    import re
    from urllib.parse import unquote
    rng = random.Random(0x173002 + seed)
    filename = "".join(rng.choice(UNICODE + ' #?%&"<>;()') for _ in range(30)) + ".woff2"
    css = make_css("Family", filename, "woff2")
    encoded = re.search(r'src: url\("([^"\n]*)"\)', css).group(1)
    assert unquote(encoded, errors="strict") == filename
    assert not any(c in encoded for c in ' <>"#?')
    assert css.count("@font-face") == 1


@pytest.mark.parametrize("seed", range(1100))
def test_random_invalid_font_signatures_fail_with_domain_errors(seed, tmp_path):
    rng = random.Random(0x173003 + seed)
    data = b"BAD!" + bytes(rng.randrange(256) for _ in range(seed % 257))
    source = tmp_path / "malformed.ttf"
    source.write_bytes(data)
    with pytest.raises(CnfontError):
        load_font(source)
    assert source.read_bytes() == data


def test_font_replaced_by_symlink_between_stat_and_open_is_rejected(font_path, tmp_path, monkeypatch):
    import os
    import cnfont.subsetter as module
    source = tmp_path / "race.ttf"
    source.write_bytes(font_path.read_bytes())
    real_open = os.open
    called = []
    def replace_then_open(path, flags):
        called.append(flags)
        source.unlink()
        source.symlink_to(font_path)
        return real_open(path, flags)
    monkeypatch.setattr(module.os, "open", replace_then_open)
    with pytest.raises(CnfontError, match="cannot load font"):
        load_font(source)
    assert called and called[0] & os.O_NOFOLLOW
    assert source.is_symlink()
