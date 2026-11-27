"""Real container round trips, strict face selection and accounting contracts."""
import pytest
from fontTools.ttLib import TTFont
from cnfont.errors import CnfontError
from cnfont.subsetter import load_font, subset_font


@pytest.mark.parametrize('container', ['ttf', 'woff', 'woff2'])
@pytest.mark.parametrize('index', [1, 2, 9, 255, 65536, 2**63])
def test_noncollection_face_index_is_not_silently_ignored(font_path, tmp_path, container, index):
    source = tmp_path / ('source.' + container)
    with TTFont(font_path) as font:
        font.flavor = None if container == 'ttf' else container
        font.save(source)
    output = tmp_path / 'out'
    with pytest.raises(CnfontError, match='zero.*noncollection'):
        subset_font(source, '中A', output, font_index=index)
    assert not output.exists()


@pytest.mark.parametrize('container', ['ttf', 'woff', 'woff2'])
@pytest.mark.parametrize('charset', ['中', 'AAB中国', '中龙😀', ' \t\n中A', '文字网站，。！？'])
@pytest.mark.parametrize('kind', ['literal', 'iterator', 'duplicates', 'controls', 'supplementary', 'surrogates', 'missing', 'reverse'])
def test_actual_subset_cmap_and_report_contract(font_path, tmp_path, container, charset, kind):
    text = {'duplicates': charset * 3, 'controls': '\0\x7f' + charset,
            'supplementary': charset + '𠀀', 'surrogates': '\ud800' + charset,
            'missing': charset + '龙', 'reverse': charset[::-1]}.get(kind, charset)
    characters = iter(text) if kind == 'iterator' else text
    report = subset_font(font_path, characters, tmp_path / 'out', output_format=container)
    from unicodedata import category
    requested = ''.join(c for c in dict.fromkeys(text) if category(c) not in {'Cc', 'Cs'})
    with TTFont(font_path) as original, TTFont(report.font_path) as result:
        expected = {ord(c) for c in requested} & set(original.getBestCmap())
        assert set(result.getBestCmap() or {}) == expected
        assert report.kept_glyphs == len(result.getGlyphOrder())
        assert report.total_glyphs == len(original.getGlyphOrder())
    assert report.requested == requested
    assert report.present == ''.join(c for c in requested if ord(c) in expected)
    assert report.missing == ''.join(c for c in requested if ord(c) not in expected)
    assert report.original_size == font_path.stat().st_size
    assert report.subset_size == report.font_path.stat().st_size
    assert report.font_path.name in report.css_path.read_text()


@pytest.mark.parametrize('size', [0, 1, 65535, 65536, 65537, 131072, 131073])
def test_bounded_file_read_preserves_boundary_bytes(tmp_path, size):
    from cnfont.charset import read_text
    path = tmp_path / 'input.txt'
    path.write_bytes(b'A' * size)
    assert read_text(path, limit=size) == 'A' * size
    if size:
        with pytest.raises(CnfontError, match='size limit'):
            read_text(path, limit=size - 1)


def test_short_reads_do_not_truncate_or_overread():
    from cnfont.charset import _read_bounded
    from io import BytesIO
    class ShortReads(BytesIO):
        def read(self, count=-1):
            return super().read(min(count, 3))
    stream = ShortReads(b'abcdefghijklmnop')
    assert _read_bounded(stream, 9) == b'abcdefghij'
    assert stream.tell() == 10


def test_small_text_does_not_allocate_the_full_safety_budget(tmp_path):
    import tracemalloc
    from cnfont.charset import read_text
    path = tmp_path / 'small.txt'
    path.write_text('中文A', encoding='utf-8')
    tracemalloc.start()
    try:
        assert read_text(path) == '中文A'
        assert tracemalloc.get_traced_memory()[1] < 1024 * 1024
    finally:
        tracemalloc.stop()


def test_small_font_does_not_allocate_the_full_safety_budget(font_path):
    import tracemalloc
    tracemalloc.start()
    try:
        with load_font(font_path) as font:
            assert ord('中') in font.getBestCmap()
        assert tracemalloc.get_traced_memory()[1] < 2 * 1024 * 1024
    finally:
        tracemalloc.stop()
