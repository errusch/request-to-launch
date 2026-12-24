"""A crop of a page must never slice through a line of words. The price pages and one proposal page are the test."""
from dataclasses import replace
from pathlib import Path

import pypdfium2 as pdfium
import pytest
from PIL import Image, ImageChops, ImageDraw

from request_to_launch import documents, seams

FIXTURES = Path(__file__).parent / "fixtures"
PAGES = [("price_pages.pdf", 0), ("price_pages.pdf", 1), ("price_pages.pdf", 2), ("tall_letters.pdf", 0)]


def letters(name, index):
    """Top and bottom of the ink of every letter, read from the file and not from the picture."""
    pdf = pdfium.PdfDocument(str(FIXTURES / name))
    page = pdf[index]
    words, height = page.get_textpage(), page.get_height()
    boxes = [words.get_charbox(i) for i in range(words.count_chars()) if words.get_text_range(i, 1).strip()]
    return [((height - top) / height, (height - bottom) / height) for _, bottom, _, top in boxes if top > bottom]


@pytest.fixture(scope="module", params=PAGES, ids=lambda page: f"{page[0]}-{page[1] + 1}")
def page(request):
    name, index = request.param
    drawn = documents.page_image(FIXTURES / name, index, seams.WORK)
    return seams.find(drawn, documents.ink(FIXTURES / name, index)), letters(name, index)


@pytest.fixture(scope="module")
def totals():
    """Page 761, the yearly totals."""
    return seams.find(documents.page_image(FIXTURES / "price_pages.pdf", 2, seams.WORK))


def test_no_cut_runs_through_a_letter(page):
    found, ink = page
    dots = 4 / 1553  # a tail that touches the rule under it may lose this much
    for cut, _ in (*found.starts, *found.ends):
        assert not [y for y in ink if y[0] + dots < cut < y[1] - dots], cut


def test_there_is_a_place_to_cut_around_every_line(page):
    found, ink = page
    for top, bottom in ink:
        middle = (top + bottom) / 2
        assert any(0 <= middle - y < 0.09 for y, _ in found.starts), top
        assert any(0 <= y - middle < 0.09 for y, _ in found.ends), top


SUPPORT_YEAR_2 = ((0.12, 0.25, 0.42, 0.27), (0.67, 0.25, 0.78, 0.27))


def test_a_crop_shows_the_marked_line_and_some_lines_around_it(totals):
    crop = seams.crop(SUPPORT_YEAR_2, totals)
    assert 0.18 < crop.top < 0.235 and 0.285 < crop.bottom < 0.34
    assert crop.top <= crop.near_top < 0.26 < crop.near_bottom <= crop.bottom


def test_the_close_crop_holds_the_marked_line_only(totals):
    crop = seams.crop(SUPPORT_YEAR_2, totals)
    assert crop.near_bottom - crop.near_top < 0.035  # one row of the table


def test_a_black_bar_is_never_inside_the_edge_of_a_crop(totals):
    """The bar under Year 3 Total runs from 0.425 to 0.456. A crop ends above it or goes on past it."""
    crop = seams.crop(((0.3, 0.375, 0.5, 0.395),), totals)
    assert not 0.426 < crop.bottom < 0.4555


def test_a_crop_starts_on_the_rule_of_a_table_when_one_is_near(totals):
    crop = seams.crop(SUPPORT_YEAR_2, totals)
    assert crop.top in {y for y, kind in totals.starts if kind == seams.RULE}


def table(rules, lines, uprights=(150, 700, 1050)):
    """A page of 1200 by 1553 dots with a ruled table. Every line of words is a row of narrow bars."""
    page = Image.new("L", (1200, 1553), 255)
    draw = ImageDraw.Draw(page)
    for y in rules:
        draw.rectangle((uprights[0], y, uprights[-1], y + 1), fill=0)
    for x in uprights:
        draw.rectangle((x, rules[0], x + 1, rules[-1]), fill=0)
    for y in lines:
        for x in range(170, 680, 12):
            draw.rectangle((x, y, x + 5, y + 20), fill=0)
    return page


def test_a_cut_out_of_a_table_shows_whole_rows():
    """Three lines of words to a row. The marks are on the first and the last line of the second row."""
    rules, lines = (300, 420, 540, 660), [start + step for start in (315, 435, 555) for step in (0, 35, 70)]
    marks = (0.15, 435 / 1553, 0.5, 455 / 1553), (0.15, 505 / 1553, 0.5, 525 / 1553)
    crop = seams.crop(marks, seams.find(table(rules, lines)))
    assert crop.top == pytest.approx(420 / 1553, abs=0.0005) and crop.bottom == pytest.approx(542 / 1553, abs=0.0005)


