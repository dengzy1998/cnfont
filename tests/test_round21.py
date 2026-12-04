"""Round 21 seeded Unicode, HTML, filename, and broken-font cases."""
from html import escape
from unicodedata import category
import random
import pytest

from cnfont.charset import strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _output_stem, _validate_zlib, load_font
import zlib


@pytest.mark.parametrize("seed", range(4000))
def test_unicode_scalar_collection_matches_category_oracle(seed):
    rng = random.Random(0x210101 + seed)
    values = []
    for _ in range(1 + seed % 160):
        codepoint = rng.randrange(0x110000)
        values.append(chr(codepoint))
    source = "".join(values) + "中😀𠀀é\x00\ud800"
    expected = "".join(dict.fromkeys(ch for ch in source
                                      if category(ch) not in {"Cc", "Cs"}))
    assert unique_characters((source[:seed % 17], source[seed % 17:])) == expected


@pytest.mark.parametrize("seed", range(3500))
def test_html_entity_decoding_preserves_visible_unicode_payload(seed):
    rng = random.Random(0x210102 + seed)
    alphabet = "中𠀀😀ééＡ\u200d\u2067\ufdd0 &<>\"'\u2028"
    text = "".join(rng.choice(alphabet) for _ in range(1 + seed % 100))
    source = '<article title="hidden"><!-- hidden --><p>' + escape(text) + "</p></article>"
    assert strip_html(source) == text


@pytest.mark.parametrize("seed", range(3000))
def test_unicode_normalization_filename_forms_are_portable(seed):
    rng = random.Random(0x210103 + seed)
    mark = "\u0301" if seed & 1 else "\u0308"
    stem = "font" + "字" * (1 + seed % 8) + mark + "-" + "".join(
        rng.choice("ABCxyz0123中文𠀀") for _ in range(1 + seed % 20))
    assert _output_stem(stem) == stem
    for suffix in ("/", "\\", "\x00", "\ud800", ":", "?", "*"):
        with pytest.raises(CnfontError):
            _output_stem(stem + suffix)


@pytest.mark.parametrize("seed", range(1888))
def test_zlib_font_table_size_and_stream_boundaries(seed):
    rng = random.Random(0x210104 + seed)
    payload = b"TBL" + rng.randbytes(seed % 2048)
    packed = zlib.compress(payload, level=seed % 10)
    _validate_zlib(packed, len(payload))
    for compressed, expected in ((packed, len(payload) + 1),
                                 (packed + b"suffix", len(payload)),
                                 (packed, len(payload) - 1)):
        with pytest.raises(CnfontError):
            _validate_zlib(compressed, expected)


@pytest.mark.parametrize("seed", range(1300))
def test_random_truncated_sfnt_headers_fail_as_domain_errors(seed, tmp_path):
    rng = random.Random(0x210105 + seed)
    data = b"\x00\x01\x00\x00" + rng.randbytes(seed % 72)
    path = tmp_path / "malformed.ttf"
    path.write_bytes(data)
    with pytest.raises(CnfontError):
        load_font(path)
