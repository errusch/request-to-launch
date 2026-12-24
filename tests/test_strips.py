"""Bands cut from the pages. The places come from page 761, the yearly totals."""
import pytest

from request_to_launch import models as m
from request_to_launch import strips
from request_to_launch.scans import Cell, Line, quote_boxes
from request_to_launch.seams import TALLEST, Seams


def totals_row(top, amount):
    return m.Source("contract", 761, f"Support and Maintenance ${amount}",
                    ((0.12, top, 0.42, top + 0.02), (0.67, top, 0.78, top + 0.02)))


INCLUDED = m.Source("contract", 759, "Annual Support Package", ((0.12, 0.85, 0.59, 0.87),))
YEAR_2, YEAR_3 = totals_row(0.25, "6,798.00"), totals_row(0.37, "7,001.94")


def test_a_strip_shows_the_quote_with_room_around_it():
    [strip] = strips.cut([YEAR_2])
    assert (strip["doc"], strip["page"], strip["found"]) == ("contract", 761, True)
    assert 0 <= strip["top"] < strip["near"][0] < 0.25 and 0.27 < strip["near"][1] < strip["bottom"] <= 1
    assert strip["marks"] == [list(box) for box in YEAR_2.boxes]


def test_quotes_on_the_same_part_of_one_page_share_a_strip():
    first, second = strips.cut([INCLUDED, YEAR_2, YEAR_3])
    assert [first["page"], second["page"]] == [759, 761]
    assert len(second["marks"]) == 4
    assert second["quote"] == f"{YEAR_2.quote} / {YEAR_3.quote}"


def test_the_same_quote_is_cut_once():
    assert len(strips.cut([YEAR_2, YEAR_2])[0]["marks"]) == 2


@pytest.mark.parametrize("tops", [(0.1, 0.6), (0.1, 0.25, 0.4, 0.55)])
def test_a_strip_never_grows_too_tall_to_read(tops):
    found = strips.cut([totals_row(top, "1.00") for top in tops])
    assert len(found) > 1
    assert all(strip["bottom"] - strip["top"] <= TALLEST for strip in found)


def test_an_edge_of_the_page_picture_is_used_when_there_is_one():
    seams = {"contract-761": Seams(starts=((0.2, True), (0.24, False)), ends=((0.28, False), (0.3, True)))}
    [strip] = strips.cut([YEAR_2], seams)
    assert (strip["top"], strip["bottom"], strip["near"]) == (0.2, 0.3, [0.24, 0.28])


def test_the_amounts_of_a_sum_are_pointed_out():
    amounts = [m.Source("contract", 761, "6798.00", ((0.67, 0.25, 0.78, 0.27),)),
               m.Source("contract", 760, "6798.00", ((0.5, 0.25, 0.6, 0.27),))]
    assert strips.cut([YEAR_2, INCLUDED], amounts=amounts)[0]["money"] == [[0.67, 0.25, 0.78, 0.27]]
    assert strips.cut([YEAR_2, INCLUDED], amounts=amounts)[1]["money"] == []


def test_an_amount_in_the_next_row_is_brought_into_the_picture():
    near = m.Source("contract", 761, "1220.00", ((0.67, 0.29, 0.78, 0.31),))
    far = m.Source("contract", 761, "1220.00", ((0.67, 0.8, 0.78, 0.82),))
    [strip] = strips.cut([YEAR_2], amounts=[near, far])
    assert strip["money"] == [[0.67, 0.29, 0.78, 0.31]]
    assert strip["near"][1] > 0.31


def test_a_quote_whose_place_was_not_found_still_shows_its_page():
    [strip] = strips.cut([m.Source("contract", 720, "Some words")])
    assert (strip["marks"], strip["quote"], strip["found"]) == ([], "Some words", False)
    assert (strip["top"], strip["bottom"]) == (0.0, TALLEST)


def test_a_band_knows_the_shape_of_its_page():
    wide = {"contract-761": Seams(tall=0.7727)}
    assert [strips.cut([YEAR_2], seams)[0]["tall"] for seams in (wide, {})] == [0.7727, 1.2942]


def test_a_band_knows_how_far_the_words_of_its_page_reach():
    [strip] = strips.cut([YEAR_2], {"contract-761": Seams(sides=(0.087, 0.93))})
    assert strip["sides"] == [0.087, 0.93]


def test_a_row_of_a_price_table_says_where_its_column_names_are():
    seams = {"contract-761": Seams(heads=((0.1, 0.14, 0.3),))}
    assert [strip["head"] for strip in strips.cut([YEAR_2, INCLUDED], seams)] == [[0.1, 0.14], None]


def test_every_quote_of_a_strip_can_be_typed_out_on_its_own():
    assert strips.cut([YEAR_2, YEAR_3])[0]["quotes"] == [YEAR_2.quote, YEAR_3.quote]


@pytest.mark.parametrize(("quote", "bottom"), [("The following is covered:", 0.36), ("Nothing follows.", 0.3)])
def test_a_quote_that_ends_with_a_colon_brings_the_start_of_its_list(quote, bottom):
    seams = {"contract-761": Seams(starts=((0.2, 0),), ends=((0.3, 0), (0.36, 0)))}
    [strip] = strips.cut([m.Source("contract", 761, quote, ((0.12, 0.25, 0.42, 0.27),))], seams)
    assert strip["bottom"] == bottom


def test_only_quotes_marked_by_copied_words_count_as_read_from_a_picture():
    lines = (Line(0.6, 0.62, (Cell("Years 2 and 3", 0.1, 0.4), Cell("$6,798.00", 0.7, 0.8))),)
    from_picture = m.Source("contract", 761, "Years 2 and 3", quote_boxes(lines, "Years 2 and 3"))
    copied = {"contract-761": lines}
    assert [strip["copied"] for strip in strips.cut([YEAR_2, from_picture], copied=copied)] == [False, True]
    assert [strip["copied"] for strip in strips.cut([YEAR_2, from_picture])] == [False, False]
