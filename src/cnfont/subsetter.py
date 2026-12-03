"""Subset TrueType/OpenType fonts and emit a companion stylesheet."""

import os
import struct
import zlib
import stat
import brotli
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterable, Optional
from urllib.parse import quote
from unicodedata import category

from fontTools import subset
from fontTools.ttLib import TTFont, TTLibError

from .charset import PathLike, _read_bounded, unique_characters
from .errors import CnfontError
from .report import SubsetReport, describe_missing

FORMATS = {"woff2": "woff2", "woff": "woff", "ttf": "truetype"}
# Keep common shaping, kerning, CJK vertical alternates and required variations.
MAX_FONT_BYTES = 128 * 1024 * 1024
MAX_EXPANDED_BYTES = 256 * 1024 * 1024
MAX_METADATA_BYTES = 10 * 1024 * 1024
FONT_ERRORS = (OSError, TTLibError, ValueError, IndexError, ImportError,
               struct.error, KeyError, AssertionError, EOFError, OverflowError,
               RecursionError, zlib.error)


def _validate_zlib(data, expected):
    decoder = zlib.decompressobj()
    decoded = decoder.decompress(data, expected + 1)
    if len(decoded) != expected or not decoder.eof or decoder.unused_data:
        raise CnfontError("invalid WOFF compressed table or metadata")


def _validate_brotli(data, expected):
    """Validate without trusting a codec's unbounded one-shot decompressor."""
    try:
        decoder = brotli.Decompressor()
        decoded = decoder.process(data, output_buffer_limit=expected + 1)
        total = len(decoded)
        while not decoder.is_finished() and total <= expected:
            if decoder.can_accept_more_data():
                raise CnfontError("truncated WOFF2 compressed data")
            decoded = decoder.process(b"", output_buffer_limit=expected - total + 1)
            total += len(decoded)
            if not decoded and not decoder.is_finished():
                raise CnfontError("truncated WOFF2 compressed data")
        if total != expected:
            raise CnfontError("invalid WOFF2 expanded size")
    except TypeError as exc:
        raise CnfontError("bounded WOFF2 decoding requires Brotli >= 1.2.1") from exc
    except brotli.error as exc:
        raise CnfontError(f"invalid WOFF2 compressed data: {exc}") from exc


def _check_font_size(data):
    """Validate compressed sizes and streams before invoking fontTools codecs."""
    with BytesIO(data) as stream:
        header = stream.read(48)
        magic = header[:4]
        if magic not in {b"wOFF", b"wOF2"}:
            return
        if len(header) < (48 if magic == b"wOF2" else 44):
            raise CnfontError("truncated compressed font header")
        if int.from_bytes(header[16:20], "big") > MAX_EXPANDED_BYTES:
            raise CnfontError("expanded font exceeds size limit")
        count = int.from_bytes(header[12:14], "big")
        if magic == b"wOF2":
            from fontTools.ttLib.woff2 import WOFF2DirectoryEntry
            stream.seek(48)
            total, transformed = 0, 0
            for _ in range(count):
                entry = WOFF2DirectoryEntry()
                entry.fromFile(stream)
                total += max(entry.length, entry.origLength)
                transformed += entry.length
                if total > MAX_EXPANDED_BYTES:
                    raise CnfontError("expanded font exceeds size limit")
            compressed = int.from_bytes(header[20:24], "big")
            if compressed > len(data) - stream.tell():
                raise CnfontError("truncated WOFF2 compressed data")
            _validate_brotli(stream.read(compressed), transformed)
            meta_position = 28
        else:
            stream.seek(44)
            total = 0
            for _ in range(count):
                record = stream.read(20)
                if len(record) != 20:
                    raise CnfontError("truncated WOFF directory")
                _, offset, compressed, expanded, _ = struct.unpack(">4sLLLL", record)
                total += expanded
                if total > MAX_EXPANDED_BYTES:
                    raise CnfontError("expanded font exceeds size limit")
                if compressed > expanded or offset + compressed > len(data):
                    raise CnfontError("invalid WOFF table bounds")
                if compressed < expanded:
                    position = stream.tell()
                    stream.seek(offset)
                    _validate_zlib(stream.read(compressed), expanded)
                    stream.seek(position)
            meta_position = 24
        offset, compressed, expanded = struct.unpack(">LLL", header[meta_position:meta_position + 12])
        if expanded > MAX_METADATA_BYTES:
            raise CnfontError("font metadata exceeds size limit")
        if offset or compressed or expanded:
            if not offset or not compressed or offset + compressed > len(data):
                raise CnfontError("invalid font metadata bounds")
            stream.seek(offset)
            validator = _validate_brotli if magic == b"wOF2" else _validate_zlib
            validator(stream.read(compressed), expanded)


