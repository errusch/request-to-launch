"""Pages of a deal's documents: their text, the exact words quoted from them, and where those words sit."""

from __future__ import annotations

import ctypes
import io
import math
import re
import unicodedata
from collections.abc import Callable, Collection, Iterable
from functools import partial, reduce
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
from PIL import Image

Box = tuple[float, float, float, float]

PAGE_MARK = re.compile(r"^--- page (\d+)[^\n]*\n", re.M)
GRID = 100_000  # pages are measured on a square of this size, then scaled to 0..1
SAME_LINE = 0.6  # share of a letter's height that must overlap for two letters to be on one line
WORD_GAP = 0.12  # a wider jump than this share of the page starts a new box
TOO_TALL = 1.7  # some fonts report letters many times their size. Above this many sizes the font is not believed
ASCENT, DESCENT = 0.9, 0.22  # what a letter takes above and below its line, in sizes
LINE_END_HYPHEN = 2  # how the PDF library reports the hyphen of a word that runs on to the next line
WHOLE_PAGE: Box = (0.0, 0.0, 1.0, 1.0)
SEAM = 0.005  # of the page. Strips of one scan can have a hairline between them
WIDTH = 1800  # dots of a page picture, sharp on a screen that has two dots for one
FAINT = 40  # the difference between the darkest and the brightest dot of a page with nothing on it
PICTURE = 0.1  # of the page. Anything smaller counts as a small picture
SMALL_HIGH, SMALL_WIDE = 0.006, 0.03  # of the page. Flatter ones are rules, narrower ones alone in a row are specks
SAME_PLACE = 0.01  # of the page. Logos and footers come back this close to the same place on other pages
FEW_LETTERS = 1800  # letters, for a whole page of them. Running words have over twice as many, a signature line fewer
READABLE = 300  # letters. With fewer lying on it, for its size, a full page picture has words nobody made readable
PLAIN = str.maketrans(
    {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2010": "-", "\u2011": "-", "\u2012": "-",
     "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u00ad": "", "\ufffe": "-", "\ufeff": "", "\u200b": ""}
)


class DocumentError(Exception):
    """A document could not be opened or a page is not in it."""


def squash(text: str) -> str:
    """Letters and signs only, so a quote matches whatever the line breaks or quote marks are."""
    return "".join(unicodedata.normalize("NFKC", text).translate(PLAIN).split())


def has_quote(page_text: str, quote: str) -> bool:
    wanted = squash(quote)
    return bool(wanted) and wanted in squash(page_text)


def _open(path: Path) -> pdfium.PdfDocument:
    try:
        return pdfium.PdfDocument(str(path))
    except (OSError, pdfium.PdfiumError) as error:
        raise DocumentError(f"Could not open {path.name}: {error}") from error


def _page(pdf: pdfium.PdfDocument, path: Path, index: int) -> pdfium.PdfPage:
    if not 0 <= index < len(pdf):
        raise DocumentError(f"{path.name} has {len(pdf)} pages, so page {index + 1} is not in it")
    return pdf[index]


def count_pages(path: Path) -> int:
    pdf = _open(path)
    try:
        return len(pdf)
    finally:
        pdf.close()


def read_pdf(path: Path, first_page: int = 1) -> dict[int, str]:
    """Text of every page, keyed by the page number printed on it."""
    pdf = _open(path)
    try:
        return {
            first_page + i: pdf[i].get_textpage().get_text_range().replace("\r\n", "\n").replace("\ufffe", "-")
            for i in range(len(pdf))
        }
    finally:
        pdf.close()


def join_pages(pages: dict[int, str], pictured: Collection[int] = ()) -> str:
    """One text with a line before each page. ``pictured`` are the pages with words that were copied from a picture."""
    def head(number: int) -> str:
        return f"--- page {number}{', partly copied from a picture' if number in pictured else ''}"

    return "\n".join(f"{head(number)}\n{pages[number].strip()}" for number in sorted(pages)) + "\n"


