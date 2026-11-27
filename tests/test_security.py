"""Hostile paths, font data, character sources and publication failures."""
import os
import random
import struct
import zlib
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

from cnfont.charset import collect_files, read_text, strip_html, unique_characters
from cnfont.errors import CnfontError
from cnfont.subsetter import load_font, make_css, subset_font


@pytest.mark.parametrize('stem', ['', '.', '..', '../escape', '..\\escape', '/tmp/escape', 'a/b', 'a\\b', 'a\0b', 'a\nb', 'a\rb', 'a\tb', '\ud800'])
def test_output_traversal_rejected_without_files(font_path, tmp_path, stem):
    output = tmp_path / 'out'
    with pytest.raises(CnfontError, match='output name'):
        subset_font(font_path, '中', output, output_name=stem)
    assert not output.exists()


@pytest.mark.parametrize('kind', ['file', 'directory', 'dangling', 'loop'])
def test_recursive_collection_excludes_symlinks(tmp_path, kind):
    root = tmp_path / 'root'
    root.mkdir()
    (root / 'safe.txt').write_text('安全')
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'secret.txt').write_text('秘密')
    target = {'file': outside / 'secret.txt', 'directory': outside, 'dangling': tmp_path / 'missing', 'loop': root}[kind]
    (root / 'linked.txt').symlink_to(target, target_is_directory=target.is_dir())
    assert collect_files([root]) == '安全'


@pytest.mark.parametrize('dangling', [False, True])
def test_explicit_symlink_source_rejected(tmp_path, dangling):
    target = tmp_path / 'target.txt'
    if not dangling:
        target.write_text('秘密')
    link = tmp_path / 'link.txt'
    link.symlink_to(target)
    with pytest.raises(CnfontError, match='symlink'):
        collect_files([link])


@pytest.mark.parametrize('name', ['fixture-subset.ttf', 'font.css'])
def test_output_symlink_does_not_modify_victim(font_path, tmp_path, name):
    output = tmp_path / 'out'
    output.mkdir()
    victim = tmp_path / 'victim'
    victim.write_bytes(b'original')
    (output / name).symlink_to(victim)
    with pytest.raises(CnfontError, match='symlink'):
        subset_font(font_path, '中', output, output_format='ttf')
    assert victim.read_bytes() == b'original'
    assert sorted(p.name for p in output.iterdir()) == [name]


@pytest.mark.parametrize('existing', [False, True])
def test_second_publish_failure_rolls_back_first(font_path, tmp_path, monkeypatch, existing):
    output = tmp_path / 'out'
    output.mkdir()
    if existing:
        (output / 'fixture-subset.ttf').write_bytes(b'old font')
        (output / 'font.css').write_bytes(b'old css')
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    replace = os.replace
    def fail_css(source, target):
        if Path(source).name == 'font.css':
            raise OSError('publish failure')
        replace(source, target)
    monkeypatch.setattr('cnfont.subsetter.os.replace', fail_css)
    with pytest.raises(CnfontError, match='publish failure'):
        subset_font(font_path, '中', output, output_format='ttf')
    assert {p.name: p.read_bytes() for p in output.iterdir()} == before


@pytest.mark.parametrize('name', ['fixture-subset.ttf', 'font.css'])
def test_directory_output_rejected_before_publication(font_path, tmp_path, name):
    output = tmp_path / 'out'
    (output / name).mkdir(parents=True)
    with pytest.raises(CnfontError, match='regular file'):
        subset_font(font_path, '中', output, output_format='ttf')
    assert sorted(p.name for p in output.iterdir()) == [name]


@pytest.mark.parametrize('value', ['\ud800', '\udfff', '\ud800A', 'A\0B', '\n中\r文', 'A\tA'])
def test_control_and_surrogate_characters_do_not_enter_font_charset(value):
    result = unique_characters(value)
    assert all(not (ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF) for c in result)
    result.encode('utf-8')


@pytest.mark.parametrize('family', ['</style><script>x</script>', 'a";src:url(evil);/*', 'a\\b', 'a\nb', 'a\0b'])
def test_css_metadata_is_escaped(family):
    css = make_css(family, '中"#?.woff2', 'woff2')
    assert '</style>' not in css
    assert css.count('src:') == 1 or '\\"' in css
    assert '%22%23%3F.woff2' in css
    assert '\x00' not in css


@pytest.mark.parametrize('magic', [b'wOFF', b'wOF2'])
def test_declared_decompression_bomb_rejected(tmp_path, magic):
    path = tmp_path / 'bomb.woff'
    data = bytearray(48)
    data[:4] = magic
    data[16:20] = (256 * 1024 * 1024 + 1).to_bytes(4, 'big')
    path.write_bytes(data)
    with pytest.raises(CnfontError, match='size limit'):
        load_font(path)


