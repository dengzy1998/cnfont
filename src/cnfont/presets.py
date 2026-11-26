"""Load bundled, deterministically generated character sets."""

from importlib.resources import files

from .errors import CnfontError

PRESET_NAMES = ("gb2312-1", "gb2312-2", "symbols")


def load_preset(name: str) -> str:
    """Return a preset; gb2312-2 includes both GB2312 hanzi levels."""
    if name not in PRESET_NAMES:
        raise CnfontError(f"unknown preset '{name}'; choose from {', '.join(PRESET_NAMES)}")
    return files("cnfont").joinpath("data").joinpath(f"{name}.txt").read_text(encoding="utf-8").rstrip("\n")
