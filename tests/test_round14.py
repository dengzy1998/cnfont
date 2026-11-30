"""Round 14: scalar/entity oracles, codec integrity, and real output recovery."""

from html import unescape
import os
import random
from unicodedata import category

import brotli
from fontTools.ttLib import TTFont
import pytest
import zlib

from cnfont.charset import read_text, strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _output_stem, _publish_staged, _validate_brotli, _validate_zlib, subset_font


@pytest.mark.parametrize("seed", range(400))
def test_all_plane_chunk_inputs_preserve_first_seen_scalar_order(seed):
    rng = random.Random(0xC140 + seed)
    text = "".join(chr(rng.randrange(0x110000)) for _ in range(100)) + "\0\t\ud800\udfff"
    chunks = [text[i:i + 7] for i in range(0, len(text), 7)]
    chunks += chunks[::-1]
    expected = []
    for char in "".join(chunks):
        if category(char) not in {"Cc", "Cs"} and char not in expected:
            expected.append(char)
    assert unique_characters(iter(chunks)) == "".join(expected)


@pytest.mark.parametrize("seed", range(400))
def test_html_numeric_references_and_rawtext_have_distinct_decoding_rules(seed):
    rng = random.Random(0xC240 + seed)
    points = [rng.randrange(0x110000) for _ in range(10)] + [0, 0x80, 0xD800]
    refs = "".join(f"&#{p};" if i % 2 else f"&#x{p:x};" for i, p in enumerate(points))
    source = f'<p data-hidden="attribute">{refs}</p><!--hidden--><script>{refs}</script><style>{refs}</style>'
    assert strip_html(source) == unescape(refs) + refs + refs