def test_a_signature_between_two_lines_is_not_taken_for_a_table():
    """Its strokes cross every row of dots of the gap, but none of them runs straight down."""
    page = table((), (300, 335, 500, 535), uprights=())
    ImageDraw.Draw(page).line([(400 + 6 * step, 420 + (60 if step % 2 else -60)) for step in range(5)], fill=0, width=2)
    found = seams.find(page)
    assert {kind for y, kind in found.starts + found.ends if 357 / 1553 < y < 499 / 1553} == {seams.PLAIN}


def test_a_row_too_tall_to_show_is_cut_between_two_of_its_lines():
    rules, lines = (100, 1400), range(120, 1380, 35)
    crop = seams.crop(((0.15, 750 / 1553, 0.5, 770 / 1553),), seams.find(table(rules, lines)))
    assert 0.02 < 760 / 1553 - crop.top < 0.07 and 0.02 < crop.bottom - 760 / 1553 < 0.06


@pytest.mark.parametrize(("index", "mark", "head"), [(1, (0.5676, 0.3778, 0.6591, 0.3943), 0.3264),
                                                     (0, (0.1269, 0.2062, 0.8711, 0.2256), 0.1545)], ids=["760", "759"])
def test_the_head_of_a_price_table_is_shown_whole(index, mark, head):
    """Unit and Cost sit on two lines of one green row. On page 759 the letters of a title almost touch it."""
    found = seams.find(documents.page_image(FIXTURES / "price_pages.pdf", index, seams.WORK))
    assert seams.crop((mark,), found).top == pytest.approx(head, abs=0.002)


@pytest.mark.parametrize(("index", "heads"), [(0, [(0.1545, 0.2015), (0.4765, 0.5035), (0.8242, 0.848)]),
                                              (1, [(0.3265, 0.3735), (0.8094, 0.839)]), (2, [])], ids=["759", "760", "761"])
def test_the_column_names_of_every_price_table_are_found(index, heads):
    """Page 760 starts with the end of a table and page 761 goes on with one, so neither has names at its top."""
    found = seams.find(documents.page_image(FIXTURES / "price_pages.pdf", index, seams.WORK)).heads
    assert [head[:2] for head in found] == [pytest.approx(head, abs=0.002) for head in heads]


def shaded(rows, color, *, rules=(300, 420, 540, 660)):
    """The same table with a ground of its own under some rows, counted from the top."""
    page = table(rules, [start + 40 for start in rules[:-1]]).convert("RGB")
    ground = Image.new("RGB", page.size, "white")
    for row in rows:
        ImageDraw.Draw(ground).rectangle((150, rules[row], 1050, rules[row + 1]), fill=color)
    return ImageChops.darker(page, ground)


def test_a_table_that_shades_every_other_row_has_no_column_names_at_its_top():
    assert seams.find(shaded((0, 2), "#dde5ee")).heads == ()
    assert len(seams.find(shaded((0,), "#dde5ee")).heads) == 1


def open_table(names, rows, rule=330):
    """A price list without boxes: words in three columns, and one rule under the names."""
    page = Image.new("L", (1200, 1553), 255)
    draw = ImageDraw.Draw(page)
    draw.rectangle((150, rule, 1050, rule + 1), fill=0)
    for y, columns in [(rule - 25, names), *((rule + 15 + 35 * n, columns) for n, columns in enumerate(rows))]:
        for left, right in columns:
            for x in range(left, right, 12):
                draw.rectangle((x, y, x + 5, y + 20), fill=0)
    return page


CELLS, PROSE = ((160, 600), (700, 820), (920, 1040)), ((160, 1040),)


def test_names_over_a_single_rule_belong_to_the_rows_below_it():
    [(top, bottom, end)] = seams.find(open_table(CELLS, [CELLS, CELLS, CELLS, PROSE, CELLS])).heads
    assert top < 305 / 1553 and bottom == pytest.approx(332 / 1553, abs=0.001)
    assert end == pytest.approx((330 + 15 + 70 + 21) / 1553, abs=0.002)  # the running words after it are no part of the list


@pytest.mark.parametrize(("names", "row"), [(CELLS, PROSE), (PROSE, CELLS)], ids=["letterhead", "underlined title"])
def test_a_rule_without_columns_on_both_sides_names_nothing(names, row):
    assert seams.find(open_table(names, [row, row])).heads == ()


