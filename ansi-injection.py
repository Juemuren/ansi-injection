#!/usr/bin/env python3
"""Hide source code behind ANSI art: cat shows the art, the code still runs."""

import argparse
import codecs
import re
import sys
from pathlib import Path

ESC = "\x1b"
RESET = f"{ESC}[0m"  # default colours and attributes
CONCEAL = f"{ESC}[8m"  # hide every character printed from now on
HIDE_CURSOR = f"{ESC}[?25l"  # don't let the cursor follow the scrolling source
SHOW_CURSOR = f"{ESC}[?25h"  # bring it back when the art is painted
ALT_ON = f"{ESC}[?1049h"  # switch to the alternate screen, saving the cursor
ALT_OFF = f"{ESC}[?1049l"  # switch back, restoring the screen and the cursor
CLEAR_LINE = f"{ESC}[1G{ESC}[K"  # move to the first column, then erase to the end of line

# 30-37: ANSI foreground colours
COLOR_NAMES = ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")
COLOR_MAPS = dict(zip(COLOR_NAMES, range(30, 38)))


class Arguments(argparse.Namespace):
    art: Path
    source: Path
    output: Path
    color: str | None
    comment: str
    force: bool


def parse_args(argv: list[str] | None = None) -> Arguments:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "art",
        type=Path,
        help="art file to show instead of the source",
    )
    parser.add_argument(
        "source",
        type=Path,
        help="source file to hide behind the art",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("output"),
        help="file to write",
    )
    parser.add_argument(
        "-c",
        "--color",
        type=color_sequence,
        help=f"name ({', '.join(COLOR_NAMES)}), #RRGGBB, or 0-255",
    )
    parser.add_argument(
        "--comment",
        type=comment_marker,
        default="#",
        help="line comment marker of the target language",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing output file",
    )

    args = parser.parse_args(argv, namespace=Arguments())
    if args.output.resolve() in (args.art.resolve(), args.source.resolve()):
        parser.error("output must differ from both input files")
    return args


def color_sequence(value: str) -> str:
    if value.lower() in COLOR_NAMES:
        return f"{ESC}[{COLOR_MAPS[value.lower()]}m"

    if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        red, green, blue = (int(value[i : i + 2], 16) for i in (1, 3, 5))
        return f"{ESC}[38;2;{red};{green};{blue}m"

    if value.isdecimal() and 0 <= int(value) <= 255:
        return f"{ESC}[38;5;{int(value)}m"

    raise argparse.ArgumentTypeError(
        f"use a color name ({', '.join(COLOR_NAMES)}), #RRGGBB, or 0-255"
    )


def comment_marker(value: str) -> str:
    if not value or not value.isprintable() or any(c.isspace() for c in value):
        raise argparse.ArgumentTypeError(
            "use a non-empty marker with printable, non-space characters"
        )
    return value


def art_rows(art: str, color: str) -> list[str]:
    """Validate the art and colour every row, resetting the attributes after."""
    if any(not (char.isprintable() or char in "\n\r\t") for char in art):
        raise ValueError(
            "art must contain printable characters, tabs and newlines only"
        )

    return [
        f"{color}{row.expandtabs(8)}{RESET if color else ''}"
        for row in art.splitlines()
    ]


def enter_line(comment: str) -> str:
    """Comment line that switches to the alternate screen, hiding the source."""
    return f"{comment}{RESET}{CLEAR_LINE}{CONCEAL}{HIDE_CURSOR}{ALT_ON}"


def exit_lines(comment: str, rows: list[str]) -> list[str]:
    """Comment lines that switch back and paint the art over the source."""
    return [
        f"{comment}{ALT_OFF}{RESET}{SHOW_CURSOR}{CLEAR_LINE}{rows[0]}",
        *(f"{comment}{CLEAR_LINE}{row}" for row in rows[1:]),
    ]


def forge(art: str, source: bytes, color: str, comment: str) -> bytes:
    rows = art_rows(art, color)
    if not rows:
        return source

    bom = codecs.BOM_UTF8 if source.startswith(codecs.BOM_UTF8) else b""
    body = source[len(bom) :]
    newline = b"\r\n" if b"\r\n" in body else b"\n"
    if body and not body.endswith((b"\n", b"\r")):
        body += newline

    # Anything printed before the escape stays on screen, so it comes first.
    return (
        bom
        + enter_line(comment).encode()
        + newline
        + body
        + newline.join(line.encode() for line in exit_lines(comment, rows))
        + newline
    )


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        result = forge(
            args.art.read_text(encoding="utf-8-sig"),
            args.source.read_bytes(),
            args.color or "",
            args.comment,
        )
        with args.output.open("wb" if args.force else "xb") as output:
            output.write(result)
    except (OSError, ValueError) as error:
        sys.exit(f"error: {error}")
    print(f"Created {args.output}")


if __name__ == "__main__":
    main()
