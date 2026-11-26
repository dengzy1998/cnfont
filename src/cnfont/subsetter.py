"""Subset TrueType/OpenType fonts and emit a companion stylesheet."""

import os
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterable, Optional
from urllib.parse import quote

from fontTools import subset
from fontTools.ttLib import TTFont, TTLibError

from .charset import PathLike, unique_characters
from .errors import CnfontError
from .report import SubsetReport, describe_missing

FORMATS = {"woff2": "woff2", "woff": "woff", "ttf": "truetype"}
# Keep common shaping, kerning, CJK vertical alternates and required variations.
LAYOUT_FEATURES = ["kern", "liga", "clig", "ccmp", "locl", "mark", "mkmk", "rlig", "rvrn", "vert", "vrt2"]


def load_font(path: PathLike, font_index: int = 0) -> TTFont:
    """Load a font or TTC face with a nonnegative fontTools fontNumber."""
    if font_index < 0:
        raise CnfontError("font index must be nonnegative")
    source = Path(path)
    if not source.is_file():
        raise CnfontError(f"font file does not exist or is not a file: {source}")
    try:
        font = TTFont(str(source), fontNumber=font_index)
    except (OSError, TTLibError, ValueError, IndexError, ImportError, struct.error, KeyError) as exc:
        raise CnfontError(f"cannot load font '{source}': {exc}") from exc
    if font.sfntVersion not in {"\x00\x01\x00\x00", "OTTO", "true"} or not any(
        tag in font for tag in ("glyf", "CFF ", "CFF2")
    ):
        font.close()
        raise CnfontError(f"unsupported font flavour: {source}; use an outline TrueType/OpenType font")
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
        "\\" + char if char in {'"', "\\"} else f"\\{ord(char):x} " if ord(char) < 32 or ord(char) == 127 else char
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
    if not value or value in {".", ".."} or any(char in value for char in '/\\\x00') or any(ord(char) < 32 for char in value):
        raise CnfontError("output name must be a nonempty filename stem without directory separators")
    return value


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
    if source.resolve() in {target.resolve(), css_path.resolve()}:
        raise CnfontError("output would overwrite the input font; choose a different output name or directory")
    font = load_font(source, font_index)
    try:
        original_size = source.stat().st_size
        total_glyphs = len(font.getGlyphOrder())
        cmap = font.getBestCmap() or {}
        present = "".join(char for char in requested if ord(char) in cmap)
        missing = "".join(char for char in requested if ord(char) not in cmap)
        if missing and fail_on_missing:
            raise CnfontError(f"missing {len(missing)} requested characters: {describe_missing(missing)}")
        family = css_name if css_name is not None else font_family(font, source.stem)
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
            os.replace(staged_font, target)
            os.replace(staged_css, css_path)
        return SubsetReport(original_size, subset_size, total_glyphs, kept_glyphs, requested, present, missing, family, target, css_path)
    except CnfontError:
        raise
    except (OSError, TTLibError, ValueError, ImportError, struct.error, KeyError) as exc:
        raise CnfontError(f"cannot subset font '{source}': {exc}") from exc
    finally:
        font.close()