def split_pages(text: str) -> dict[int, str]:
    parts = PAGE_MARK.split(text)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def _letters(textpage: pdfium.PdfTextPage) -> tuple[str, list[int]]:
    """The page's letters without spaces, and which letter on the page each one came from."""
    letters: list[str] = []
    origin: list[int] = []
    for i in range(textpage.count_chars()):
        code = pdfium_c.FPDFText_GetUnicode(textpage.raw, i)
        for letter in squash("-" if code == LINE_END_HYPHEN else chr(code)) if code else "":
            letters.append(letter)
            origin.append(i)
    return "".join(letters), origin


def _on_page(page: pdfium.PdfPage, x: float, y: float) -> tuple[float, float]:
    left, top = ctypes.c_int(), ctypes.c_int()
    pdfium_c.FPDF_PageToDevice(page.raw, 0, 0, GRID, GRID, 0, x, y, left, top)
    return left.value / GRID, top.value / GRID


def _size(textpage: pdfium.PdfTextPage, index: int) -> float:
    """How tall a letter is set, in points."""
    matrix = pdfium_c.FS_MATRIX()
    pdfium_c.FPDFText_GetMatrix(textpage.raw, index, matrix)
    return pdfium_c.FPDFText_GetFontSize(textpage.raw, index) * (math.hypot(matrix.b, matrix.d) or 1.0)


def _letter_box(page: pdfium.PdfPage, textpage: pdfium.PdfTextPage, index: int) -> Box:
    left, bottom, right, top = textpage.get_charbox(index, loose=True)
    size = _size(textpage, index)
    if size and top - bottom > size * TOO_TALL:
        x, y = ctypes.c_double(), ctypes.c_double()
        pdfium_c.FPDFText_GetCharOrigin(textpage.raw, index, x, y)
        bottom, top = y.value - size * DESCENT, y.value + size * ASCENT
    corners = [_on_page(page, x, y) for x, y in ((left, bottom), (right, top))]
    xs, ys = zip(*corners, strict=True)
    return min(xs), min(ys), max(xs), max(ys)


def _is_letter(textpage: pdfium.PdfTextPage, index: int) -> bool:
    code = pdfium_c.FPDFText_GetUnicode(textpage.raw, index)
    return bool(code and squash(chr(code)))


def middle(box: Box) -> tuple[float, float]:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def holds(box: Box, spot: tuple[float, float]) -> bool:
    return box[0] <= spot[0] <= box[2] and box[1] <= spot[1] <= box[3]


def _area(box: Box) -> float:
    return (box[2] - box[0]) * (box[3] - box[1])


def same_line(one: Box, other: Box) -> bool:
    height = min(one[3] - one[1], other[3] - other[1]) or 1e-6
    return (min(one[3], other[3]) - max(one[1], other[1])) / height > SAME_LINE


def _joins(line: Box, letter: Box) -> bool:
    return same_line(line, letter) and -WORD_GAP < letter[0] - line[2] < WORD_GAP


def line_boxes(boxes: Iterable[Box]) -> tuple[Box, ...]:
    """One box per line for letters that follow each other."""
    lines: list[Box] = []
    for box in boxes:
        if lines and _joins(lines[-1], box):
            last = lines[-1]
            merged = (min(last[0], box[0]), min(last[1], box[1]), max(last[2], box[2]), max(last[3], box[3]))
            lines = [*lines[:-1], merged]
        else:
            lines = [*lines, box]
    return tuple(tuple(round(min(1.0, max(0.0, v)), 4) for v in line) for line in lines)


def _spots(path: Path, index: int, find: Callable[[str, list[int]], Iterable[tuple[int, int]]]) -> list[tuple[Box, ...]]:
    """The place of every letter, for each stretch of letters that ``find`` picks out of the page."""
    pdf = _open(path)
    try:
        page = _page(pdf, path, index)
        textpage = page.get_textpage()
        letters, origin = _letters(textpage)
        return [tuple(_letter_box(page, textpage, i) for i in origin[start:end]) for start, end in find(letters, origin)]
    finally:
        pdf.close()