@pytest.mark.parametrize("codec", ["zlib", "brotli"])
@pytest.mark.parametrize("seed", range(200))
def test_compressed_payload_integrity_includes_end_of_stream(codec, seed):
    rng = random.Random(0xC340 + seed)
    raw = rng.randbytes(1 + rng.randrange(5000))
    encode, validate = (zlib.compress, _validate_zlib) if codec == "zlib" else (brotli.compress, _validate_brotli)
    encoded = encode(raw)
    validate(encoded, len(raw))
    for bad in (encoded + b"trailing", encoded + encode(raw), encoded[:len(encoded) // 2]):
        with pytest.raises((CnfontError, zlib.error)):
            validate(bad, len(raw))


@pytest.mark.parametrize("seed", range(300))
def test_decoding_budget_counts_source_bytes_and_handles_bom_and_legacy(seed, tmp_path):
    rng = random.Random(0xC440 + seed)
    text = "".join(rng.choice("中国ABC，。") for _ in range(1 + seed % 70))
    encoding = ("utf-8", "utf-8-sig", "gb18030")[seed % 3]
    raw = text.encode(encoding)
    path = tmp_path / "source.txt"
    path.write_bytes(raw)
    assert read_text(path, limit=len(raw)) == text
    with pytest.raises(CnfontError, match="size limit"):
        read_text(path, limit=len(raw) - 1)


@pytest.mark.parametrize("seed", range(300))
def test_output_stems_reject_control_and_surrogate_characters_at_any_position(seed):
    rng = random.Random(0xC540 + seed)
    code = rng.choice(list(range(32)) + list(range(127, 160)) + list(range(0xD800, 0xE000)))
    stem = f"字体-{seed}-ABC"
    position = rng.randrange(len(stem) + 1)
    with pytest.raises(CnfontError, match="filename stem"):
        _output_stem(stem[:position] + chr(code) + stem[position:])


@pytest.mark.parametrize("fmt", ["ttf", "woff", "woff2"])
@pytest.mark.parametrize("seed", range(60))
def test_real_subsets_match_unicode_coverage_and_reopen_in_every_container(seed, fmt, font_path, otf_path, tmp_path):
    rng = random.Random(0xC640 + seed)
    source = font_path if seed % 2 else otf_path
    with TTFont(source) as original:
        available = set(original.getBestCmap())
    text = "".join(rng.choice("中国ABZ😀e\u0301\u200d\U000323b0") for _ in range(30))
    requested = "".join(dict.fromkeys(text))
    result = subset_font(source, [text, text], tmp_path / "out", output_format=fmt,
                         output_name=f"字体-{seed}")
    assert result.requested == requested
    assert result.present == "".join(c for c in requested if ord(c) in available)
    assert result.missing == "".join(c for c in requested if ord(c) not in available)
    with TTFont(result.font_path) as reopened:
        assert set(reopened.getBestCmap() or {}) == {ord(c) for c in result.present}
        assert len(reopened.getGlyphOrder()) == result.kept_glyphs
    assert result.subset_size == result.font_path.stat().st_size
    assert result.original_size == source.stat().st_size


@pytest.mark.parametrize("seed", range(120))
def test_second_publication_failure_restores_existing_or_absent_outputs(seed, tmp_path, monkeypatch):
    import cnfont.subsetter as module
    stage, out = tmp_path / "stage", tmp_path / "out"
    stage.mkdir(); out.mkdir()
    pairs = [(stage / name, out / name) for name in ("font.woff2", "font.css")]
    originals = {}
    for index, (staged, target) in enumerate(pairs):
        staged.write_bytes(f"new-{seed}-{index}".encode())
        if seed & (1 << index):
            target.write_bytes(f"old-{seed}-{index}".encode())
            target.chmod(0o600 | (seed % 8))
            originals[target.name] = (target.read_bytes(), target.stat().st_mode & 0o777)
    replace = os.replace
    def fail_second(source, target):
        if source == pairs[1][0]:
            raise OSError("injected stylesheet publication failure")
        return replace(source, target)
    monkeypatch.setattr(module.os, "replace", fail_second)
    with pytest.raises(OSError, match="injected"):
        _publish_staged(pairs)
    assert {p.name: (p.read_bytes(), p.stat().st_mode & 0o777) for p in out.iterdir()} == originals


@pytest.mark.parametrize("seed", range(400))
def test_mutated_fonts_validate_core_queries_at_load_boundary(seed, font_path):
    """Reproduce the saved probe's mutation order exactly (including seed 137)."""
    from cnfont.subsetter import load_font
    rng = random.Random(0x1400 + seed)
    data = bytearray(font_path.read_bytes())
    for _ in range(1 + seed % 4):
        position = rng.randrange(len(data))
        data[position] = rng.randrange(256)
    font_path.write_bytes(data)
    try:
        font = load_font(font_path)
    except CnfontError:
        return
    try:
        assert font.getGlyphOrder()
        font.getBestCmap()
        for tag in ("name", "glyf", "CFF ", "CFF2"):
            if tag in font:
                font[tag]
    finally:
        font.close()


@pytest.mark.parametrize("tag", [b"post", b"glyf", b"cmap", b"name"])
@pytest.mark.parametrize("length", [0, 1, 3])
def test_truncated_core_tables_raise_friendly_error_and_close_font(tag, length, font_path, monkeypatch):
    import struct
    import cnfont.subsetter as module
    data = bytearray(font_path.read_bytes())
    records = range(12, 12 + 16 * int.from_bytes(data[4:6], "big"), 16)
    record = next(offset for offset in records if data[offset:offset + 4] == tag)
    struct.pack_into(">L", data, record + 12, length)
    font_path.write_bytes(data)
    opened = []
    constructor = module.TTFont
    def capture(*args, **kwargs):
        font = constructor(*args, **kwargs)
        opened.append(font.reader.file)
        return font
    monkeypatch.setattr(module, "TTFont", capture)
    with pytest.raises(CnfontError, match="cannot load font"):
        module.load_font(font_path)
    assert len(opened) == 1 and opened[0].closed
