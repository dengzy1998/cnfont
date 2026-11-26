"""Collect unique Unicode characters in first-seen order."""

from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable, Union
from unicodedata import category

from .errors import CnfontError

TEXT_EXTENSIONS = frozenset({".txt", ".md", ".html", ".htm", ".css", ".js", ".json", ".vue"})
PathLike = Union[str, Path]


def unique_characters(text: Iterable[str]) -> str:
    """Deduplicate in first-seen order, excluding Unicode Cc controls."""
    return "".join(char for char in dict.fromkeys(text) if category(char) != "Cc")


class _HTMLText(HTMLParser):
    """Retain character data and decoded entities, excluding markup/comments."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def strip_html(text: str) -> str:
    """Strip HTML tags, attributes, declarations and comments."""
    parser = _HTMLText()
    parser.feed(text)
    parser.close()
    return "".join(parser.parts)


def read_text(path: PathLike) -> str:
    """Read UTF-8 (including BOM) or fall back to strict GB18030 decoding."""
    source = Path(path)
    try:
        data = source.read_bytes()
    except OSError as exc:
        raise CnfontError(f"cannot read source '{source}': {exc.strerror or exc}") from exc
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            return data.decode("gb18030")
        except UnicodeDecodeError as exc:
            raise CnfontError(f"cannot decode '{source}' as UTF-8 or GB18030") from exc


def collect_files(paths: Iterable[PathLike]) -> str:
    """Collect supported files, recursively traversing directories in sorted order."""
    parts: list[str] = []
    for value in paths:
        path = Path(value)
        try:
            if not path.exists():
                raise CnfontError(f"source path does not exist: {path}")
            files = sorted(path.rglob("*")) if path.is_dir() else [path]
            for file in files:
                if file.is_file() and file.suffix.lower() in TEXT_EXTENSIONS:
                    content = read_text(file)
                    if file.suffix.lower() in {".html", ".htm"}:
                        content = strip_html(content)
                    parts.append(content)
        except OSError as exc:
            raise CnfontError(f"cannot read source '{path}': {exc.strerror or exc}") from exc
    return unique_characters("".join(parts))
