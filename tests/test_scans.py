import ctypes
import io
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
import pytest
from PIL import Image, ImageDraw

from request_to_launch import documents, scans
from request_to_launch.scans import Cell, Line

PICTURES = Path(__file__).parent / "fixtures" / "picture_pages.pdf"  # two pasted price tables, then a cover
PRICES = Path(__file__).parent / "fixtures" / "price_pages.pdf"


def row(top, *cells, height=0.02):
    return Line(top, top + height, tuple(Cell(text, left, right) for text, left, right in cells))


SUPPORT = row(0.30, ("Technical Support (Per Hour)", 0.15, 0.47), ("$ Included in per user license cost", 0.53, 0.62))
YEAR_2 = row(0.48, ("Support and Maintenance", 0.15, 0.40), ("$ 6,798.00", 0.80, 0.87))
PROSE = row(0.60, ("Prices should be valid for a minimum of 120 days", 0.10, 0.90))
LINES = (SUPPORT, YEAR_2, PROSE)


# Which parts of a page have to be read as a picture


def test_a_pasted_price_table_has_to_be_read_as_a_picture():
    (left, top, right, bottom), = documents.unread_pictures(PICTURES, 0)
    assert (left, right) == pytest.approx((0.096, 0.885), abs=0.01)
    assert top < 0.13 and bottom > 0.85  # the whole table, and the small logo above it is left out


@pytest.mark.parametrize(("path", "index"), [(PRICES, 0), (PRICES, 2), (PICTURES, 2)])
def test_words_that_can_be_read_are_not_copied_from_the_picture_behind_them(path, index):
    assert documents.unread_pictures(path, index) == ()


def scanned(path, strips=1):
    """A page that is one photo of its words, or a few strips of it, the way scanners save them."""
    sheet = Image.new("RGB", (850, 1100), "white")
    ImageDraw.Draw(sheet).text((100, 500), "Signed on March 1", fill="black")
    pdf = pdfium.PdfDocument.new()
    page, tall = pdf.new_page(612, 792), 1100 // strips
    for n in range(strips):
        jpeg = io.BytesIO()
        sheet.crop((0, n * tall, 850, (n + 1) * tall)).save(jpeg, "JPEG")
        picture = pdfium.PdfImage.new(pdf)
        picture.load_jpeg(jpeg)
        picture.set_matrix(pdfium.PdfMatrix().scale(612, 792 / strips).translate(0, 792 - (n + 1) * 792 / strips))
        page.insert_obj(picture)
    page.gen_content()
    pdf.save(str(path))
    return path


@pytest.mark.parametrize("strips", [1, 20])
def test_a_scan_is_one_picture_however_it_was_saved(tmp_path, strips):
    assert documents.unread_pictures(scanned(tmp_path / "scan.pdf", strips), 0) == ((0.0, 0.0, 1.0, 1.0),)


def drawn(path, *boxes):
    """A page with black boxes on it, the way letters look when a program saved them as drawings."""
    pdf = pdfium.PdfDocument.new()
    page = pdf.new_page(612, 792)
    for box in boxes:
        shape = pdfium_c.FPDFPageObj_CreateNewRect(*box)
        pdfium_c.FPDFPath_SetDrawMode(shape, pdfium_c.FPDF_FILLMODE_WINDING, False)
        pdfium_c.FPDFPage_InsertObject(page, shape)
    page.gen_content()
    pdf.save(str(path))
    return path


def test_a_page_that_shows_something_but_has_no_letters_is_read_as_a_whole(tmp_path):
    assert documents.unread_pictures(drawn(tmp_path / "a.pdf", (100, 400, 60, 12)), 0) == ((0.0, 0.0, 1.0, 1.0),)
    assert documents.unread_pictures(drawn(tmp_path / "b.pdf"), 0) == ()  # a blank page


# Asking Claude


