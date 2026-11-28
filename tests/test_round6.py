"""Round-6 character API, Unicode and bounded-input probes."""

import random
from unicodedata import category

import pytest

from cnfont.charset import strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.report import describe_missing, reduction_percent
from cnfont.subsetter import _css_string, make_css


@pytest.mark.parametrize("chunks", [
    ["中A", "A", "B"], ["", "中文", "文A"], ["😀", "中", "😀"],
    ["first", "second", "first"], ["\u0000中", "\ud800A"], ["  ", "中", "  "]
])
def test_unique_characters_accepts_text_chunks_and_filters_each_chunk(chunks):
    result = unique_characters(chunks)
    assert result == unique_characters("".join(chunks))
    assert all(category(char) not in {"Cc", "Cs"} for char in result)
    result.encode("utf-8")


@pytest.mark.parametrize("seed", range(110))
def test_seeded_chunked_unicode_collection_is_deterministic(seed):
    rng = random.Random(seed + 0x6600)
    alphabet = "中A😀𠀀\u0301\u200d\u00a0\u2028\n\t\ud800\x00"
    chunks = ["".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 30))) for _ in range(rng.randrange(1, 20))]
    first = unique_characters(chunks)
    second = unique_characters(iter(chunks))
    assert first == second
    assert unique_characters(first) == first
    assert all(category(char) not in {"Cc", "Cs"} for char in first)


@pytest.mark.parametrize("value", [None, 1, b"abc", ["中", 1]])
def test_unique_characters_rejects_non_text_items(value):
    with pytest.raises(TypeError, match="strings"):
        unique_characters(value if isinstance(value, list) else [value])


@pytest.mark.parametrize("family", ["", "a;b", "a}b", "a<b", "a>b", "a\"b", "a\\b", "a\nb", "a\rb", "a\x00b", "a\u2028b", "中😀"])
def test_css_family_escaping_stays_single_quoted_value(family):
    css = make_css(family, "font name.woff2", "woff2")
    assert css.count("font-family:") == 1
    assert "url(\"font%20name.woff2\")" in css
    assert "\x00" not in css
    assert "</style>" not in css


@pytest.mark.parametrize("value", [0, 1, 100, 10**9])
def test_report_reduction_is_finite_and_sign_stable(value):
    assert reduction_percent(value, value) == 0.0
    assert reduction_percent(value, value + 1) <= 0.0 if value else reduction_percent(value, value + 1) == 0.0


@pytest.mark.parametrize("value", [-1, -10, -10**9])
def test_report_rejects_negative_sizes(value):
    with pytest.raises(ValueError, match="cannot be negative"):
        reduction_percent(value, 0)


@pytest.mark.parametrize("characters", ["", "中", "中A", "中" * 21, "😀𠀀"])
def test_missing_character_descriptions_are_unicode_safe(characters):
    rendered = describe_missing(characters)
    if characters:
        assert "U+" in rendered
    else:
        assert rendered == "none"


@pytest.mark.parametrize("seed", range(40))
def test_seeded_malformed_html_collection_never_leaks_controls(seed):
    rng = random.Random(seed + 0x6700)
    alphabet = '<>/!="\'&;#x0123中𠀀😀\u0301\u200d\u00a0\n\t'
    source = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 700)))
    result = unique_characters(strip_html(source))
    assert result == unique_characters(result)
    assert all(category(char) not in {"Cc", "Cs"} for char in result)
    result.encode("utf-8")


@pytest.mark.parametrize("count", [0, 1, 2, 7, 64])
def test_unique_characters_order_is_first_seen_across_many_chunks(count):
    chunks = [chr(0x4E00 + i) + chr(0x4E00 + (count - i) % 20) for i in range(count)]
    result = unique_characters(chunks)
    assert result == unique_characters("".join(chunks))
