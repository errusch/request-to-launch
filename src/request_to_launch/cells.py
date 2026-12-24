"""Takes a quoted table row apart into its cells, by where its letters stand on the page."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from itertools import pairwise

from .documents import Box, same_line, squash

Rows = tuple[tuple[str, ...], ...]

CELL_GAP = 0.03  # of the page's width. Words further apart than this stand in two cells
CLAUSE_NUMBER = re.compile(r"[^\w$]*(?:\d+(?:\.\d+)*|\w)[.):]*")  # "1.2", "a)" or "3." in front of the words
AMOUNT = re.compile(r"\s+(?=\$)")  # an amount is a cell of its own, however close it stands to the words before it
ROW, CELL = "row", "cell"


def _line_end(spots: Sequence[Box], start: int) -> float:
    """Where the words that begin at a letter end on their line."""
    end = start
    for last, spot in pairwise(spots[start:]):
        if not same_line(last, spot) or spot[0] - last[2] > CELL_GAP:
            break
        end += 1
    return spots[end][2]


def _starts(spots: Sequence[Box]) -> dict[int, str]:
    """The letters that begin a new cell or a new row. Words that go on below in the same column begin neither."""
    starts: dict[int, str] = {}
    left, right = spots[0][0], spots[0][2]
    for number, (last, spot) in enumerate(pairwise(spots), 1):
        if same_line(last, spot):
            kind = CELL if spot[0] - last[2] > CELL_GAP else None
        elif spot[1] < last[1]:  # up again, so the cell before had several lines
            kind = CELL
        else:
            kind = ROW if _line_end(spots, number) < left or spot[0] > right else None
        starts = {**starts, number: kind} if kind else starts
        left, right = (spot[0], spot[2]) if kind else (min(left, spot[0]), max(right, spot[2]))
    return starts


def _split(quote: str, starts: Mapping[int, str]) -> Rows:
    rows: list[list[str]] = [[""]]
    count = 0  # letters so far, without spaces
    for sign in quote:
        size = len(squash(sign))
        kind = starts.get(count) if size else None
        if kind == ROW:
            rows = [*rows, [""]]
        elif kind == CELL:
            rows = [*rows[:-1], [*rows[-1], ""]]
        rows[-1][-1] += sign
        count += size
    return tuple(tuple(part for cell in row for part in AMOUNT.split(" ".join(cell.split()))) for row in rows)


def rows(quote: str, spots: Sequence[Box]) -> Rows:
    """The cells of a quote from a table, row by row. Empty for running words, which stay as they are.

    ``spots`` holds the place of every letter, in the order of the quote.
    """
    if not spots or len(spots) != len(squash(quote)):
        return ()
    starts = _starts(spots)
    if CELL not in starts.values():
        return ()
    found = _split(quote, starts)
    (first, *others), *below = found
    if others and CLAUSE_NUMBER.fullmatch(first):
        found = ((f"{first} {others[0]}", *others[1:]), *below)
    return found if any(len(row) > 1 for row in found) else ()
