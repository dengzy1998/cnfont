"""Round 19 malformed-source, Unicode and font-boundary fuzz probes."""

from html import escape
import random
from unicodedata import category

import pytest

from cnfont.charset import collect_files, strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _output_stem, load_font, make_css


UNICODE = "中漢𠀀かな한😀é\u200d\u200f\u2067\ufe0f\ufdd0\x00\x01\x7f"
HTML_PARTS = ("<p>", "</p>", "<b>", "</i>", "<!--", "-->", "&amp;", "&#x1f600;", "<img alt='", "'>", "<", ">", "\n")


@pytest.mark.parametrize("seed", range(1500))
def test_unique_character_chunks_filter_controls_and_preserve_first_seen_unicode(seed):
    rng = random.Random(0x190101 + seed)
    text = "".join(rng.choice(UNICODE) for _ in range(1 + seed % 240))
    cuts = sorted({0, len(text), *(rng.randrange(len(text) + 1) for _ in range(8))})
    chunks = [text[a:b] for a, b in zip(cuts, cuts[1:])]
    expected = "".join(dict.fromkeys(char for char in text if category(char) not in {"Cc", "Cs"}))
    assert unique_characters(chunks) == expected


@pytest.mark.parametrize("seed", range(1500))
def test_malformed_html_fragment_fuzz_is_deterministic_and_bounded(seed):
    rng = random.Random(0x190102 + seed)
    source = "".join(rng.choice(HTML_PARTS) if rng.randrange(3) else rng.choice(UNICODE) for _ in range(1 + seed % 100))
    cleaned = strip_html(source)
    assert isinstance(cleaned, str)
    assert len(cleaned) <= len(source)


@pytest.mark.parametrize("seed", range(1500))
def test_directory_collection_orders_unicode_paths_and_filters_characters(seed, tmp_path):
    rng = random.Random(0x190103 + seed)
    values = ["".join(rng.choice(UNICODE) for _ in range(1 + (seed + i) % 50)) for i in range(3)]
    names = ("乙.txt", "a.md", "𠀀.txt")
    for name, value in zip(names, values):
        (tmp_path / name).write_text(value, encoding="utf-8")
    expected = unique_characters(values[1] + values[0] + values[2])
    assert collect_files([tmp_path]) == expected


@pytest.mark.parametrize("seed", range(1500))
def test_random_truncated_and_corrupt_font_inputs_fail_as_package_errors(seed, tmp_path):
    rng = random.Random(0x190104 + seed)
    magic = rng.choice((b"wOFF", b"wOF2", b"OTTO", b"\x00\x01\x00\x00"))
    data = magic + rng.randbytes(seed % 95)
    path = tmp_path / "corrupt-font.bin"
    path.write_bytes(data)
    with pytest.raises(CnfontError):
        load_font(path)


@pytest.mark.parametrize("seed", range(1500))
def test_css_and_output_name_unicode_edges_are_escaped_or_rejected(seed):
    rng = random.Random(0x190105 + seed)
    family = "Family" + "".join(rng.choice(UNICODE + "\"\\<>\t\n") for _ in range(1 + seed % 40))
    css = make_css(family, f"字-{seed}.woff2", "woff2")
    assert "font-family: \"" in css
    if '"' in family:
        assert '\\"' in css
    if "\\" in family:
        assert "\\\\" in css
    assert 'src: url("%E5' in css
    stem = "字" + "".join(rng.choice("中文😀abc-_") for _ in range(1 + seed % 30))
    assert _output_stem(stem) == stem
    with pytest.raises(CnfontError):
        _output_stem(stem + "/escape")


@pytest.mark.parametrize("seed", range(599))
def test_html_entity_and_surrogate_policy_remains_explicit(seed):
    rng = random.Random(0x190106 + seed)
    value = "文本" + "".join(rng.choice("中😀𠀀é") for _ in range(1 + seed % 80))
    assert strip_html(f"<p title='{escape(value)}'>{escape(value)} &amp; &#x1f600;</p>") == value + " & 😀"
    assert unique_characters("A\ud800B\udfff\x00\x01") == "AB"
