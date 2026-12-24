"""Bands cut from the pages of a deal, with the quoted words marked."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .models import Source
from .scans import Line, is_copied
from .seams import ABOVE, BELOW, TALLEST, Box, Seams, crop

Record = dict[str, Any]

SAME_STRIP = 0.16  # quotes closer than this on one page share a strip
NEXT_ROW = 0.12  # an amount this close to the marked words is brought into the picture


def _reach(boxes: Sequence[Box]) -> tuple[float, float]:
    return min(box[1] for box in boxes), max(box[3] for box in boxes)


def _together(first: Sequence[Box], second: Sequence[Box], gap: float) -> bool:
    """Whether two sets of marks sit close enough, and are short enough together, to be read in one strip."""
    if not first or not second:
        return not first and not second
    (top, bottom), (other_top, other_bottom) = _reach(first), _reach(second)
    apart = max(top, other_top) - min(bottom, other_bottom)
    return apart < gap and max(bottom, other_bottom) - min(top, other_top) <= TALLEST - ABOVE - BELOW


def _marks(sources: Iterable[Source]) -> list[Box]:
    return [box for source in sources for box in source.boxes]


def _group(sources: Iterable[Source]) -> list[tuple[Source, ...]]:
    """Quotes that share a strip, in the order they were named."""
    groups: list[tuple[Source, ...]] = []
    for source in dict.fromkeys(sources):
        at = next((n for n, group in enumerate(groups) if (group[0].doc, group[0].page) == (source.doc, source.page)
                   and _together(_marks(group), source.boxes, SAME_STRIP)), None)
        groups = [*groups, (source,)] if at is None else [*groups[:at], (*groups[at], source), *groups[at + 1:]]
    return groups


def _announces_a_list(group: Sequence[Source]) -> bool:
    """Whether the lowest of these quotes ends with a colon."""
    placed = [source for source in group if source.boxes]
    return bool(placed) and max(placed, key=lambda source: _reach(source.boxes)[1]).quote.rstrip().endswith(":")


def _money(marks: Sequence[Box], amounts: Iterable[Source]) -> list[Box]:
    """The places of a sum's amounts that can be seen beside these marks."""
    seen: list[Box] = []
    for box in sorted((box for amount in amounts for box in amount.boxes), key=lambda box: box[1]):
        if marks and _together([*marks, *seen], [box], NEXT_ROW):
            seen = [*seen, box]
    return seen


def cut(sources: Iterable[Source], seams: Mapping[str, Seams] | None = None,
        amounts: Sequence[Source] = (), copied: Mapping[str, tuple[Line, ...]] | None = None) -> list[Record]:
    """One band per part of a page. ``near`` is the closest cut, for a small screen.

    ``copied`` holds the lines that were copied from pictures, by page. A band says whether its words are among them.
    """
    bands = []
    for group in _group(sources):
        doc, page, marks = group[0].doc, group[0].page, _marks(group)
        money = _money(marks, [amount for amount in amounts if (amount.doc, amount.page) == (doc, page)])
        shape = (seams or {}).get(f"{doc}-{page}", Seams())
        lines = (copied or {}).get(f"{doc}-{page}", ())
        part = crop([*marks, *money], shape, has_list=_announces_a_list(group))
        bands = [*bands, {
            "doc": doc, "page": page, "quote": " / ".join(source.quote for source in group),
            "quotes": [source.quote for source in group], "rows": [source.rows for source in group], "found": bool(marks),
            "top": round(part.top, 4), "bottom": round(part.bottom, 4),
            "near": [round(part.near_top, 4), round(part.near_bottom, 4)],
            "marks": [list(box) for box in marks], "money": [list(box) for box in money], "tall": shape.tall,
            "sides": list(shape.sides), "head": list(part.head) if part.head else None,
            "copied": any(is_copied(lines, source.quote, source.boxes) for source in group),
        }]
    return bands
