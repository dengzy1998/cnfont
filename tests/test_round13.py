"""Round 13: generated Unicode collection and compressed-stream probes."""
import random
from unicodedata import category

import brotli
import pytest
import zlib

from cnfont.charset import collect_files, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _validate_brotli, _validate_zlib


@pytest.mark.parametrize("seed", range(600))
def test_unicode_chunk_collection_matches_first_seen_category_oracle(seed):
    rng = random.Random(0xC130 + seed)
    alphabet = "AB中字😀\u0301\u200d\n\r\0\ud800\ufffe\U000323b0"
    chunks = ["".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 90)))
              for _ in range(rng.randrange(1, 14))]
    expected = "".join(dict.fromkeys(
        char for chunk in chunks for char in chunk
        if category(char) not in {"Cc", "Cs"}
    ))
    assert unique_characters(iter(chunks)) == expected


@pytest.mark.parametrize("seed", range(500))
def test_directory_collection_uses_sorted_file_order_and_strict_decoding(seed, tmp_path):
    rng = random.Random(0xC230 + seed)
    root = tmp_path / "sources"
    root.mkdir()
    contents = {}
    alphabet = "AB中😀\u0301\u200d\ufffe"
    for index in range(1 + seed % 5):
        name = f"{rng.randrange(1000):04d}-{index}.txt"
        value = "".join(rng.choice(alphabet) for _ in range(rng.randrange(1, 50)))
        contents[name] = value
        # Exercise both supported decoding paths with files that have identical
        # text semantics after decoding.
        encoding = "gb18030" if seed % 2 and all(ord(char) < 128 or "\u4e00" <= char <= "\u9fff" for char in value) else "utf-8"
        (root / name).write_bytes(value.encode(encoding))

    expected = "".join(dict.fromkeys(
        char for name in sorted(contents) for char in contents[name]
        if category(char) not in {"Cc", "Cs"}
    ))
    assert collect_files([root]) == expected


@pytest.mark.parametrize("codec", ["zlib", "brotli"])
@pytest.mark.parametrize("seed", range(400))
def test_real_compressed_streams_reject_truncation_and_wrong_expanded_sizes(codec, seed):
    rng = random.Random((0xC330 if codec == "zlib" else 0xC430) + seed)
    raw = rng.randbytes(1 + seed * 17)
    if codec == "zlib":
        encoded, validate = zlib.compress(raw), _validate_zlib
    else:
        encoded, validate = brotli.compress(raw), _validate_brotli

    validate(encoded, len(raw))
    with pytest.raises(CnfontError):
        validate(encoded, len(raw) - 1)
    with pytest.raises(CnfontError):
        validate(encoded, len(raw) + 1)
    with pytest.raises(CnfontError):
        validate(encoded[:-1], len(raw))
