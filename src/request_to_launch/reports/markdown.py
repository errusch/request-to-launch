"""Helpers that write GitHub Markdown."""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Sequence
from datetime import date
from html import escape

from ..dates import parse
from ..wording import short

NOT_IN_A_LINK = re.compile(r"[^\w\- ]")
FIRM = "\u00a0"  # a space that never ends a line, so a date stays in one piece
CLOCK = re.compile(r"(\d) ([AP]M)\b")


def cell(value: object) -> str:
    """One field of a table. A line break or an upright bar would break the row, and a time stays in one piece."""
    return CLOCK.sub(rf"\1{FIRM}\2", str(value).replace("\n", " ").replace("|", "\\|"))


def table(head: Sequence[str], rows: Iterable[Sequence[object]], right: Collection[int] = ()) -> str:
    """A table. ``right`` names the columns that hold numbers."""
    rule = ["---:" if place in right else "---" for place in range(len(head))]
    return "\n".join(f"| {' | '.join(map(cell, row))} |" for row in (head, rule, *rows))


def anchor(heading: str) -> str:
    """The address of a heading inside a page, the way GitHub makes it."""
    return "#" + NOT_IN_A_LINK.sub("", heading.lower()).replace(" ", "-")


def _date(value: str | date) -> date:
    return value if isinstance(value, date) else parse(value)


def day(value: str | date) -> str:
    """A date in a table, like Jan 20. The page says once which years its dates are in."""
    return f"{_date(value):%b}{FIRM}{_date(value).day}"


def full_day(value: str | date) -> str:
    """A date with its year, for anything after the launch."""
    return short(_date(value)).replace(" ", FIRM)


def paper(title: str, *parts: str) -> str:
    """A whole page. Parts without words are left out."""
    return "\n\n".join((f"# {title}", *(part for part in parts if part))) + "\n"


def folded(title: str, body: str) -> str:
    """A collapsed section that opens with a click."""
    return f"<details>\n<summary>{title}</summary>\n\n{body}\n\n</details>"


def pictured(wide_file: str, phone_file: str, alt: str, wide: int) -> str:
    """What puts a picture on a page. Phones get a drawing of their own."""
    return (f'<picture>\n  <source media="(max-width: 600px)" srcset="{phone_file}">\n'
            f'  <img src="{wide_file}" alt="{escape(alt)}" width="{wide}">\n</picture>')