def quote_spots(path: Path, index: int, quote: str) -> tuple[Box, ...]:
    """Where every letter of the quoted words sits, as shares of the page's width and height."""
    wanted = squash(quote)

    def first(letters: str, _origin: list[int]) -> list[tuple[int, int]]:
        start = letters.find(wanted) if wanted else -1
        return [(start, start + len(wanted))] if start >= 0 else []

    return next(iter(_spots(path, index, first)), ())


def quote_boxes(path: Path, index: int, quote: str) -> tuple[Box, ...]:
    """Where the quoted words sit on the page, one box per line."""
    return line_boxes(quote_spots(path, index, quote))


def stands_alone(letters: str, origin: list[int], start: int, end: int) -> bool:
    """Whether a number is not a piece of a longer one. The next cell of a table may follow it, after a space."""
    before = start > 0 and origin[start] - origin[start - 1] == 1 and letters[start - 1] in "0123456789.,"
    after = end < len(letters) and origin[end] - origin[end - 1] == 1 and letters[end].isdigit()
    return not before and not after


def find_amount(amount: str, letters: str, origin: list[int]) -> list[tuple[int, int]]:
    """Every stretch of letters that prints this amount. The amount comes without commas, like 6798.00."""
    whole, _, cents = amount.partition(".")
    if not whole.isdigit() or len(cents) != 2:
        return []
    printed = re.compile(rf"\$?{int(whole):,}\.{cents}")
    return [found.span() for found in printed.finditer(letters) if stands_alone(letters, origin, *found.span())]


def amount_boxes(path: Path, index: int, amount: str) -> tuple[Box, ...]:
    """Every place a page prints this amount."""
    return tuple(box for spots in _spots(path, index, partial(find_amount, amount)) for box in line_boxes(spots))


def ink(path: Path, index: int) -> tuple[Box, ...]:
    """The place of every letter on a page. A scan has none."""
    pdf = _open(path)
    try:
        page = _page(pdf, path, index)
        textpage = page.get_textpage()
        boxes = [textpage.get_charbox(i) for i in range(textpage.count_chars())]
        spots = [(*_on_page(page, left, top), *_on_page(page, right, bottom))
                 for left, bottom, right, top in boxes if top > bottom]
        return tuple((min(a, c), min(b, d), max(a, c), max(b, d)) for a, b, c, d in spots)
    finally:
        pdf.close()


# Words that are only in a picture


def _together(one: Box, other: Box) -> Box:
    return min(one[0], other[0]), min(one[1], other[1]), max(one[2], other[2]), max(one[3], other[3])


def _touch(one: Box, other: Box) -> bool:
    return all(one[k] <= other[k + 2] + SEAM and other[k] <= one[k + 2] + SEAM for k in (0, 1))


def _picture_box(page: pdfium.PdfPage, picture: pdfium.PdfObject) -> Box:
    """Where a picture sits on the page. One inside a form is measured from that form."""
    rect, holder = picture.get_bounds(), picture.container
    while holder:
        rect, holder = holder.get_matrix().on_rect(*rect), holder.container
    xs, ys = zip(*(_on_page(page, x, y) for x, y in ((rect[0], rect[1]), (rect[2], rect[3]))), strict=True)
    return tuple(min(1.0, max(0.0, value)) for value in (min(xs), min(ys), max(xs), max(ys)))


def _picture_boxes(page: pdfium.PdfPage) -> list[Box]:
    return [_picture_box(page, picture) for picture in page.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_IMAGE])]


def joined(boxes: Iterable[Box]) -> list[Box]:
    """Pictures that touch count as one. Many scanners save a page as strips."""
    whole: list[Box] = []
    for box in sorted(boxes, key=lambda b: (b[1], b[0])):
        near = [other for other in whole if _touch(other, box)]
        whole = [*(other for other in whole if other not in near), reduce(_together, near, box)]
    return whole


def _is_blank(page: pdfium.PdfPage) -> bool:
    darkest, brightest = page.render(scale=0.25).to_pil().convert("L").getextrema()
    return brightest - darkest < FAINT


