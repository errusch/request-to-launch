"""Where a page picture can be cut without slicing through a line of words, and which part of a page to show."""

from __future__ import annotations

from array import array
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import reduce
from itertools import groupby, pairwise, takewhile
from typing import Self

from PIL import Image, ImageChops, ImageStat

from .models import Shape

Box = tuple[float, float, float, float]
Seam = tuple[float, int]  # a share of the page's height, and what is there
RULE, PLAIN, IN_ROW = 1, 0, -1  # a level rule of a table, plain paper, or between two lines of one row of a table

RULES = 2  # goes up when the way seams are found changes
WORK = 1200  # dots. How wide a page has to be drawn for the numbers below
SIDE = 0.05  # margins to leave out, where a scan can have dark edges
JUMP = 60  # a change in brightness that counts as the edge of a letter or a rule
BUSY = 12  # edges in one row of dots. A line of words has far more, the upright rules of a table fewer
SMALLEST_GAP = 3  # dots
DARK = 140  # brightness of a rule or a black bar
THIN = 6  # dots. Anything taller is a bar
AIR = 12  # dots of white to leave between the words and the edge
TAIL = 3  # dots of a letter that may touch the rule under it
PAPER = 250  # average brightness of a row of dots with next to nothing on it
SHADED = 246  # a row of a table with a darker background than this has a color of its own
SAME_COLOR = 8  # how far two backgrounds may be apart and still be one color
HEAD = 0.1  # of the page. The column names of a table never take more
NAMES = 60  # dots. Names over a single rule take two lines at most
COLUMN = 30  # dots of white that lie between two columns
ALONE = 120  # dots. With another rule closer than this it is a form, and the words over a rule name nothing
LINE = 15  # dots. A row of a table that holds words is taller than this

TALLEST = 0.42  # of the page
LIST_START = 0.055  # when the words announce a list, this much of it is shown as well
CLOSE_BY = 0.035  # column names this near to the cut-out are shown in one piece with it
ABOVE, BELOW = 0.045, 0.036  # room to show around the marked words, from the middle of the first and last line
FARTHEST = 0.095
FARTHER = {RULE: -0.012, PLAIN: 0.0, IN_ROW: 0.05}  # how much closer or farther away a cut counts than it is
PLAIN_ROOM, NEAR_ROOM = 0.045, 0.008  # when a page has no seams
LETTER = 1.2942  # height of a letter page for a width of one
SIDES = (0.1, 0.9)  # where the words of a page start and end when nothing is known about it
OUTER = 0.06  # page numbers and stamps sit this close to the top or the bottom


@dataclass(frozen=True)
class Seams(Shape):
    """A crop may start at any of the starts and end at any of the ends."""

    starts: tuple[Seam, ...] = ()
    ends: tuple[Seam, ...] = ()
    heads: tuple[tuple[float, float, float], ...] = ()  # top and bottom of the column names, and where the table ends
    tall: float = LETTER  # the height of the page for a width of one
    sides: tuple[float, float] = SIDES  # where its words start and end


@dataclass(frozen=True)
class Drawn(Shape):
    """The seams of every page picture, by name such as contract-761, and which PDF each document was drawn from."""

    files: dict[str, str] = field(default_factory=dict)
    pages: dict[str, Seams] = field(default_factory=dict)
    rules: int = RULES

    @classmethod
    def from_json(cls, data: Mapping) -> Self:
        """Seams found by older rules can still be shown. No PDF counts as drawn then, so the next reading finds new ones."""
        is_old = isinstance(data, Mapping) and data.get("rules") != RULES
        return super().from_json({**data, "files": {}, "rules": RULES} if is_old else data)


@dataclass(frozen=True)
class Crop:
    """The part of a page to show, with some lines around the words, and the closest cut that still holds them.

    ``head`` is where the column names are when the words are in a table.
    """

    top: float
    bottom: float
    near_top: float
    near_bottom: float
    head: tuple[float, float] | None = None


@dataclass(frozen=True)
class _Row:
    """One row of a ruled table, in dots."""

    top: int
    bottom: int
    columns: int
    ground: tuple[int, ...]

    @property
    def is_shaded(self) -> bool:
        return min(self.ground) < SHADED

    def is_like(self, other: _Row) -> bool:
        return all(abs(a - b) <= SAME_COLOR for a, b in zip(self.ground, other.ground, strict=True))