def test_woff_table_expansion_cannot_lie_about_size(tmp_path):
    path = tmp_path / 'bomb.woff'
    compressed = zlib.compress(b'A' * 100000)
    header = bytearray(44)
    header[:4] = b'wOFF'
    header[12:14] = (1).to_bytes(2, 'big')
    header[16:20] = (200).to_bytes(4, 'big')
    path.write_bytes(header + struct.pack('>4sLLLL', b'cmap', 64, len(compressed), 1000, 0) + compressed)
    with pytest.raises(CnfontError, match='compressed table'):
        load_font(path)


@pytest.mark.parametrize('size', [0, 1, 3, 4, 12, 24, 43])
def test_truncated_woff_headers_are_friendly(tmp_path, size):
    path = tmp_path / 'bad.woff'
    path.write_bytes((b'wOFF' + b'\0' * 44)[:size])
    with pytest.raises(CnfontError):
        load_font(path)


def test_physical_font_size_limit(font_path, monkeypatch):
    monkeypatch.setattr('cnfont.subsetter.MAX_FONT_BYTES', 8)
    with pytest.raises(CnfontError, match='size limit'):
        load_font(font_path)


def test_source_size_limit_is_enforced_before_decode(tmp_path):
    path = tmp_path / 'large.txt'
    path.write_bytes(b'A' * 20)
    with pytest.raises(CnfontError, match='size limit'):
        read_text(path, limit=10)


def test_aggregate_budget_stops_many_small_files(tmp_path, monkeypatch):
    for i in range(4):
        (tmp_path / f'{i}.txt').write_text('abc')
    monkeypatch.setattr('cnfont.charset.MAX_TOTAL_BYTES', 8)
    with pytest.raises(CnfontError, match='size limit'):
        collect_files([tmp_path])


def test_file_count_budget_includes_unsupported_files(tmp_path, monkeypatch):
    for i in range(4):
        (tmp_path / f'{i}.bin').touch()
    monkeypatch.setattr('cnfont.charset.MAX_SOURCE_FILES', 2)
    with pytest.raises(CnfontError, match='file count'):
        collect_files([tmp_path])


def test_fifo_text_source_rejected_without_blocking(tmp_path):
    path = tmp_path / 'pipe.txt'
    os.mkfifo(path)
    with pytest.raises(CnfontError, match='regular file'):
        collect_files([path])


@pytest.mark.parametrize('seed', range(24))
def test_deterministic_mutated_fonts_fail_cleanly_or_remain_readable(font_path, tmp_path, seed):
    data = bytearray(font_path.read_bytes())
    rng = random.Random(seed)
    for _ in range(1 + seed % 5):
        data[rng.randrange(len(data))] = rng.randrange(256)
    bad = tmp_path / 'mutated.ttf'
    bad.write_bytes(data)
    try:
        report = subset_font(bad, '中A', tmp_path / 'out', output_format='ttf')
    except CnfontError:
        assert not (tmp_path / 'out' / 'font.css').exists()
    else:
        with TTFont(report.font_path) as font:
            assert font.getGlyphOrder()


@pytest.mark.parametrize('stem', ['C:escape', 'x:y', 'x*', 'x?', 'x|', 'x"', 'x<', 'x>'])
def test_cross_platform_special_output_names_rejected(font_path, tmp_path, stem):
    with pytest.raises(CnfontError, match='output name'):
        subset_font(font_path, '中', tmp_path / 'out', output_name=stem)


def test_directory_order_matches_sorted_paths(tmp_path):
    (tmp_path / 'a').mkdir()
    (tmp_path / 'a' / 'b.txt').write_text('first')
    (tmp_path / 'z.txt').write_text('last')
    assert collect_files([tmp_path]) == unique_characters('firstlast')


def test_empty_directory_tree_counts_against_budget(tmp_path, monkeypatch):
    for i in range(4):
        (tmp_path / str(i)).mkdir()
    monkeypatch.setattr('cnfont.charset.MAX_SOURCE_FILES', 2)
    with pytest.raises(CnfontError, match='file count'):
        collect_files([tmp_path])


def test_directory_depth_limit_is_friendly(tmp_path, monkeypatch):
    (tmp_path / 'a' / 'b' / 'c').mkdir(parents=True)
    monkeypatch.setattr('cnfont.charset.MAX_SOURCE_DEPTH', 2)
    with pytest.raises(CnfontError, match='depth'):
        collect_files([tmp_path])


