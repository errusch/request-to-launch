"""SVG drawing helpers for lines, arrows, dots, boxes and measured text."""

from __future__ import annotations

import base64
from collections.abc import Iterable
from functools import cache
from html import escape
from pathlib import Path

from PIL import ImageFont

FONTS = Path(__file__).parents[1] / "web" / "fonts"
WEIGHTS = {False: 500, True: 600}  # normal and bold
MEASURED_AT = 100  # a size at which the widths of letters are close to exact

GROUND, SHEET = "#e4eff2", "#fcfdfe"
INK, INK_2, RULE, RULE_STRONG = "#162232", "#485462", "#cdd6db", "#a0adb5"
WORK, LATE, DONE = "#334f6d", "#bc191d", "#006d41"
RISK_FILL, PLAN_FILL = "#f2a641", "#9ed3b4"  # behind words, never alone


def _font_file(bold: bool) -> Path:
    return FONTS / f"barlow-latin-{WEIGHTS[bold]}-normal.woff2"


@cache
def _font(bold: bool) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_font_file(bold), MEASURED_AT)


def width(said: str, size: float, bold: bool = False) -> float:
    """How wide a text is when it is drawn."""
    return _font(bold).getlength(said) * size / MEASURED_AT


def wrapped(said: str, room: float, size: float, bold: bool = False) -> list[str]:
    """The text in lines that fit. A word never breaks, and neither does a date, which has a firm space in it."""
    lines: list[str] = []
    for word in said.split(" "):
        longer = f"{lines[-1]} {word}" if lines else word
        lines = [*lines[:-1], longer] if lines and width(longer, size, bold) <= room else [*lines, word]
    return lines


def balanced(said: str, room: float, size: float, bold: bool = False) -> list[str]:
    """The text in as few lines as fit, with the lines about equally long, so that no word is left alone."""
    lines = wrapped(said, room, size, bold)
    while len(narrower := wrapped(said, room := room - size, size, bold)) == len(lines) > 1:
        lines = narrower
    return lines


def text(x: float, y: float, said: str, size: float = 14, *, bold: bool = False, color: str = INK, anchor: str = "start",
         halo: str = "", lead: str = "") -> str:
    """One line of text. ``halo`` is a color behind it for where it crosses a line, ``lead`` is a bold start."""
    weight = f' font-weight="{WEIGHTS[True]}"' if bold else ""
    placed = f' text-anchor="{anchor}"' if anchor != "start" else ""
    behind = f' stroke="{halo}" stroke-width="5" stroke-linejoin="round" paint-order="stroke"' if halo else ""
    start = f'<tspan font-weight="{WEIGHTS[True]}">{escape(lead)}</tspan>' if lead else ""
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{color}"{weight}{placed}{behind}>'
            f"{start}{escape(said.removeprefix(lead))}</text>")


def paragraph(x: float, y: float, lines: Iterable[str], size: float = 14, *, lead: str = "", **how: object) -> str:
    """Several lines of text, one under the other."""
    return "".join(text(x, y + place * leading(size), line, size, lead="" if place else lead, **how)
                   for place, line in enumerate(lines))


def leading(size: float) -> float:
    return round(size * 1.3, 1)


def line(x1: float, y1: float, x2: float, y2: float, color: str, thick: float = 1, *, dashed: bool = False) -> str:
    dash = ' stroke-dasharray="3 4"' if dashed else ""
    return f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{color}" stroke-width="{thick:g}"{dash}/>'


def arrow(points: Iterable[tuple[float, float]], color: str, thick: float = 1.5) -> str:
    """A line through all points. It ends in a small head that points to the right."""
    placed = list(points)
    x, y = placed[-1]
    path = " ".join(f"{one:g},{two:g}" for one, two in (*placed[:-1], (x - 4, y)))
    return (f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="{thick:g}"/>'
            f'<path d="M{x:g} {y:g}l-7 -4v8z" fill="{color}"/>')


def dot(x: float, y: float, radius: float, fill: str, edge: str = "", thick: float = 1.5) -> str:
    rim = f' stroke="{edge}" stroke-width="{thick:g}"' if edge else ""
    return f'<circle cx="{x:g}" cy="{y:g}" r="{radius:g}" fill="{fill}"{rim}/>'


def box(x: float, y: float, wide: float, high: float, fill: str, radius: float = 0) -> str:
    corner = f' rx="{radius:g}"' if radius else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{wide:g}" height="{high:g}" fill="{fill}"{corner}/>'


def framed(x: float, y: float, wide: float, high: float, radius: float = 4) -> str:
    """A light sheet with a thin edge."""
    return box(x, y, wide, high, RULE_STRONG, radius) + box(x + 1, y + 1, wide - 2, high - 2, SHEET, radius - 1)


def group(title: str, *parts: str) -> str:
    """Parts that belong together. The title shows when somebody points at them."""
    return f"<g><title>{escape(title)}</title>{''.join(parts)}</g>"


@cache
def _faces() -> str:
    """The two fonts, inside the picture. A picture in a README cannot load a file."""
    def face(bold: bool) -> str:
        data = base64.b64encode(_font_file(bold).read_bytes()).decode()
        return (f'@font-face{{font-family:Barlow;font-weight:{WEIGHTS[bold]};'
                f'src:url(data:font/woff2;base64,{data}) format("woff2")}}')

    return "".join(map(face, WEIGHTS))


def picture(wide: float, high: float, title: str, parts: Iterable[str], *, alone: bool = True) -> str:
    """The whole drawing. ``alone`` means it is a file of its own and has to bring its fonts and its background."""
    style = f"<style>{_faces()}</style>{box(0, 0, wide, high, GROUND)}" if alone else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:g} {high:g}" width="{wide:g}" height="{high:g}" '
            f'role="img" font-family="Barlow, Avenir Next, system-ui, sans-serif" font-weight="{WEIGHTS[False]}">'
            f"<title>{escape(title)}</title>{style}\n" + "\n".join(part for part in parts if part) + "\n</svg>\n")