class Engine:
    """Answers with one line for each picture, from a tenth of its width to the middle."""

    def __init__(self):
        self.asked = []

    def ask(self, job, prompt, pictures, part):
        self.asked.append((job, prompt, pictures, part))
        wide = [Image.open(io.BytesIO(picture)).width for picture in pictures]
        lines = [{"top": 0, "bottom": 60, "cells": [{"text": "Year 2", "left": w // 10, "right": w // 2}]} for w in wide]
        return {"pictures": [{"picture": n, "lines": [line]} for n, line in enumerate(lines, 1)]}


def test_the_words_come_back_with_their_place_on_the_page():
    engine = Engine()
    found = scans.read(engine.ask, {"proposal": (PICTURES, 767)})
    assert set(found.pages) == {"proposal-767", "proposal-768"}
    (left, top, right, _), = documents.unread_pictures(PICTURES, 0)
    line, = found.pages["proposal-767"]
    cell, = line.cells
    assert (cell.text, line.top) == ("Year 2", pytest.approx(top, abs=0.001))
    assert cell.left == pytest.approx(left + (right - left) * 0.1, abs=0.001)
    assert cell.right == pytest.approx(left + (right - left) * 0.5, abs=0.001)


def test_claude_is_told_which_picture_is_which_and_how_big_it_is():
    engine = Engine()
    scans.read(engine.ask, {"proposal": (PICTURES, 767)})
    (job, prompt, pictures, part), = engine.asked
    assert (job, part, len(pictures)) == ("read_pictures", "proposal_1", 2)
    size = Image.open(io.BytesIO(pictures[0])).size
    assert f"Picture 1 is {size[0]} dots wide and {size[1]} dots high" in prompt


def test_a_long_scan_is_read_a_few_pages_at_a_time(tmp_path, monkeypatch):
    monkeypatch.setattr(scans, "AT_ONCE", 1)
    engine = Engine()
    found = scans.read(engine.ask, {"proposal": (PICTURES, 767)})
    assert sorted(part for *_, part in engine.asked) == ["proposal_1", "proposal_2"]
    assert set(found.pages) == {"proposal-767", "proposal-768"}


def test_a_picture_claude_skipped_counts_as_unreadable():
    found = scans.read(lambda *_: {"pictures": [{"picture": 1, "lines": []}]}, {"proposal": (PICTURES, 767)})
    assert set(found.pages) == {"proposal-768"}  # the first picture has no words, the second one is missing
    assert found.pages["proposal-768"][0].cells[0].text == "[unreadable]"


def test_nothing_is_asked_when_every_page_can_be_read():
    engine = Engine()
    assert scans.read(engine.ask, {"contract": (PRICES, 759)}) == scans.Scans()
    assert engine.asked == []


# Using the words


def test_the_copied_words_join_the_page():
    merged = scans.with_words({767: "Page | 2\n", 768: "Other"}, "proposal", scans.Scans({"proposal-767": LINES[:2]}))
    assert merged[767].startswith("Page | 2\nTechnical Support (Per Hour)   $ Included in per user license cost\n")
    assert merged[768] == "Other"


@pytest.mark.parametrize(("quote", "expected"), [
    ("Support and Maintenance $ 6,798.00", ((0.15, 0.48, 0.40, 0.50), (0.80, 0.48, 0.87, 0.50))),
    ("Support and Maintenance $6,798.00", ((0.15, 0.48, 0.40, 0.50), (0.80, 0.48, 0.87, 0.50))),
    ("Free support", ()),
    ("", ()),
])
def test_a_quote_is_found_cell_by_cell(quote, expected):
    assert scans.quote_boxes(LINES, quote) == expected


def test_a_part_of_a_line_is_marked_about_where_it_stands():
    (left, top, right, bottom), = scans.quote_boxes(LINES, "a minimum of 120 days")
    assert (top, bottom) == (0.60, 0.62)
    assert 0.5 < left < 0.6 and right == pytest.approx(0.9, abs=0.001)


def test_a_part_of_a_cell_with_several_lines_marks_the_whole_cell():
    tall = row(0.28, ("Yes, the system connects to the files of the city through a service", 0.47, 0.88), height=0.08)
    assert scans.quote_boxes((tall,), "the files of the city") == (pytest.approx((0.47, 0.28, 0.88, 0.36)),)


def test_a_quote_can_run_over_lines():
    assert len(scans.quote_boxes(LINES, "$ 6,798.00 Prices should be valid")) == 2


def test_an_amount_is_found_in_its_cell():
    assert scans.amount_boxes(LINES, "6798.00") == (pytest.approx((0.80, 0.48, 0.87, 0.50), abs=0.02),)
    assert scans.amount_boxes(LINES, "798.00") == ()
    assert scans.amount_boxes(LINES, "6,798") == ()


def test_the_words_survive_a_trip_to_the_disk():
    kept = scans.Scans({"proposal-767": LINES})
    assert scans.Scans.from_json(kept.to_json()) == kept


# Small pictures between the words, such as a line of a table cell or a signature


WORDS = ("The system sends a reminder", "before a record is deleted.", "The city can change the text", "of every reminder.")


def words(text, size=(400, 26)):
    """A picture of some words, the way an editor saves them when it changes a line of a contract."""
    picture = Image.new("RGB", size, "white")
    ImageDraw.Draw(picture).text((4, 3), text, fill="black", font_size=20)
    return picture


def logo(size=(400, 120)):
    picture = Image.new("RGB", size, "white")
    ImageDraw.Draw(picture).ellipse((10, 10, 110, 110), fill="navy")
    return picture


def bars(size=(1200, 200)):
    """A table whose heads are white on dark bars."""
    picture = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(picture)
    for top in (10, 110):
        draw.rectangle((0, top, size[0], top + 34), fill="navy")
        draw.text((20, top + 60), "Licenses   154   142", fill="black", font_size=24)
    return picture


def paper(path, *pages):
    """A PDF with a page for each list. An entry is words, a picture or None for a rule, then left, top, size."""
    pdf = pdfium.PdfDocument.new()
    for entries in pages:
        page = pdf.new_page(612, 792)
        for what, left, top, *size in entries:
            if what is None:
                wide, high = size
                rule = pdfium_c.FPDFPageObj_CreateNewRect(left * 612, 792 * (1 - top - high), wide * 612, high * 792)
                pdfium_c.FPDFPath_SetDrawMode(rule, pdfium_c.FPDF_FILLMODE_WINDING, False)
                pdfium_c.FPDFPage_InsertObject(page, rule)
                continue
            if isinstance(what, str):
                shape = pdfium_c.FPDFPageObj_NewTextObj(pdf.raw, b"Helvetica", 11)
                letters = (what + "\0").encode("utf-16-le")
                pdfium_c.FPDFText_SetText(shape, ctypes.cast(letters, pdfium_c.FPDF_WIDESTRING))
                pdfium_c.FPDFPageObj_Transform(shape, 1, 0, 0, 1, left * 612, 792 * (1 - top) - 10)
                pdfium_c.FPDFPage_InsertObject(page, shape)
                continue
            jpeg = io.BytesIO()
            what.save(jpeg, "JPEG", quality=95)
            picture = pdfium.PdfImage.new(pdf)
            picture.load_jpeg(jpeg)
            wide, high = size[0] * 612, size[1] * 792
            picture.set_matrix(pdfium.PdfMatrix().scale(wide, high).translate(left * 612, 792 * (1 - top) - high))
            page.insert_obj(picture)
        page.gen_content()
    pdf.save(str(path))
    return path


def lines(first=0.1, step=0.02):
    return [(text, 0.12, first + step * n) for n, text in enumerate(WORDS)]


PATCH = (words("within 30 days of the request"), 0.12, 0.18, 0.35, 0.016)


def test_a_line_that_is_a_small_picture_is_read_as_a_strip_of_full_width(tmp_path):
    path = paper(tmp_path / "a.pdf", [*lines(), PATCH, *lines(0.2)])
    assert documents.unread_pictures(path, 0) == ()
    (index, (left, top, right, bottom)), = scans.unread(path)
    assert (index, left, right) == (0, 0.0, 1.0)
    assert 0.17 < top <= 0.18 and 0.196 <= bottom < 0.205  # this line, and none of the next ones


def test_a_strip_never_slices_a_line(tmp_path):
    path = paper(tmp_path / "a.pdf", [*lines(), PATCH, *lines(0.2)])
    (_, (_, top, _, bottom)), = scans.unread(path)
    for _, low, _, high in documents.ink(path, 0):
        assert not low < top < high and not low < bottom < high


def test_a_row_of_a_table_is_read_whole(tmp_path):
    level = [(None, 0.1, top, 0.8, 0.0012) for top in (0.09, 0.19, 0.29)]
    upright = [(None, left, 0.09, 0.0015, 0.2) for left in (0.1, 0.5, 0.9)]
    patch = (words("within 30 days of the request"), 0.12, 0.24, 0.3, 0.016)
    cell = [("When does the vendor", 0.12, 0.2), ("answer a question", 0.12, 0.22), ("of the city?", 0.12, 0.26)]
    path = paper(tmp_path / "a.pdf", [*level, *upright, *lines(), *cell, patch])
    (_, (_, top, _, bottom)), = scans.unread(path)
    assert (top, bottom) == pytest.approx((0.19, 0.291), abs=0.003)


def test_strips_that_touch_are_joined(tmp_path):
    below = (words("and once more after that"), 0.12, 0.2, 0.35, 0.016)
    assert len(scans.unread(paper(tmp_path / "a.pdf", [*lines(), PATCH, below, *lines(0.22)]))) == 1
    apart = (words("and once more after that"), 0.12, 0.5, 0.35, 0.016)
    assert len(scans.unread(paper(tmp_path / "b.pdf", [*lines(), PATCH, *lines(0.2), apart]))) == 2


def test_a_small_picture_inside_a_large_one_is_not_read_twice(tmp_path):
    scan = (words("A pasted page", (800, 800)), 0.1, 0.3, 0.8, 0.5)
    inside = (words("with a patch on it"), 0.2, 0.6, 0.3, 0.016)
    (_, box), = scans.unread(paper(tmp_path / "a.pdf", [*lines(), scan, inside]))
    assert box == pytest.approx((0.1, 0.3, 0.9, 0.8), abs=0.01)


def test_a_logo_is_not_read_even_when_it_is_there_only_once(tmp_path):
    assert scans.unread(paper(tmp_path / "a.pdf", [*lines(), (logo(), 0.1, 0.4, 0.3, 0.08)])) == []


def test_a_pasted_table_with_dark_heads_is_not_a_logo(tmp_path):
    assert len(scans.unread(paper(tmp_path / "a.pdf", [*lines(), (bars(), 0.1, 0.4, 0.8, 0.1)]))) == 1


def test_the_words_of_a_small_picture_take_the_same_way_as_all_others(tmp_path):
    engine, path = Engine(), paper(tmp_path / "a.pdf", [*lines(), PATCH, *lines(0.2)])
    found = scans.read(engine.ask, {"contract": (path, 40)})
    assert len(engine.asked) == 1 and set(found.pages) == {"contract-40"}
    line, = found.pages["contract-40"]
    assert line.top == pytest.approx(0.18, abs=0.01)
    assert "Year 2" in scans.with_words(documents.read_pdf(path, 40), "contract", found)[40]


def test_a_strip_claude_skipped_is_unreadable_only_where_it_is(tmp_path):
    path = paper(tmp_path / "a.pdf", [*lines(), PATCH, *lines(0.2)])
    line, = scans.read(lambda *_: {"pictures": []}, {"contract": (path, 40)}).pages["contract-40"]
    assert line.top > 0.17 and line.bottom < 0.21


def test_only_marks_from_the_copied_lines_come_from_a_picture():
    marks = scans.quote_boxes(LINES, "Support and Maintenance $ 6,798.00")
    assert scans.is_copied(LINES, "Support and Maintenance $ 6,798.00", marks)
    assert not scans.is_copied(LINES, "Support and Maintenance $ 6,798.00", ((0.1, 0.2, 0.3, 0.4),))
    assert not scans.is_copied(LINES, "Free support", ())


def test_an_amount_the_page_prints_itself_is_marked_once():
    printed = ((0.801, 0.482, 0.868, 0.498),)
    assert scans.amount_boxes(LINES, "6798.00", printed) == ()
    assert len(scans.amount_boxes(LINES, "6798.00", ((0.80, 0.70, 0.87, 0.72),))) == 1
