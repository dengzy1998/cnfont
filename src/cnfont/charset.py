"""Collect unique Unicode characters in first-seen order."""

import os
import stat
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable, Union
from unicodedata import category

from .errors import CnfontError

TEXT_EXTENSIONS = frozenset({".txt", ".md", ".html", ".htm", ".css", ".js", ".json", ".vue"})
PathLike = Union[str, Path]
MAX_TEXT_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_SOURCE_FILES = 10_000
MAX_SOURCE_DEPTH = 64


def unique_characters(text: Iterable[str]) -> str:
    """Deduplicate text chunks in first-seen order.

    The public API accepts a string, an iterator of characters, or an
    iterator of text chunks.  Flattening chunks here keeps all collection
    paths on the same Unicode filtering and ordering contract.
    """
    seen = {}
    for chunk in text:
        if not isinstance(chunk, str):
            raise TypeError("character input must contain strings")
        for char in chunk:
            if category(char) not in {"Cc", "Cs"}:
                seen.setdefault(char, None)
    return "".join(seen)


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


def _read_bounded(stream, limit: int) -> bytes:
    """Read through EOF or limit+1 without reserving the full input budget."""
    parts, remaining = [], limit + 1
    while remaining > 0:
        part = stream.read(min(64 * 1024, remaining))
        if not part:
            break
        parts.append(part)
        remaining -= len(part)
    return b"".join(parts)


def read_text(path: PathLike, limit: int = MAX_TEXT_BYTES, *, _dir_fd=None) -> str:
    """Read UTF-8 (including BOM) or fall back to strict GB18030 decoding."""
    source = Path(path)
    try:
        if source.is_symlink() and _dir_fd is None:
            raise CnfontError(f"source symlinks are not supported: {source}")
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(source.name, flags, dir_fd=_dir_fd) if _dir_fd is not None else os.open(source, flags)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise CnfontError(f"source must be a regular file: {source}")
            if info.st_size > limit:
                raise CnfontError(f"source exceeds size limit: {source}")
            data = _read_bounded(stream, limit)
            if len(data) > limit:
                raise CnfontError(f"source exceeds size limit: {source}")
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
    characters = dict()
    total, count = 0, 0

    def source_files(path, depth=0, parent_fd=None):
        nonlocal count
        if depth > MAX_SOURCE_DEPTH:
            raise CnfontError("source directory depth exceeds limit")
        if parent_fd is None and path.is_symlink():
            raise CnfontError(f"source symlinks are not supported: {path}")
        if parent_fd is None and not path.exists():
            raise CnfontError(f"source path does not exist: {path}")
        if parent_fd is None and not path.is_dir():
            count += 1
            if count > MAX_SOURCE_FILES:
                raise CnfontError("source file count exceeds limit")
            yield path, None
            return
        # Anchor recursive reads to directory descriptors on POSIX, so swapping
        # a directory name for a symlink cannot redirect a collected file.
        anchored = os.open in os.supports_dir_fd and os.scandir in os.supports_fd
        fd = None
        try:
            if anchored:
                flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                fd = os.open(path.name, flags, dir_fd=parent_fd) if parent_fd is not None else os.open(path, flags)
            entries = []
            with os.scandir(fd if fd is not None else path) as scan:
                for entry in scan:
                    count += 1
                    if count > MAX_SOURCE_FILES:
                        raise CnfontError("source file count exceeds limit")
                    entries.append(entry)
            for entry in sorted(entries, key=lambda e: e.name):
                if entry.is_symlink():
                    continue
                child = path / entry.name
                if entry.is_dir(follow_symlinks=False):
                    yield from source_files(child, depth + 1, fd)
                else:
                    yield child, fd
        finally:
            if fd is not None:
                os.close(fd)

    for value in paths:
        path = Path(value)
        try:
            for file, directory_fd in source_files(path):
                if file.suffix.lower() not in TEXT_EXTENSIONS:
                    continue
                # Charge the actual decoded text conservatively (GB18030 may expand).
                content = read_text(file, min(MAX_TEXT_BYTES, MAX_TOTAL_BYTES - total), _dir_fd=directory_fd)
                total += len(content.encode("utf-8"))
                if total > MAX_TOTAL_BYTES:
                    raise CnfontError("source total size limit exceeded")
                if file.suffix.lower() in {".html", ".htm"}:
                    content = strip_html(content)
                characters.update(dict.fromkeys(unique_characters(content)))
        except (OSError, ValueError, RuntimeError) as exc:
            raise CnfontError(f"cannot read source '{path}': {exc}") from exc
    return "".join(characters)