def _rows(page: Image.Image) -> tuple[list[float], list[float]]:
    """For every row of dots: how many edges it crosses, and how bright it is."""
    edges = ImageChops.difference(page, ImageChops.offset(page, 1, 0)).point(lambda jump: 255 if jump > JUMP else 0)

    def average(image: Image.Image) -> list[float]:
        return list(array("f", image.convert("F").resize((1, page.height), Image.Resampling.BOX).tobytes()))

    return [value / 255 * page.width for value in average(edges)], average(page)


def _runs(flags: Iterable[bool], first: int = 0) -> list[tuple[int, int]]:
    """Start and end of every stretch of rows where the flag is set."""
    stretches = groupby(enumerate(flags, first), key=lambda pair: pair[1])
    wanted = [[row for row, _ in rows] for flag, rows in stretches if flag]
    return [(rows[0], rows[-1] + 1) for rows in wanted]


def _uprights(gap: Image.Image) -> list[tuple[int, int]]:
    """Left and right edge of every upright rule that runs through the whole gap."""
    lines = (gap.crop((0, y, gap.width, y + 1)) for y in range(gap.height))
    return _runs(value < DARK for value in reduce(ImageChops.lighter, lines).tobytes())


def _kind(page: Image.Image, top: int, bottom: int) -> int:
    return IN_ROW if bottom > top and _uprights(page.crop((0, top, page.width, bottom))) else PLAIN


def _cuts(page: Image.Image, bright: Sequence[float], top: int,
          bottom: int) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """The places to start and to end a crop inside one gap. A rule stays in the picture, a black bar stays out."""
    dark = _runs((value < DARK for value in bright[top:bottom]), top)
    starts = [(first, RULE) if last - first <= THIN else (last, PLAIN) for first, last in dark]
    ends = [(last, RULE) if last - first <= THIN else (first, PLAIN) for first, last in dark]
    middle = (top + bottom) // 2  # never past it, or the tails of the line above show
    low, high = max(middle, bottom - AIR), min(middle, top + AIR)
    if not dark or dark[-1][1] <= low:
        starts = [*starts, (low, _kind(page, dark[-1][1] if dark else top, bottom))]
    if not dark or dark[0][0] >= high:
        ends = [(high, _kind(page, top, dark[0][0] if dark else bottom)), *ends]
    return starts, ends


def _above(page: Image.Image, row: _Row, sides: tuple[int, int]) -> _Row | None:
    """The colored row on top of a table that has no rule above it."""
    left, right = sides
    strip = page.crop((left, 0, right, row.top)).convert("L").resize((1, row.top), Image.Resampling.BOX).tobytes()
    top = next((y + 1 for y in range(row.top - 1, -1, -1) if strip[y] > PAPER), 0)
    if not THIN < row.top - top < HEAD * page.height:
        return None
    return _Row(top, row.top, row.columns, _ground(page.crop((left, top, right, row.top))))


def _ground(part: Image.Image) -> tuple[int, ...]:
    return tuple(round(value) for value in ImageStat.Stat(part).median)


def _tables(page: Image.Image, bright: Sequence[float]) -> list[list[_Row]]:
    """The rows of every ruled table with two columns or more."""
    gray, dark = page.convert("L"), _runs(value < DARK for value in bright)
    tables: list[list[_Row]] = []
    for (start, top), (bottom, _) in pairwise(dark):
        uprights = _uprights(gray.crop((0, top, gray.width, bottom))) if bottom - top > LINE else []
        if len(uprights) < 2:
            continue
        left, right = uprights[0][1], uprights[-1][0]
        row = _Row(top, bottom, len(uprights) - 1, _ground(page.crop((left, top, right, bottom))))
        if tables and start - tables[-1][-1].bottom <= THIN:  # some rules are double
            tables = [*tables[:-1], [*tables[-1], row]]
            continue
        first = _above(page, _Row(start, bottom, row.columns, row.ground), (left, right))
        tables = [*tables, [first, row] if first else [row]]
    return tables