def test_directory_rename_cannot_redirect_descriptor_anchored_reads(tmp_path, monkeypatch):
    root, outside = tmp_path / 'root', tmp_path / 'outside'
    root.mkdir()
    outside.mkdir()
    (root / 'text.txt').write_text('安全')
    (outside / 'text.txt').write_text('秘密')
    import cnfont.charset as charset
    original = charset.read_text
    def swap_then_read(path, limit, **kwargs):
        root.rename(tmp_path / 'original')
        root.symlink_to(outside, target_is_directory=True)
        return original(path, limit, **kwargs)
    monkeypatch.setattr(charset, 'read_text', swap_then_read)
    assert collect_files([root]) == '安全'


def test_output_link_loop_is_friendly(font_path, tmp_path):
    output = tmp_path / 'out'
    output.mkdir()
    link = output / 'font.css'
    link.symlink_to(link)
    with pytest.raises(CnfontError):
        subset_font(font_path, '中', output)
    assert link.is_symlink()


def test_source_replacement_after_preflight_does_not_change_font(font_path, tmp_path, monkeypatch):
    import cnfont.subsetter as subsetter
    original = subsetter._check_font_size
    def swap(data):
        original(data)
        font_path.write_bytes(b'not a font')
    monkeypatch.setattr(subsetter, '_check_font_size', swap)
    font = load_font(font_path)
    try:
        assert ord('中') in font.getBestCmap()
    finally:
        font.close()


@pytest.mark.parametrize('expected', [0, 1, 10, 100])
def test_brotli_stream_cannot_exceed_declared_size(expected):
    import brotli
    from cnfont.subsetter import _validate_brotli
    with pytest.raises(CnfontError, match='expanded size'):
        _validate_brotli(brotli.compress(b'A' * 10000), expected)


@pytest.mark.parametrize('data', [b'', b'bad', b'\xff' * 100])
def test_invalid_brotli_is_friendly(data):
    from cnfont.subsetter import _validate_brotli
    with pytest.raises(CnfontError):
        _validate_brotli(data, 100)


def test_brotli_exact_size_is_accepted():
    import brotli
    from cnfont.subsetter import _validate_brotli
    _validate_brotli(brotli.compress(b'A' * 100), 100)


def test_woff2_directory_size_cannot_bypass_header_limit(tmp_path):
    from fontTools.ttLib.woff2 import packBase128
    header = bytearray(48)
    header[:4] = b'wOF2'
    header[12:14] = (1).to_bytes(2, 'big')
    header[16:20] = (100).to_bytes(4, 'big')
    # Tag zero is cmap; its original length is independent of totalSfntSize.
    path = tmp_path / 'bomb.woff2'
    path.write_bytes(header + b'\x00' + packBase128(256 * 1024 * 1024 + 1))
    with pytest.raises(CnfontError, match='expanded font exceeds'):
        load_font(path)


@pytest.mark.parametrize('magic,offset', [(b'wOFF', 24), (b'wOF2', 28)])
def test_metadata_budget_is_independent_of_table_sizes(tmp_path, magic, offset):
    import brotli
    header = bytearray(48)
    header[:4] = magic
    data = b''
    if magic == b'wOF2':
        data = brotli.compress(b'')
        header[20:24] = len(data).to_bytes(4, 'big')
    header[offset:offset + 12] = struct.pack('>LLL', 48, 1, 10 * 1024 * 1024 + 1)
    path = tmp_path / 'metadata.woff'
    path.write_bytes(header + data)
    with pytest.raises(CnfontError, match='metadata exceeds'):
        load_font(path)


@pytest.mark.parametrize('stem', ['CON', 'con', 'PRN', 'AUX', 'NUL', 'COM1', 'COM9', 'LPT1', 'LPT9', 'CON.foo'])
def test_reserved_windows_device_stems_rejected(font_path, tmp_path, stem):
    with pytest.raises(CnfontError, match='reserved Windows'):
        subset_font(font_path, '中', tmp_path / 'out', output_name=stem)


@pytest.mark.parametrize('seed', range(74))
def test_seeded_malformed_html_and_unicode_collection_is_stable(seed):
    alphabet = '<>/!="\'&;#x0123中𠀀😀\u0301\u200d\u00a0\n'
    rng = random.Random(seed)
    source = ''.join(rng.choice(alphabet) for _ in range(rng.randrange(0, 600)))
    first = strip_html(source)
    second = strip_html(source)
    assert first == second
    collected = unique_characters(first)
    assert unique_characters(collected) == collected
    assert all(0xD800 > ord(char) or ord(char) > 0xDFFF for char in collected)
    collected.encode('utf-8')