def unread_pictures(path: Path, index: int) -> tuple[Box, ...]:
    """The parts of a page whose words are only in a picture, such as a scan or a pasted price table."""
    pdf = _open(path)
    try:
        page = _page(pdf, path, index)
        textpage = page.get_textpage()
        count = textpage.count_chars()
        if not count:
            return () if _is_blank(page) else (WHOLE_PAGE,)
        large = [box for box in joined(_picture_boxes(page)) if _area(box) >= PICTURE]
        if not large:
            return ()
        spots = [middle(_letter_box(page, textpage, i)) for i in range(count) if _is_letter(textpage, i)]
        return tuple(box for box in large if sum(holds(box, spot) for spot in spots) < _area(box) * READABLE)
    finally:
        pdf.close()


def _is_new(box: Box, others: Iterable[Box]) -> bool:
    """Whether no other page has a picture of this size in this place."""
    return not any(all(abs(a - b) <= SAME_PLACE for a, b in zip(box, other, strict=True)) for other in others)


def _without_words(page: pdfium.PdfPage, boxes: Iterable[Box]) -> list[Box]:
    """The pictures with almost no letters on them that can be read."""
    textpage = page.get_textpage()
    count = textpage.count_chars()
    signs = [i for i in range(count) if chr(pdfium_c.FPDFText_GetUnicode(textpage.raw, i)).isalnum()]
    spots = [middle(_letter_box(page, textpage, i)) for i in signs]
    return [box for box in boxes if sum(holds(box, spot) for spot in spots) < _area(box) * FEW_LETTERS]


def small_pictures(path: Path) -> dict[int, tuple[Box, ...]]:
    """Small pictures that may hold words, by page: a line of a table cell, or a signature. Each is on one page only."""
    pdf = _open(path)
    try:
        every = {index: _picture_boxes(pdf[index]) for index in range(len(pdf))}
        found = {}
        for index, boxes in every.items():
            others = [box for other, listed in every.items() if other != index for box in listed]
            small = [box for box in boxes if _area(box) < PICTURE and box[3] - box[1] >= SMALL_HIGH]
            fresh = [box for box in small if _is_new(box, others)]
            wide = [box for box in fresh if box[2] - box[0] >= SMALL_WIDE]
            rows = [box for box in fresh if any(box[1] < other[3] and other[1] < box[3] for other in wide)]
            found[index] = tuple(_without_words(pdf[index], rows)) if rows else ()
        return {index: boxes for index, boxes in found.items() if boxes}
    finally:
        pdf.close()


def cut_out(path: Path, index: int, box: Box, longest: int = 1500) -> tuple[bytes, int, int]:
    """A part of a page as a picture, with its width and height in dots."""
    pdf = _open(path)
    try:
        page = _page(pdf, path, index)
        wide, high = page.get_width() * (box[2] - box[0]), page.get_height() * (box[3] - box[1])
        whole = page.render(scale=min(longest / wide, longest / high)).to_pil().convert("RGB")
        part = whole.crop((round(box[0] * whole.width), round(box[1] * whole.height),
                           round(box[2] * whole.width), round(box[3] * whole.height)))
        picture = io.BytesIO()
        part.save(picture, "WEBP", quality=90)
        return picture.getvalue(), part.width, part.height
    finally:
        pdf.close()


def page_text(path: Path, index: int) -> str:
    """The words of one page."""
    pdf = _open(path)
    try:
        return _page(pdf, path, index).get_textpage().get_text_range().replace("\r\n", "\n").replace("\ufffe", "-")
    finally:
        pdf.close()


def page_image(path: Path, index: int, width: int = WIDTH) -> Image.Image:
    """One page, drawn this many dots wide."""
    pdf = _open(path)
    try:
        page = _page(pdf, path, index)
        return page.render(scale=width / page.get_width()).to_pil().convert("RGB")
    finally:
        pdf.close()


def page_picture(path: Path, index: int, width: int = WIDTH) -> bytes:
    """One page as a picture file."""
    picture = io.BytesIO()
    page_image(path, index, width).save(picture, "WEBP", quality=82, method=4)
    return picture.getvalue()


def render_page(path: Path, index: int, out: Path, width: int = WIDTH) -> Path:
    """Save one page as a picture."""
    picture = page_picture(path, index, width)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(picture)
    return out
