"""Words that a page holds only in a picture, such as a scan, a pasted price table or one line of a table cell.

Claude copies them line by line and says where each one sits, so they can be quoted and marked like any other words.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from itertools import batched, groupby
from pathlib import Path

from PIL import Image, ImageFilter

from . import documents, prompts, seams
from .documents import Box
from .models import Shape

AT_ONCE = 6  # pictures in one question
CELL_GAP = "   "
ONE_LINE = 0.024  # of the page. A taller cell holds several lines, so nobody knows where in it a few words stand
SOLID = 7  # dots, on a page drawn seams.WORK wide. No letter or pen stroke of a contract is this thick
BLOT = 0.001  # of a picture. A logo has more solid color than this
LOGO = 0.5  # of the page's width. Wider pictures with solid color are tables with dark heads

Ask = Callable[[str, str, Sequence[bytes], str], dict]


@dataclass(frozen=True)
class Cell(Shape):
    """A stretch of words. Places are shares of the page's width and height."""

    text: str
    left: float
    right: float


@dataclass(frozen=True)
class Line(Shape):
    """One printed line, or one row of a table with a cell for each column that has words."""

    top: float
    bottom: float
    cells: tuple[Cell, ...]


@dataclass(frozen=True)
class Scans(Shape):
    """The lines that were copied from pictures, by page name such as proposal-766."""

    pages: dict[str, tuple[Line, ...]] = field(default_factory=dict)

    def of(self, role: str) -> dict[int, tuple[Line, ...]]:
        names = ((name.rsplit("-", 1), lines) for name, lines in self.pages.items())
        return {int(page): lines for (doc, page), lines in names if doc == role}


@dataclass(frozen=True)
class _Cut:
    page: str
    box: Box
    picture: bytes
    width: int
    height: int


# Finding the pictures


def _is_logo(thick: Image.Image, box: Box) -> bool:
    """Whether a picture has solid color in it. ``thick`` is the page with all thin strokes taken away."""
    wide, high = thick.size
    dots = thick.crop((round(box[0] * wide), round(box[1] * high), round(box[2] * wide), round(box[3] * high))).histogram()
    return box[2] - box[0] < LOGO and sum(dots[:seams.DARK]) > sum(dots) * BLOT


def _nearest(cuts: Sequence[seams.Seam], line: float, edge: float) -> float:
    """The closest place to cut on one side of a line. A row of a table stays whole when its end is not far away."""
    away = sorted((abs(y - line), y, kind) for y, kind in cuts)
    whole = [y for far, y, kind in away if kind != seams.IN_ROW and far <= seams.FARTHEST]
    return next(iter([*whole, *(y for _, y, _ in away), edge]))


def _strip(box: Box, cuts: seams.Seams) -> Box:
    """The part of the page around a small picture, over the full width, so its words are read with their neighbours."""
    above, below = [cut for cut in cuts.starts if cut[0] <= box[1]], [cut for cut in cuts.ends if cut[0] >= box[3]]
    return 0.0, _nearest(above, box[1], 0.0), 1.0, _nearest(below, box[3], 1.0)


def _strips(path: Path, index: int, small: Sequence[Box], large: Sequence[Box]) -> list[Box]:
    """The strips to read around the small pictures of a page. No line of words is cut through."""
    alone = [box for box in small if not any(documents.holds(other, documents.middle(box)) for other in large)]
    if not alone:
        return []
    page = documents.page_image(path, index, seams.WORK)
    thick = page.convert("L").filter(ImageFilter.MaxFilter(SOLID))
    worded = [box for box in alone if not _is_logo(thick, box)]
    cuts = seams.find(page, [*documents.ink(path, index), *worded]) if worded else seams.Seams()
    return documents.joined(_strip(box, cuts) for box in worded)


def unread(path: Path) -> list[tuple[int, Box]]:
    """Every part of a PDF whose words are only in a picture, from top to bottom, with the index of its page."""
    small = documents.small_pictures(path)
    found = []
    for index in range(documents.count_pages(path)):
        large = documents.unread_pictures(path, index)
        parts = [*large, *_strips(path, index, small.get(index, ()), large)]
        found = [*found, *((index, box) for box in sorted(parts, key=lambda part: part[1]))]
    return found


# Asking Claude


def _cuts(role: str, path: Path, first_page: int) -> list[_Cut]:
    return [_Cut(f"{role}-{first_page + index}", box, *documents.cut_out(path, index, box)) for index, box in unread(path)]


def _line(cut: _Cut, raw: Mapping) -> Line:
    """From dots in the cut-out to shares of the page."""
    left, top, right, bottom = cut.box

    def across(dots: int) -> float:
        return round(left + (right - left) * min(max(dots / cut.width, 0), 1), 4)

    def down(dots: int) -> float:
        return round(top + (bottom - top) * min(max(dots / cut.height, 0), 1), 4)

    cells = tuple(Cell(cell["text"], across(cell["left"]), across(cell["right"])) for cell in raw["cells"])
    return Line(down(raw["top"]), down(raw["bottom"]), cells)


