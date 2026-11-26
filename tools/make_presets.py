"""Regenerate bundled UTF-8 presets deterministically, without network access.

Provenance: Python's standard-library GB2312 codec maps the GB 2312-1980
hanzi rows. Level 1 uses lead bytes B0-D7, level 2 uses D8-F7, and trail
bytes A1-FE. Invalid/unassigned pairs are skipped; no third-party list is used.
"""

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "src" / "cnfont" / "data"
COMMON_PUNCTUATION = "，。！？、；：“”‘’（）《》〈〉【】〔〕「」『』［］｛｝—–…·﹏￥"


def decode_rows(first: int, last: int) -> str:
    """Decode assigned GB2312 byte pairs in row/cell order."""
    characters: list[str] = []
    for lead in range(first, last + 1):
        for trail in range(0xA1, 0xFF):
            try:
                characters.append(bytes((lead, trail)).decode("gb2312"))
            except UnicodeDecodeError:
                continue
    return "".join(characters)


def generate_presets() -> dict[str, str]:
    """Build the three public presets with stable ordering and no duplicates."""
    level_one = decode_rows(0xB0, 0xD7)
    symbols = "".join(chr(cp) for cp in range(0x3000, 0x3040))
    symbols += "".join(chr(cp) for cp in range(0xFF00, 0xFF66))
    symbols += COMMON_PUNCTUATION
    return {
        "gb2312-1": level_one,
        "gb2312-2": level_one + decode_rows(0xD8, 0xF7),
        "symbols": "".join(dict.fromkeys(symbols)),
    }


def main() -> None:
    """Write newline-terminated, UTF-8 data files."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for name, characters in generate_presets().items():
        (DATA_DIR / f"{name}.txt").write_bytes((characters + "\n").encode("utf-8"))
        print(f"{name}: {len(characters)} characters")


if __name__ == "__main__":
    main()