def _heads(table: Sequence[_Row]) -> list[tuple[int, int, int]]:
    """Where the column names of a table are, and where the rows below them end. A table can name them more than once.

    Many tables shade every other row. A first row that looks like the third one is one of those and names nothing.
    """
    first = table[0]
    if len(table) < 2 or first.columns < 2 or not first.is_shaded or (len(table) > 2 and first.is_like(table[2])):
        return []
    named = [row for row in table if row.columns >= first.columns and row.is_like(first)]
    ends = [*(row.top for row in named[1:]), table[-1].bottom]
    return [(row.top, row.bottom, end) for row, end in zip(named, ends, strict=True)]


def _shadow(page: Image.Image, rows: tuple[int, int]) -> Image.Image:
    """One row of dots that is dark wherever these rows hold ink."""
    return reduce(ImageChops.darker, (page.crop((0, y, page.width, y + 1)) for y in range(*rows)))


def _is_white(page: Image.Image, left: int, right: int, rows: tuple[int, int]) -> bool:
    return page.crop((left, rows[0], right, rows[1])).getextrema()[0] > DARK


def _open_head(page: Image.Image, text: Sequence[tuple[int, int]], rule: tuple[int, int]) -> tuple[int, int, int] | None:
    """Column names over a single rule, in a list without boxes. The names and the first line below leave the same white."""
    above = [line for line in text if line[1] <= rule[0] + 1 and rule[0] - line[0] <= NAMES]
    below = [line for line in text if line[0] >= rule[1] - 1]
    if not above or not below or max(rule[0] - above[-1][1], below[0][0] - rule[1]) > LINE:
        return None
    top = next(line[0] for n, line in enumerate(above) if all(b[0] - a[1] <= THIN for a, b in pairwise(above[n:])))
    names = (top, rule[0])
    both = ImageChops.darker(_shadow(page, names), _shadow(page, below[0]))
    white = [run for run in _runs(value > DARK for value in both.tobytes()) if run[1] - run[0] >= COLUMN]
    inside = [(left + right) // 2 for left, right in white if left > 0 and right < page.width]
    if not inside or any(_is_white(page, *side, rows) for rows in (names, below[0])
                         for side in ((0, inside[-1]), (inside[-1], page.width))):
        return None
    rows = takewhile(lambda line: _is_white(page, inside[-1] - THIN, inside[-1] + THIN, line), below)
    return max(0, top - THIN), rule[1], max(line[1] for line in rows)


def _open_heads(page: Image.Image, edges: Sequence[float], bright: Sequence[float]) -> list[tuple[int, int, int]]:
    rules = [(top, bottom) for top, bottom in _runs(value < DARK for value in bright) if bottom - top <= THIN]
    alone = [rule for rule in rules if all(abs(rule[0] - other[0]) > ALONE for other in rules if other != rule)
             and not _uprights(page.crop((0, rule[1], page.width, rule[1] + LINE)))]
    text = [line for line in _runs(count > BUSY for count in edges) if line[1] - line[0] > THIN]
    return [head for rule in alone if (head := _open_head(page, text, rule))]


def _sides(ink: Iterable[Box]) -> tuple[float, float]:
    body = [box for box in ink if box[1] > OUTER and box[3] < 1 - OUTER]
    return (round(min(box[0] for box in body), 4), round(max(box[2] for box in body), 4)) if body else SIDES


def find(page: Image.Image, ink: Sequence[Box] = ()) -> Seams:
    """Every place where this page can be cut. ``ink`` is where the file says its letters are, if it has any."""
    color = page.convert("RGB").crop((round(page.width * SIDE), 0, round(page.width * (1 - SIDE)), page.height))
    body = color.convert("L")
    edges, bright = _rows(body)
    gaps = [(top, bottom) for top, bottom in _runs(count <= BUSY for count in edges) if bottom - top >= SMALLEST_GAP]
    cuts = [_cuts(body, bright, top, bottom) for top, bottom in gaps]

    lines = {(round(top * len(edges)) + TAIL, round(bottom * len(edges)) - TAIL) for _, top, _, bottom in ink}

    def shares(found: Iterable[tuple[int, int]]) -> tuple[Seam, ...]:
        clear = [cut for cut in found if not any(top < cut[0] < bottom for top, bottom in lines)]
        return tuple((round(row / len(edges), 4), kind) for row, kind in clear)

    starts, ends = shares(cut for starts, _ in cuts for cut in starts), shares(cut for _, ends in cuts for cut in ends)
    boxed = [head for table in _tables(color, bright) for head in _heads(table)]
    named = sorted([*boxed, *_open_heads(body, edges, bright)])
    heads = tuple(tuple(round(row / len(edges), 4) for row in head) for head in named)
    return Seams(starts, ends, heads, round(page.height / page.width, 4), _sides(ink))


def _pick(seams: Iterable[Seam], line: float, way: int, room: float) -> tuple[float, float] | None:
    """The best cut on one side of a line, and the nearest one. ``way`` is -1 to look up and 1 to look down."""
    away = [((y - line) * way, y, kind) for y, kind in seams if (y - line) * way >= 0]
    if not away:
        return None
    best = min(away, key=lambda seam: abs(seam[0] - room) + FARTHER[seam[2]])
    return best[1], min(away)[1]


def _around(first: float, last: float, starts: Sequence[Seam], ends: Sequence[Seam]) -> Crop | None:
    """A crop around these two lines, with as much room as there can be, or nothing when it gets too tall to read."""
    above, below = _pick(starts, first, -1, ABOVE), _pick(ends, last, 1, BELOW)
    if not above or not below or below[1] - above[1] > TALLEST:
        return None
    (top, near_top), (bottom, near_bottom) = above, below
    if bottom - top > TALLEST:
        top, bottom = near_top, near_bottom
    return Crop(top, bottom, near_top, near_bottom)


def _squeezed(first: Box, last: Box, seams: Seams) -> Crop:
    """The words are in a row of a table that is too tall to show, or nobody knows where the page can be cut."""
    lines = [(box[1] + box[3]) / 2 for box in (first, last)]
    starts = [seam for seam in seams.starts if lines[0] - seam[0] <= FARTHEST]
    ends = [seam for seam in seams.ends if seam[0] - lines[1] <= FARTHEST]
    top, near_top = _pick(starts, lines[0], -1, ABOVE) or (max(0.0, first[1] - PLAIN_ROOM), max(0.0, first[1] - NEAR_ROOM))
    bottom, near_bottom = _pick(ends, lines[1], 1, BELOW) or (min(1.0, last[3] + PLAIN_ROOM), min(1.0, last[3] + NEAR_ROOM))
    if bottom - top > TALLEST:
        fitting = [y for y, _ in seams.ends if near_top < y <= near_top + TALLEST]
        top, bottom = near_top, max(fitting, default=near_top + TALLEST)
    return Crop(top, bottom, near_top, min(bottom, near_bottom))


def _with_head(crop: Crop, line: float, heads: Iterable[tuple[float, float, float]]) -> Crop:
    """Column names just above the cut-out become a part of it. Farther up they are shown on their own."""
    over = [(top, bottom) for top, bottom, end in heads if bottom <= line <= end]
    if not over:
        return crop
    top, bottom = over[-1]

    def joined(start: float) -> float:
        return min(start, top) if start - bottom <= CLOSE_BY and crop.bottom - top <= TALLEST else start

    return replace(crop, top=joined(crop.top), near_top=joined(crop.near_top), head=(top, bottom))


def crop(boxes: Sequence[Box], seams: Seams, *, has_list: bool = False) -> Crop:
    """The part of the page that shows these words, with every row of a table whole. Without words it is the top.

    ``has_list`` says that a list follows the words. Its first lines are then shown too.
    """
    if not boxes:
        ends = [y for y, _ in seams.ends if y <= TALLEST]
        return Crop(0.0, max(ends, default=TALLEST), 0.0, max(ends, default=TALLEST))
    first, last = min(boxes, key=lambda box: box[1]), max(boxes, key=lambda box: box[3])
    from_line, to_line = (first[1] + first[3]) / 2, (last[1] + last[3]) / 2
    starts, ends = ([seam for seam in side if seam[1] != IN_ROW] for side in (seams.starts, seams.ends))
    wanted = [to_line + LIST_START, to_line] if has_list and to_line + LIST_START < 1 - OUTER else [to_line]
    tries = (_around(from_line, line, starts, ends) for line in wanted)
    found = next((one for one in tries if one), None) or _squeezed(first, last, seams)
    return _with_head(found, from_line, seams.heads)