def _skipped(cut: _Cut) -> Line:
    """A picture without an answer counts as words that cannot be read."""
    left, top, right, bottom = cut.box
    return Line(round(top, 4), round(bottom, 4), (Cell(prompts.UNREADABLE, round(left, 4), round(right, 4)),))


def _copy(ask: Ask, part: str, cuts: Sequence[_Cut]) -> dict[str, tuple[Line, ...]]:
    sizes = [(cut.width, cut.height) for cut in cuts]
    answer = ask("read_pictures", prompts.read_pictures(sizes), [cut.picture for cut in cuts], part)
    lines = {entry["picture"]: entry["lines"] for entry in answer["pictures"]}
    pages: dict[str, tuple[Line, ...]] = {}
    for number, cut in enumerate(cuts, 1):
        copied = tuple(_line(cut, raw) for raw in lines[number]) if number in lines else (_skipped(cut),)
        pages = {**pages, cut.page: (*pages.get(cut.page, ()), *copied)}
    return pages


def read(ask: Ask, papers: Mapping[str, tuple[Path, int]]) -> Scans:
    """Copy the words of every picture in the documents. ``papers`` gives the PDF and the first page number for each role."""
    jobs = [(f"{role}_{number}", cuts) for role, (path, first) in papers.items()
            for number, cuts in enumerate(batched(_cuts(role, path, first), AT_ONCE), 1)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        copied = list(pool.map(lambda job: _copy(ask, *job), jobs))
    pages: dict[str, tuple[Line, ...]] = {}
    for part in copied:
        pages = {**pages, **{name: (*pages.get(name, ()), *lines) for name, lines in part.items()}}
    return Scans({name: lines for name, lines in pages.items() if lines})


# Using the words


def with_words(pages: Mapping[int, str], role: str, scans: Scans) -> dict[int, str]:
    """The text of a document's pages, with the words from their pictures added at the end of each page."""
    copied = {page: "\n".join(CELL_GAP.join(cell.text for cell in line.cells) for line in lines)
              for page, lines in scans.of(role).items()}
    return {page: f"{text.rstrip()}\n{copied[page]}\n" if page in copied else text for page, text in pages.items()}


def _letters(lines: Sequence[Line]) -> tuple[str, list[int], list[tuple[int, int, int]]]:
    """The letters without spaces, a running number that jumps at every space, and the line, cell and sign of each."""
    letters: list[str] = []
    origin: list[int] = []
    places: list[tuple[int, int, int]] = []
    number = 0
    for row, line in enumerate(lines):
        for column, cell in enumerate(line.cells):
            for spot, sign in enumerate(cell.text):
                for letter in documents.squash(sign):
                    letters.append(letter)
                    origin.append(number + spot)
                    places.append((row, column, spot))
            number += len(cell.text) + 1
    return "".join(letters), origin, places


def _boxes(lines: Sequence[Line], places: Sequence[tuple[int, int, int]]) -> list[Box]:
    """One box per cell. A part of a line is marked about where it stands, a part of a cell with several lines as a whole."""
    boxes = []
    for (row, column), group in groupby(places, key=lambda place: place[:2]):
        spots, line = [spot for *_, spot in group], lines[row]
        cell = line.cells[column]
        first, last = (spots[0], spots[-1] + 1) if line.bottom - line.top <= ONE_LINE else (0, len(cell.text))
        step = (cell.right - cell.left) / len(cell.text)
        left, right = cell.left + step * first, cell.left + step * last
        boxes.append((round(left, 4), line.top, round(right, 4), line.bottom))
    return boxes


def quote_boxes(lines: Sequence[Line], quote: str) -> tuple[Box, ...]:
    """Where the quoted words sit, or nothing when the lines do not hold them."""
    letters, _, places = _letters(lines)
    wanted = documents.squash(quote)
    start = letters.find(wanted) if wanted else -1
    return tuple(_boxes(lines, places[start:start + len(wanted)])) if start >= 0 else ()


def is_copied(lines: Sequence[Line], quote: str, boxes: Sequence[Box]) -> bool:
    """Whether the marks of a quote came from the copied lines. The same words can also be printed on the page itself."""
    return bool(boxes) and tuple(tuple(box) for box in boxes) == quote_boxes(lines, quote)


def amount_boxes(lines: Sequence[Line], amount: str, printed: Sequence[Box] = ()) -> tuple[Box, ...]:
    """Every place where the lines hold this amount, without the places in ``printed`` that the page gave itself."""
    letters, origin, places = _letters(lines)
    found = documents.find_amount(amount, letters, origin)
    boxes = [box for start, end in found for box in _boxes(lines, places[start:end])]
    return tuple(box for box in boxes if not any(documents.holds(box, documents.middle(other)) for other in printed))
