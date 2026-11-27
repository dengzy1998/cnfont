"""Character collection, file encodings and recursive source discovery."""

from pathlib import Path
from unicodedata import category

import pytest

from cnfont.charset import TEXT_EXTENSIONS, collect_files, read_text, strip_html, unique_characters
from cnfont.errors import CnfontError


@pytest.mark.parametrize("text,expected", [("中国中国A中B", "中国AB"), ("", ""), ("A A\nA", "A "), ("😀中😀", "😀中")])
def test_literal_deduplication(text, expected):
    assert unique_characters(text) == expected


def test_control_characters_removed_without_discarding_other_whitespace():
    controls = "".join(chr(cp) for cp in range(0xA0) if category(chr(cp)) == "Cc")
    retained = "中 \xa0\u3000\u2028\u200dA"
    assert unique_characters(iter(controls + retained + controls + retained)) == retained


@pytest.mark.parametrize("extension", sorted(TEXT_EXTENSIONS))
def test_file_collection_excludes_controls(tmp_path, extension):
    source = tmp_path / ("source" + extension)
    source.write_bytes("中\n国\tA\r\n \r中\x00\x7f\x85".encode("utf-8"))
    characters = collect_files([source])
    assert characters == "中国A "
    assert all(category(char) != "Cc" for char in characters)


@pytest.mark.parametrize("extension", sorted(TEXT_EXTENSIONS))
def test_supported_files(tmp_path, extension):
    source = tmp_path / ("source" + extension)
    source.write_text("中文中文A", encoding="utf-8")
    assert collect_files([source]) == "中文A"


def test_recursive_directory_deterministic_and_filters_extensions(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / "a.txt").write_text("中A", encoding="utf-8")
    (tmp_path / "nested" / "b.MD").write_text("国A", encoding="utf-8")
    (tmp_path / "ignored.png").write_bytes(b"\xff\xff")
    (tmp_path / "ignored.py").write_text("不收集", encoding="utf-8")
    assert collect_files([tmp_path]) == "中A国"


def test_multiple_files_preserve_input_order(tmp_path):
    first, second = tmp_path / "a.txt", tmp_path / "b.txt"
    first.write_text("A中", encoding="utf-8")
    second.write_text("B中", encoding="utf-8")
    assert collect_files([second, first, second]) == "B中A"


@pytest.mark.parametrize("extension", [".html", ".htm", ".HTML"])
def test_html_stripping_in_files(tmp_path, extension):
    path = tmp_path / ("page" + extension)
    path.write_text('<!DOCTYPE html><p class="hidden">中文&amp;A</p><!--不收集-->', encoding="utf-8")
    assert collect_files([path]) == "中文&A"


def test_html_handles_unclosed_markup_entities_and_nested_tags():
    assert strip_html('<div title="属性">中<span>国</span>&#12290;&nbsp;') == "中国。\xa0"


def test_non_html_markup_is_not_stripped(tmp_path):
    path = tmp_path / "literal.txt"
    path.write_text("<中>", encoding="utf-8")
    assert collect_files([path]) == "<中>"


def test_gb18030_fallback(tmp_path):
    path = tmp_path / "legacy.txt"
    path.write_bytes("中文𠀀".encode("gb18030"))
    assert collect_files([path]) == "中文𠀀"


def test_utf8_bom(tmp_path):
    path = tmp_path / "bom.txt"
    path.write_bytes("中文".encode("utf-8-sig"))
    assert collect_files([path]) == "中文"


def test_invalid_encoding_is_friendly(tmp_path):
    path = tmp_path / "bad.txt"
    path.write_bytes(b"\xff\xff")
    with pytest.raises(CnfontError, match="UTF-8 or GB18030"):
        collect_files([path])


def test_missing_source_is_friendly(tmp_path):
    with pytest.raises(CnfontError, match="source path does not exist"):
        collect_files([tmp_path / "absent.txt"])


def test_read_failure_is_friendly(tmp_path):
    with pytest.raises(CnfontError, match="cannot read source"):
        read_text(tmp_path)


def test_permission_failure_is_friendly(tmp_path, monkeypatch):
    path = tmp_path / "source.txt"
    path.touch()
    def denied(*args):
        raise PermissionError(13, "permission denied")
    monkeypatch.setattr("cnfont.charset.os.open", denied)
    with pytest.raises(CnfontError, match="permission denied"):
        collect_files([path])


def test_empty_directory_and_unsupported_explicit_file(tmp_path):
    path = tmp_path / "ignored.bin"
    path.write_bytes(b"\xff")
    assert collect_files([tmp_path, path]) == ""
