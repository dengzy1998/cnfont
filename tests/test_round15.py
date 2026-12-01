"""Round 15: independent source, CSS, container and malformed-input oracles."""
from html import escape
from io import BytesIO
import random
import struct
from unicodedata import category
from urllib.parse import quote

import pytest
from fontTools.ttLib import TTFont

from cnfont.charset import _HTMLText, _read_bounded, collect_files, strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _check_font_size, load_font, make_css, subset_font


def text_for(rng, count):
    return "".join(rng.choice("国中ABZ😀e\u0301\u200d\u2028\u2067\ue000\ufffe\U000323b0") for _ in range(count))


def filtered(value):
    return "".join(dict.fromkeys(c for c in value if category(c) not in {'Cc', 'Cs'}))


@pytest.mark.parametrize("seed", range(500))
def test_html_incremental_entity_decoding_and_rawtext_have_separate_contracts(seed):
    rng = random.Random(0xC15001 + seed)
    value = text_for(rng, 35) + '&<>"'
    raw = f'const x="{seed}&amp;<tag>";'
    html = f'<!--hidden--><p data-hidden="ignored">{escape(value)}</p><script>{raw}</script><style>{raw}</style>'
    parser = _HTMLText()
    position = 0
    while position < len(html):
        size = rng.randrange(1, 17)
        parser.feed(html[position:position + size])
        position += size
    parser.close()
    assert "".join(parser.parts) == value + raw + raw
    assert strip_html(html) == value + raw + raw
    assert unique_characters(parser.parts) == filtered(value + raw)


@pytest.mark.parametrize("seed", range(400))
def test_nested_directory_collection_matches_sorted_depth_first_oracle(seed, tmp_path):
    rng = random.Random(0xC15002 + seed)
    root = tmp_path / 'sources'; root.mkdir()
    expected = {}
    for directory in ('a', 'a/deeper', 'b', 'z'):
        parent = root / directory; parent.mkdir(exist_ok=True)
        for index, suffix in enumerate(('.TXT', '.HtMl', '.md', '.ignored')):
            value = f'{directory}:{seed}:{index}:' + text_for(rng, 18)
            path = parent / f'{index}{suffix}'
            path.write_text('<p title="hidden">' + escape(value) + '</p>' if index == 1 else value, encoding='utf-8')
            if index < 3:
                expected[path.relative_to(root).as_posix()] = value
    # Components rather than full path strings describe depth-first traversal.
    ordered = sorted(expected, key=lambda p: tuple(p.split('/')))
    assert collect_files([root]) == filtered(''.join(expected[p] for p in ordered))
    assert collect_files([root, root]) == collect_files([root])


@pytest.mark.parametrize("seed", range(400))
def test_bounded_reader_handles_short_reads_and_exact_eof(seed):
    rng = random.Random(0xC15003 + seed)
    raw = rng.randbytes(rng.randrange(0, 20000))
    class ShortReader:
        def __init__(self):
            self.stream = BytesIO(raw)
            self.requests = []
        def read(self, size):
            self.requests.append(size)
            return self.stream.read(min(size, 1 + seed % 41))
    for limit in (0, max(0, len(raw) - 1), len(raw), len(raw) + 1):
        stream = ShortReader()
        assert _read_bounded(stream, limit) == raw[:limit + 1]
        assert all(0 < size <= 65536 for size in stream.requests)


@pytest.mark.parametrize("seed", range(400))
def test_css_family_escaping_and_relative_urls_match_independent_oracle(seed):
    rng = random.Random(0xC15004 + seed)
    family = '字体' + ''.join(rng.choice('AB😀"\\<>\t\n\x00\x7f') for _ in range(30))
    filename = f'字体 {seed} #%😀.woff2'
    expected = []
    for c in family:
        if c in '"\\': expected.append('\\' + c)
        elif ord(c) < 32 or ord(c) == 127 or c in '<>': expected.append('\\%x ' % ord(c))
        else: expected.append(c)
    fmt = ('ttf', 'woff', 'woff2')[seed % 3]
    cff = bool(seed % 2)
    css = make_css(family, filename, fmt, cff)
    assert f'font-family: "{"".join(expected)}";' in css
    assert f'url("{quote(filename)}")' in css
    expected_format = {'ttf': 'opentype' if cff else 'truetype', 'woff': 'woff', 'woff2': 'woff2'}[fmt]
    assert f'format("{expected_format}")' in css
    assert css.count('@font-face') == 1 and css.count('font-display: swap;') == 1
    assert '<' not in css and '>' not in css


@pytest.mark.parametrize("seed", range(300))
def test_compressed_font_roundtrip_then_resubset_preserves_coverage(seed, font_path, tmp_path):
    rng = random.Random(0xC15005 + seed)
    text = '中A' + text_for(rng, 30)
    fmt = ('ttf', 'woff', 'woff2')[seed % 3]
    first = subset_font(font_path, [text[:8], text[8:]], tmp_path/'first', output_format=fmt)
    with TTFont(font_path) as original:
        available = set(original.getBestCmap())
    requested = filtered(text)
    expected_present = ''.join(c for c in requested if ord(c) in available)
    assert first.requested == requested and first.present == expected_present
    assert first.missing == ''.join(c for c in requested if ord(c) not in available)
    with load_font(first.font_path) as loaded:
        assert set(loaded.getBestCmap() or {}) == set(map(ord, expected_present))
    second = subset_font(first.font_path, text, tmp_path/'second', output_format='ttf')
    assert (second.requested, second.present, second.missing) == (first.requested, first.present, first.missing)
    with TTFont(second.font_path) as loaded:
        assert set(loaded.getBestCmap() or {}) == set(map(ord, expected_present))
    assert first.css_path.is_file() and second.css_path.is_file()


@pytest.mark.parametrize("seed", range(500))
def test_mutated_font_loader_returns_usable_core_or_friendly_error(seed, font_path):
    rng = random.Random(0xC15000 + seed)
    data = bytearray(font_path.read_bytes())
    for _ in range(1 + seed % 8):
        pos = rng.randrange(len(data)); data[pos] = rng.randrange(256)
    font_path.write_bytes(data)
    try:
        font = load_font(font_path)
    except CnfontError:
        return
    with font:
        assert font.getGlyphOrder()
        assert font.getBestCmap() is None or isinstance(font.getBestCmap(), dict)
        for tag in ('name', 'glyf', 'CFF ', 'CFF2'):
            if tag in font: font[tag]


@pytest.mark.parametrize("seed", range(400))
def test_compressed_container_metadata_bounds_are_checked_before_fonttools(seed, font_path):
    fmt = ('woff', 'woff2')[seed % 2]
    with TTFont(font_path) as font:
        font.flavor = fmt
        output = BytesIO(); font.save(output)
    original = output.getvalue()
    _check_font_size(original)
    data = bytearray(original)
    # WOFF uses offset 24 for metadata; WOFF2 uses 28. All three malformed
    # cases have independently impossible offset/length combinations.
    position = 24 if fmt == 'woff' else 28
    offset, compressed, expanded = ((len(data) + seed + 1, 1, 1),
                                     (0, 1 + seed, 1),
                                     (len(data) - 1, 2 + seed, 1))[seed % 3]
    struct.pack_into('>LLL', data, position, offset, compressed, expanded)
    with pytest.raises(CnfontError, match='metadata bounds'):
        _check_font_size(bytes(data))
