"""Self-contained font fixtures; tests run directly from the source checkout."""

import sys
from importlib.util import find_spec
from pathlib import Path

import pytest
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTCollection, TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# Some distro-provided test venvs isolate a preinstalled Brotli extension.
# Reuse the genuine system dependency when available; never mock or skip WOFF2.
if find_spec("brotli") is None and find_spec("brotlicffi") is None:
    system_packages = Path(sys.base_prefix) / "lib" / "python3" / "dist-packages"
    if (system_packages / "brotli.py").is_file():
        sys.path.append(str(system_packages))


def build_font(path: Path, family: str = "Tiny Chinese Test") -> Path:
    """Build a small but nontrivial TrueType font with no external assets."""
    characters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ中国文字网站，。！？、 "
    cmap = {ord(char): f"uni{ord(char):04X}" for char in characters}
    order = [".notdef"] + list(cmap.values())
    # Unmapped glyphs make the size comparison meaningful for uncompressed TTF.
    order.extend(f"unused{index}" for index in range(120))
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(cmap)
    glyphs = {}
    for index, name in enumerate(order):
        pen = TTGlyphPen(None)
        pen.moveTo((50, 0))
        pen.lineTo((450 + index, 0))
        pen.lineTo((450 + index, 700))
        pen.lineTo((50, 700))
        pen.closePath()
        glyphs[name] = pen.glyph()
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics({name: (700, 50) for name in order})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": family, "styleName": "Regular", "uniqueFontIdentifier": family + " Regular", "fullName": family + " Regular", "psName": family.replace(" ", "") + "-Regular", "version": "Version 1.0"})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    builder.setupPost()
    builder.setupMaxp()
    builder.save(path)
    return path


@pytest.fixture
def font_path(tmp_path: Path) -> Path:
    """A TrueType font containing CJK, Latin, punctuation and unmapped glyphs."""
    return build_font(tmp_path / "fixture.ttf")


@pytest.fixture
def ttc_path(tmp_path: Path, font_path: Path) -> Path:
    """A real two-face TTC collection built entirely from synthetic fonts."""
    other = build_font(tmp_path / "second.ttf", "Second Test Family")
    collection = TTCollection()
    collection.fonts = [TTFont(font_path), TTFont(other)]
    target = tmp_path / "fixture.ttc"
    try:
        collection.save(target)
    finally:
        collection.close()
    return target


@pytest.fixture
def otf_path(tmp_path: Path) -> Path:
    """A self-contained CFF/OpenType font for sfnt and WOFF round trips."""
    from fontTools.pens.t2CharStringPen import T2CharStringPen

    builder = FontBuilder(1000, isTTF=False)
    order = [".notdef", "uni4E2D", "A"]
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap({ord("中"): "uni4E2D", ord("A"): "A"})
    charstrings = {}
    for name in order:
        pen = T2CharStringPen(600, None)
        pen.moveTo((50, 0))
        pen.lineTo((450, 0))
        pen.lineTo((450, 700))
        pen.closePath()
        charstrings[name] = pen.getCharString()
    builder.setupCFF("TinyCFF-Regular", {"FullName": "Tiny CFF Regular", "FamilyName": "Tiny CFF", "Weight": "Regular"}, charstrings, {})
    builder.setupHorizontalMetrics({name: (600, 50) for name in order})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Tiny CFF", "styleName": "Regular", "psName": "TinyCFF-Regular", "fullName": "Tiny CFF Regular", "uniqueFontIdentifier": "Tiny CFF Regular"})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    builder.setupPost()
    target = tmp_path / "fixture.otf"
    builder.save(target)
    return target
