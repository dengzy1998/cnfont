"""Pure report calculations and human-readable formatting."""

from dataclasses import dataclass
from pathlib import Path


def reduction_percent(original_size: int, subset_size: int) -> float:
    """Return percentage saved, including negative savings for larger subsets."""
    if original_size < 0 or subset_size < 0:
        raise ValueError("file sizes cannot be negative")
    return 100.0 * (original_size - subset_size) / original_size if original_size else 0.0


def describe_missing(characters: str, limit: int = 20) -> str:
    """Describe missing characters with codepoints, truncating long lists."""
    shown = ", ".join(f"{char!r} (U+{ord(char):04X})" for char in characters[:limit])
    if len(characters) > limit:
        shown += f", … ({len(characters)} total; first {limit} shown)"
    return shown or "none"


@dataclass(frozen=True)
class SubsetReport:
    """Measurements from one completed subset operation."""

    original_size: int
    subset_size: int
    total_glyphs: int
    kept_glyphs: int
    requested: str
    present: str
    missing: str
    family: str
    font_path: Path
    css_path: Path

    @property
    def percent_saved(self) -> float:
        """Percentage of original file bytes saved."""
        return reduction_percent(self.original_size, self.subset_size)

    def render(self) -> str:
        """Render the report printed by the CLI."""
        return "\n".join([
            f"Size: {self.original_size:,} bytes → {self.subset_size:,} bytes ({self.percent_saved:.2f}% smaller)",
            f"Glyphs kept: {self.kept_glyphs} / {self.total_glyphs}",
            f"Requested chars: {len(self.requested)}; present: {len(self.present)}; missing: {len(self.missing)}",
            f"Missing chars: {describe_missing(self.missing)}",
            f"Font: {self.font_path}",
            f"CSS: {self.css_path}",
        ])