def test_the_last_line_of_a_row_is_not_taken_for_the_name_of_the_next_one():
    page = open_table(CELLS, [CELLS, CELLS])
    draw = ImageDraw.Draw(page)
    for y in (200, 480):
        draw.rectangle((150, y, 1050, y + 1), fill=0)
    for x in (150, 650, 870, 1050):
        draw.rectangle((x, 200, x + 1, 480), fill=0)
    assert seams.find(page).heads == ()


TABLE = seams.Seams(starts=((0.1, seams.RULE), (0.3, seams.RULE), (0.5, seams.RULE)),
                    ends=((0.35, seams.RULE), (0.56, seams.RULE)), heads=((0.1, 0.14, 0.6),))


def test_a_row_far_below_the_column_names_still_knows_where_they_are():
    crop = seams.crop(((0.1, 0.52, 0.5, 0.54),), TABLE)
    assert (crop.top, crop.head) == (0.5, (0.1, 0.14))


def test_column_names_just_above_the_cut_out_are_shown_in_one_piece_with_it():
    near = replace(TABLE, starts=(*TABLE.starts, (0.15, seams.RULE)), ends=((0.2, seams.RULE),))
    assert seams.crop(((0.1, 0.16, 0.5, 0.18),), near).top == 0.1


def test_words_outside_a_table_have_no_column_names():
    assert seams.crop(((0.1, 0.7, 0.5, 0.72),), TABLE).head is None
    assert seams.crop(((0.1, 0.11, 0.5, 0.13),), TABLE).head is None


def test_a_row_of_a_table_is_whole_even_when_its_words_are_in_the_middle():
    """The row is far taller than the room that is left around other words."""
    rules, lines = (300, 800, 900), [*range(320, 780, 35), 840]
    crop = seams.crop(((0.15, 530 / 1553, 0.5, 550 / 1553),), seams.find(table(rules, lines)))
    assert crop.near_top == pytest.approx(300 / 1553, abs=0.001) and crop.near_bottom == pytest.approx(802 / 1553, abs=0.001)


def test_the_first_lines_of_a_list_are_shown_when_the_words_announce_it():
    page = table((), range(300, 900, 40), uprights=())
    words, found = ((0.15, 300 / 1553, 0.5, 320 / 1553),), seams.find(page)
    alone, listed = seams.crop(words, found), seams.crop(words, found, has_list=True)
    assert listed.near_bottom > alone.bottom and listed.bottom - alone.bottom > 60 / 1553
    assert listed.top == alone.top


def test_a_crop_is_never_taller_than_it_can_be_read(totals):
    crop = seams.crop(((0.1, 0.05, 0.5, 0.07), (0.1, 0.9, 0.5, 0.92)), totals)
    assert crop.bottom - crop.top <= seams.TALLEST


def test_without_seams_the_crop_leaves_plain_room_around_the_words():
    crop = seams.crop(((0.1, 0.5, 0.5, 0.52),), seams.Seams())
    assert crop.top == pytest.approx(0.455) and crop.bottom == pytest.approx(0.565)
    assert crop.near_top < 0.5 and crop.near_bottom > 0.52


def test_words_that_were_not_found_show_the_top_of_the_page(totals):
    crop = seams.crop((), totals)
    assert crop.top == 0 and crop.bottom <= seams.TALLEST


def test_seams_can_be_saved_and_read_back(totals):
    assert seams.Seams.from_json(totals.to_json()) == totals


def test_the_shape_of_the_page_is_kept():
    assert seams.find(Image.new("L", (300, 200), 255)).tall == 0.6667


def test_the_words_of_a_page_say_how_wide_a_cut_out_has_to_be():
    """Page numbers in the outer margin do not count."""
    page = Image.new("L", (300, 400), 255)
    words = [(0.09, 0.2, 0.1, 0.22), (0.85, 0.5, 0.89, 0.52), (0.02, 0.97, 0.05, 0.98)]
    assert seams.find(page, words).sides == (0.09, 0.89)
    assert seams.find(page).sides == seams.SIDES


def test_pages_cut_by_older_rules_are_looked_at_again():
    """The page still shows them as they are, but no PDF counts as drawn, so the next reading makes them new."""
    now = seams.Drawn({"contract": "abc"}, {"contract-761": seams.Seams()})
    assert seams.Drawn.from_json(now.to_json()) == now
    old = seams.Drawn.from_json({name: value for name, value in now.to_json().items() if name != "rules"})
    assert (old.files, list(old.pages)) == ({}, ["contract-761"])
