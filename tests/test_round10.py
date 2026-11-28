"""Round 10: malformed-font boundaries, Unicode references and codec oracles."""
import io
import random
import re
import struct
import zlib
from pathlib import Path

import brotli
import pytest
from fontTools.ttLib import TTFont

from cnfont.charset import _read_bounded, collect_files, strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import _validate_brotli, _validate_zlib, subset_font


@pytest.mark.parametrize('seed', range(160))
def test_mutated_sfnt_tables_have_friendly_boundary_or_valid_output(seed, font_path, tmp_path):
    rng = random.Random(0xA400 + seed)
    data = bytearray(font_path.read_bytes())
    count = int.from_bytes(data[4:6], 'big')
    if seed % 4 == 0:
        # Truncate at arbitrary byte boundaries, including inside directories.
        del data[rng.randrange(len(data)):]
    elif seed % 4 == 1:
        record = 12 + 16 * rng.randrange(count)
        struct.pack_into('>LL', data, record + 8, rng.randrange(2**32), rng.randrange(2**32))
    else:
        for _ in range(1 + seed % 11):
            data[rng.randrange(len(data))] ^= rng.randrange(1, 256)
    source = tmp_path / 'mutated.ttf'
    source.write_bytes(data)
    out = tmp_path / 'out'
    try:
        report = subset_font(source, '中AB😀', out, output_format='ttf')
    except CnfontError:
        assert not list(out.glob('*.ttf'))
        assert not (out / 'font.css').exists()
        assert not list(out.glob('.cnfont-*'))
    else:
        with TTFont(report.font_path) as font:
            assert set(font.getBestCmap() or {}) == set(map(ord, report.present))
            assert report.kept_glyphs == len(font.getGlyphOrder())
        assert report.requested == '中AB😀'
        assert report.subset_size == report.font_path.stat().st_size


@pytest.mark.parametrize('seed', range(120))
def test_html_numeric_references_preserve_supplementary_and_combining_text(seed, tmp_path):
    rng = random.Random(0xA500 + seed)
    chars = [chr(rng.choice([0x4E00, 0x323B0, 0x1F600, 0x301, 0x200D, 0xA0]) + rng.randrange(8))
             for _ in range(40)]
    source = '<p title="hidden"><!--ignored-->' + ''.join(
        f'&#x{ord(ch):x};' if i % 2 else f'&#{ord(ch)};' for i, ch in enumerate(chars)) + '</p>'
    expected = ''.join(chars)
    assert strip_html(source) == expected
    path = tmp_path / 'page.htm'
    path.write_text(source, encoding='utf-8')
    assert collect_files([path]) == ''.join(dict.fromkeys(expected))


class ShortBytes(io.BytesIO):
    def __init__(self, data, chunk):
        super().__init__(data)
        self.chunk = chunk
        self.requests = []

    def read(self, size):
        self.requests.append(size)
        return super().read(min(size, self.chunk))


@pytest.mark.parametrize('seed', range(120))
def test_bounded_reader_handles_short_reads_and_stops_at_budget_plus_one(seed):
    rng = random.Random(0xA600 + seed)
    data = rng.randbytes(seed * 19)
    limit = rng.randrange(len(data) + 1)
    stream = ShortBytes(data, 1 + seed % 23)
    assert _read_bounded(stream, limit) == data[:limit + 1]
    assert stream.tell() <= limit + 1
    assert all(0 < n <= 65536 for n in stream.requests)
    full = ShortBytes(data, 1 + seed % 11)
    assert _read_bounded(full, len(data)) == data


@pytest.mark.parametrize('seed', range(100))
def test_real_codecs_reject_false_expanded_sizes_and_truncation(seed):
    rng = random.Random(0xA700 + seed)
    raw = rng.randbytes(1 + seed * 11)
    for compress, validate in [(zlib.compress, _validate_zlib), (brotli.compress, _validate_brotli)]:
        data = compress(raw)
        validate(data, len(raw))
        for size in [len(raw) - 1, len(raw) + 1]:
            with pytest.raises(CnfontError):
                validate(data, size)
        with pytest.raises(CnfontError):
            validate(data[:-1], len(raw))


@pytest.mark.parametrize('seed', range(80))
def test_cff_roundtrip_preserves_outline_kind_cmap_and_url(seed, otf_path, tmp_path):
    from urllib.parse import unquote
    fmt = ('ttf', 'woff', 'woff2')[seed % 3]
    wanted = ['中', 'A', '中A', 'A中😀'][seed % 4]
    report = subset_font(otf_path, wanted, tmp_path / 'out', output_format=fmt,
                         output_name=f'字体😀 {seed}#%', css_name=f'家族 "{seed}\\')
    with TTFont(report.font_path) as font:
        assert font.sfntVersion == 'OTTO' and 'CFF ' in font
        assert set(font.getBestCmap() or {}) == set(map(ord, wanted.replace('😀', '')))
    css = report.css_path.read_text(encoding='utf-8')
    assert unquote(re.search(r'url\("([^"]+)"\)', css)[1]) == report.font_path.name
    assert report.missing == ('😀' if '😀' in wanted else '')
    assert f'format("{ "opentype" if fmt == "ttf" else fmt }")' in css
    assert not list(report.font_path.parent.glob('.cnfont-*'))


@pytest.mark.parametrize('seed', range(20))
def test_collection_total_budget_charges_decoded_unicode_before_html_filtering(seed, tmp_path, monkeypatch):
    import cnfont.charset as module
    text = '<p title="' + '中' * (seed + 1) + '">A</p>'
    source = tmp_path / 'page.html'
    data = text.encode('gb18030')
    source.write_bytes(data)
    monkeypatch.setattr(module, 'MAX_TOTAL_BYTES', len(text.encode('utf-8')) - 1)
    with pytest.raises(CnfontError, match='size limit'):
        collect_files([source])
    monkeypatch.setattr(module, 'MAX_TOTAL_BYTES', len(text.encode('utf-8')))
    assert collect_files([source]) == 'A'