LAYOUT_FEATURES = ["kern", "liga", "clig", "ccmp", "locl", "mark", "mkmk", "rlig", "rvrn", "vert", "vrt2"]


def load_font(path: PathLike, font_index: int = 0) -> TTFont:
    """Load a font or TTC face, validating core tables before returning it."""
    if isinstance(font_index, bool) or not isinstance(font_index, int) or font_index < 0:
        raise CnfontError("font index must be a nonnegative integer")
    source = Path(path)
    if source.is_symlink():
        raise CnfontError(f"font symlinks are not supported: {source}")
    if not source.is_file():
        raise CnfontError(f"font file does not exist or is not a file: {source}")
    try:
        fd = os.open(source, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
                     | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise CnfontError("font input must be a regular file")
            if info.st_size > MAX_FONT_BYTES:
                raise CnfontError("font exceeds size limit")
            data = _read_bounded(stream, MAX_FONT_BYTES)
            if len(data) > MAX_FONT_BYTES:
                raise CnfontError("font exceeds size limit")
        if data[:4] != b"ttcf" and font_index != 0:
            raise CnfontError("font index must be zero for a noncollection font")
        _check_font_size(data)
        font = TTFont(BytesIO(data), fontNumber=font_index)
        try:
            if font.sfntVersion not in {"\x00\x01\x00\x00", "OTTO", "true"} or not any(
                tag in font for tag in ("glyf", "CFF ", "CFF2")
            ):
                raise CnfontError(f"unsupported font flavour: {source}; use an outline TrueType/OpenType font")
            # TTFont's constructor reads the directory, leaving table decoding
            # until first access. Validate the tables used for coverage, names
            # and outlines inside this error boundary, including post/loca
            # dependencies, so a returned font supports these basic queries.
            font.getGlyphOrder()
            font.getBestCmap()
            for tag in ("name", "glyf", "CFF ", "CFF2"):
                if tag in font:
                    font[tag]
        except BaseException:
            font.close()
            raise
    except FONT_ERRORS as exc:
        raise CnfontError(f"cannot load font '{source}': {exc}") from exc
    return font


def font_family(font: TTFont, fallback: str) -> str:
    """Prefer the typographic family name, then the legacy family name."""
    if "name" in font:
        names = font["name"]
        return names.getDebugName(16) or names.getDebugName(1) or fallback
    return fallback


def _css_string(value: str) -> str:
    """Escape a CSS double-quoted string, including control characters."""
    return "".join(
        "\\" + char if char in {'"', "\\"} else f"\\{ord(char):x} " if ord(char) < 32 or ord(char) == 127 or char in "<>" else char
        for char in value
    )


def make_css(family: str, filename: str, output_format: str, is_cff: bool = False) -> str:
    """Create a relative, ready-to-paste @font-face rule."""
    css_format = "opentype" if output_format == "ttf" and is_cff else FORMATS[output_format]
    return (
        "@font-face {\n"
        f'  font-family: "{_css_string(family)}";\n'
        f'  src: url("{quote(filename)}") format("{css_format}");\n'
        "  font-display: swap;\n"
        "}\n"
    )


def _output_stem(value: str) -> str:
    """Validate an output basename, preventing directory traversal."""
    if not value or value in {".", ".."} or any(char in value for char in '/\\\x00<>:"|?*') or any(category(char) in {"Cc", "Cs"} for char in value):
        raise CnfontError("output name must be a nonempty filename stem without directory separators")
    if value.endswith((" ", ".")):
        raise CnfontError("output name must not end with a space or period")
    reserved = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    reserved |= {f"{prefix}{index}" for prefix in ("COM", "LPT") for index in range(1, 10)}
    reserved |= {f"{prefix}{digit}" for prefix in ("COM", "LPT") for digit in "¹²³"}
    if value.split(".", 1)[0].rstrip(" .").upper() in reserved:
        raise CnfontError("output name must not use a reserved Windows device name")
    return value


def _publish_staged(outputs) -> None:
    """Replace generated files while retaining existing ordinary rwx modes."""
    backups = {}
    for staged, output in outputs:
        try:
            existing = output.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(existing.st_mode):
            raise CnfontError(f"output must be a regular file, not a symlink: {output}")
        os.chmod(staged, stat.S_IMODE(existing.st_mode) & 0o777)
        backup = staged.parent / (output.name + ".backup")
        os.link(output, backup, follow_symlinks=False)
        backups[output] = backup

    committed = []
    try:
        for staged, output in outputs:
            os.replace(staged, output)
            committed.append(output)
    except OSError:
        for output in reversed(committed):
            if output in backups:
                os.replace(backups[output], output)
            else:
                output.unlink()
        raise


def subset_font(
    font_path: PathLike,
    characters: Iterable[str],
    output_dir: PathLike,
    *,
    output_format: str = "woff2",
    font_index: int = 0,
    css_name: Optional[str] = None,
    output_name: Optional[str] = None,
    fail_on_missing: bool = False,
) -> SubsetReport:
    """Write a subset and font.css, returning character and glyph accounting."""
    requested = unique_characters(characters)
    if not requested:
        raise CnfontError("empty charset: provide --text, --from, or --preset with characters")
    if output_format not in FORMATS:
        raise CnfontError(f"unsupported output format: {output_format}")
    source, destination = Path(font_path), Path(output_dir)
    stem = _output_stem(output_name if output_name is not None else source.stem + "-subset")
    target = destination / f"{stem}.{output_format}"
    css_path = destination / "font.css"
    try:
        if source.resolve() in {target.resolve(), css_path.resolve()}:
            raise CnfontError("output would overwrite the input font; choose a different output name or directory")
        for output in (target, css_path):
            if output.is_symlink() or (output.exists() and not output.is_file()):
                raise CnfontError(f"output must be a regular file, not a symlink: {output}")
    except (OSError, ValueError, RuntimeError) as exc:
        raise CnfontError(f"invalid input or output path: {exc}") from exc
    font = load_font(source, font_index)
    try:
        original_size = font.reader.file.getbuffer().nbytes
        total_glyphs = len(font.getGlyphOrder())
        cmap = font.getBestCmap() or {}
        present = "".join(char for char in requested if ord(char) in cmap)
        missing = "".join(char for char in requested if ord(char) not in cmap)
        if missing and fail_on_missing:
            raise CnfontError(f"missing {len(missing)} requested characters: {describe_missing(missing)}")
        family = css_name if css_name is not None else font_family(font, source.stem)
        if not isinstance(family, str):
            raise CnfontError("CSS family name must be a string")
        try:
            family.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise CnfontError("CSS family name must contain valid UTF-8 text") from exc
        if not family.strip():
            raise CnfontError("CSS family name cannot be empty")
        is_cff = font.sfntVersion == "OTTO"
        options = subset.Options()
        options.layout_features = list(LAYOUT_FEATURES)
        worker = subset.Subsetter(options=options)
        worker.populate(unicodes=[ord(char) for char in present])
        worker.subset(font)
        kept_glyphs = len(font.getGlyphOrder())
        font.flavor = None if output_format == "ttf" else output_format
        font.flavorData = None
        destination.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".cnfont-", dir=destination) as staging:
            staged_font = Path(staging) / target.name
            staged_css = Path(staging) / "font.css"
            font.save(staged_font)
            staged_css.write_text(make_css(family, target.name, output_format, is_cff), encoding="utf-8")
            subset_size = staged_font.stat().st_size
            # Preserve existing rwx modes and retain rollback copies in staging.
            _publish_staged(((staged_font, target), (staged_css, css_path)))
        return SubsetReport(original_size, subset_size, total_glyphs, kept_glyphs, requested, present, missing, family, target, css_path)
    except CnfontError:
        raise
    except FONT_ERRORS as exc:
        raise CnfontError(f"cannot subset font '{source}': {exc}") from exc
    finally:
        font.close()
