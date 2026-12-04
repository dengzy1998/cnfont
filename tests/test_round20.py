"""Round 20: Unicode scalar, compressed-stream, CSS and malformed font contracts."""
from html import escape
from urllib.parse import unquote
from unicodedata import category
import random
import struct
import zlib
import pytest
from cnfont.charset import unique_characters, strip_html
from cnfont.errors import CnfontError
from cnfont.subsetter import _validate_zlib, _output_stem, make_css, load_font


def scalars(r, count):
    return ''.join(chr(r.randrange(0x110000)) for _ in range(count))


@pytest.mark.parametrize('seed', range(2100))
def test_full_unicode_range_chunk_invariance_and_idempotence(seed):
    r = random.Random(0x200101 + seed)
    text = scalars(r, 1 + seed % 140) + '中😀𠀀é\x00\ud800\u200d'
    width = 1 + r.randrange(15)
    expected = ''.join(dict.fromkeys(c for c in text if category(c) not in {'Cc', 'Cs'}))
    result = unique_characters(text[i:i + width] for i in range(0, len(text), width))
    assert result == expected
    assert unique_characters(result + result) == expected


@pytest.mark.parametrize('seed', range(2100))
def test_entities_comments_and_malformed_html_preserve_visible_payload(seed):
    r = random.Random(0x200102 + seed)
    text = ''.join(r.choice('中😀𠀀é\u200d\u2067<>&"') for _ in range(1 + seed % 90))
    source = '<div title="hidden"><!-- hidden --><b>' + escape(text) + '</i></b></div>'
    assert strip_html(source) == text
    malformed = ''.join(r.choice(('<', '>', '<![', ']]>', '<!--', '-->', '&;', '\x00', '中', '\n', "'")) for _ in range(seed % 80))
    assert isinstance(strip_html(malformed), str)


@pytest.mark.parametrize('seed', range(2100))
def test_zlib_exact_size_and_corruption_rejected(seed):
    r = random.Random(0x200103 + seed)
    raw = r.randbytes(seed % 200) + b'FONT' * (seed % 50)
    compressed = zlib.compress(raw, level=seed % 10)
    _validate_zlib(compressed, len(raw))
    for data, size in ((compressed, len(raw) + 1), (compressed[:-1], len(raw)), (compressed + b'junk', len(raw)), (compressed + compressed, len(raw))):
        with pytest.raises(CnfontError):
            _validate_zlib(data, size)
    if raw:
        with pytest.raises(CnfontError):
            _validate_zlib(compressed, len(raw) - 1)


@pytest.mark.parametrize('seed', range(2100))
def test_filename_rejection_uses_portable_component_rules(seed):
    r = random.Random(0x200104 + seed)
    good = '字' + ''.join(r.choice('中𠀀😀éabc-_') for _ in range(1 + seed % 60))
    assert _output_stem(good) == good
    invalid = r.choice(('/','\\','\x00','\x1f','\ud800','<','>',':','"','|','?','*'))
    with pytest.raises(CnfontError):
        _output_stem(good + invalid + good)
    reserved = r.choice(('CON','PRN','AUX','NUL','CONIN$','CONOUT$','COM1','LPT9','COM¹','LPT²'))
    with pytest.raises(CnfontError):
        _output_stem(reserved.lower() + r.choice(('', '.ttf', ' .woff')))


@pytest.mark.parametrize('seed', range(2029))
def test_css_strings_and_relative_url_round_trip(seed):
    r = random.Random(0x200105 + seed)
    family = ''.join(r.choice('中𠀀😀abc"\\\n\r\x00<>') for _ in range(1 + seed % 80))
    filename = '字' + ''.join(r.choice('中𠀀😀abc #?%&"') for _ in range(1 + seed % 60)) + '.woff2'
    css = make_css(family, filename, 'woff2')
    encoded = css.split('src: url("', 1)[1].split('")', 1)[0]
    assert unquote(encoded) == filename
    assert css.count('\n') == 5
    assert '<' not in css and '>' not in css and '\x00' not in css
    assert 'font-display: swap;' in css


@pytest.mark.parametrize('seed', range(100))
def test_bounded_sfnt_directory_fuzz_returns_friendly_error(seed, tmp_path):
    r = random.Random(0x200106 + seed)
    # Valid sfnt magic, but randomized/truncated table directory and offsets.
    data = b'\x00\x01\x00\x00' + struct.pack('>HHHH', 1 + seed % 15, 0, 0, 0) + r.randbytes(seed % 90)
    path = tmp_path / 'font.ttf'; path.write_bytes(data)
    with pytest.raises(CnfontError):
        load_font(path)
