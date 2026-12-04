"""Round 22 deterministic malformed Unicode and compressed-data samples."""
import random
from html import escape
from unicodedata import category
import zlib

import pytest

from cnfont.charset import strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _output_stem, _validate_zlib


@pytest.mark.parametrize("seed", range(5000))
def test_random_unicode_chunks_match_category_and_first_seen_oracle(seed):
    rng = random.Random(0x220101 + seed)
    values = []
    for _ in range(1 + seed % 180):
        values.append(chr(rng.randrange(0x110000)))
    source = "".join(values) + "中é𠀀😀\x00\udfff\u200d\ufdd0"
    cut = rng.randrange(len(source) + 1)
    expected = "".join(dict.fromkeys(ch for ch in source
                                     if category(ch) not in {"Cc", "Cs"}))
    assert unique_characters((source[:cut], source[cut:])) == expected


@pytest.mark.parametrize("seed", range(4500))
def test_html_entities_and_malformed_tag_boundaries_preserve_visible_text(seed):
    rng = random.Random(0x220102 + seed)
    visible = "".join(rng.choice("中𠀀😀é\u200d\u2067\u2028\ufdd0 &<>\"'")
                       for _ in range(1 + seed % 120))
    source = ("<section data-hidden='x'><!-- secret -->" + escape(visible)
              + "<br></wrong></section>")
    assert strip_html(source) == visible
    damaged = "".join(rng.choice(("<", ">", "&", ";", "!--", "-->", "\x00", "字"))
                      for _ in range(seed % 100))
    assert isinstance(strip_html(damaged), str)


@pytest.mark.parametrize("seed", range(4000))
def test_portable_filename_unicode_is_preserved_and_forbidden_scalars_rejected(seed):
    rng = random.Random(0x220103 + seed)
    stem = "字" + "é" * (1 + seed % 8) + "-" + "".join(
        rng.choice("ABCxyz0123中文𠀀😀\u200d\ufdd0") for _ in range(1 + seed % 40))
    assert _output_stem(stem) == stem
    bad = rng.choice(("/", "\\", "\x00", "\x1f", "\x7f", "\ud800", "<", ">", ":", '"', "|", "?", "*"))
    with pytest.raises(CnfontError):
        _output_stem(stem + bad)


@pytest.mark.parametrize("seed", range(4294))
def test_compressed_table_mutations_fail_exact_stream_and_size_checks(seed):
    rng = random.Random(0x220104 + seed)
    payload = rng.randbytes(seed % 2048) + b"glyf" * (seed % 24)
    packed = zlib.compress(payload, seed % 10)
    _validate_zlib(packed, len(payload))
    mutations = (packed + b"x", packed + packed, packed[:-1], packed[:max(0, len(packed) // 2)])
    for mutated in mutations:
        with pytest.raises(CnfontError):
            _validate_zlib(mutated, len(payload))
    for wrong_size in (len(payload) - 1, len(payload) + 1):
        with pytest.raises(CnfontError):
            _validate_zlib(packed, wrong_size)
