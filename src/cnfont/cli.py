"""Command-line argument parsing and friendly error handling."""

import argparse
import sys
from typing import Optional, Sequence

from . import __version__
from .charset import collect_files, unique_characters
from .errors import CnfontError
from .presets import PRESET_NAMES, load_preset
from .subsetter import FORMATS, subset_font


def _nonnegative(value: str) -> int:
    """Parse a nonnegative font collection index as an argparse value."""
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("font index must be an integer") from exc
    if number < 0:
        raise argparse.ArgumentTypeError("font index must be nonnegative")
    return number


def build_parser() -> argparse.ArgumentParser:
    """Build the public CLI parser."""
    parser = argparse.ArgumentParser(prog="cnfont", description="Your Chinese webfont is 10 MB. Ship 30 KB instead. 中文字体子集化，一条命令。")
    parser.add_argument("--version", action="version", version=f"cnfont {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("subset", help="subset a Chinese font and generate font.css")
    command.add_argument("font", help="input TTF, OTF, TTC, WOFF or WOFF2 font")
    command.add_argument("--text", action="append", default=[], help="literal characters; may be repeated")
    command.add_argument("--from", dest="sources", nargs="+", action="append", default=[], metavar="PATH", help="source files or recursive directories; may be repeated")
    command.add_argument("--preset", choices=PRESET_NAMES, action="append", default=[], help="built-in charset; may be repeated")
    command.add_argument("-o", "--output", required=True, help="output directory")
    command.add_argument("--format", choices=tuple(FORMATS), default="woff2", help="output format (default: woff2)")
    command.add_argument("--font-index", type=_nonnegative, default=0, metavar="N", help="zero-based TTC face index (default: 0)")
    command.add_argument("--css-name", metavar="FAMILY", help="override the CSS font-family name")
    command.add_argument("--output-name", metavar="STEM", help="output filename stem (default: INPUT-subset)")
    command.add_argument("--fail-on-missing", action="store_true", help="exit 1 without writing output if a requested character is absent")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run cnfont; return 0 on success or 1 for expected errors."""
    args = build_parser().parse_args(argv)
    try:
        sources = [path for group in args.sources for path in group]
        characters = unique_characters(
            "".join(args.text) + collect_files(sources) + "".join(load_preset(name) for name in args.preset)
        )
        report = subset_font(args.font, characters, args.output, output_format=args.format,
                             font_index=args.font_index, css_name=args.css_name,
                             output_name=args.output_name, fail_on_missing=args.fail_on_missing)
    except CnfontError as exc:
        print(f"cnfont: {exc}", file=sys.stderr)
        return 1
    print(report.render())
    return 0
