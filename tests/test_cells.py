"""Quotes from a table keep their cells apart. Running words stay as they are."""

from pathlib import Path

import pytest

from request_to_launch import cells
from request_to_launch import documents as docs

PRICES = Path(__file__).parent / "fixtures" / "price_pages.pdf"  # pages 759 to 761 of the Cooper City contract


def rows_on(index, quote):
    return cells.rows(quote, docs.quote_spots(PRICES, index, quote))


def spots(*letters):
    """Boxes for letters given as (left, top). Every letter is 0.01 wide and 0.01 high."""
    return [(left, top, left + 0.01, top + 0.01) for left, top in letters]


@pytest.mark.parametrize(("index", "quote", "expected"), [
    (0, "Data Migration $ 150.00 40 $6,000.00", [["Data Migration", "$ 150.00", "40", "$6,000.00"]]),
    (2, "Support and Maintenance $6,798.00 Year 2 Total $23,344.95",
     [["Support and Maintenance", "$6,798.00"], ["Year 2 Total", "$23,344.95"]]),
])
def test_a_quoted_row_of_a_table_comes_apart_into_its_cells(index, quote, expected):
    assert [list(row) for row in rows_on(index, quote)] == expected


def test_words_that_go_on_below_in_the_same_cell_stay_together():
    row = "Annual Maintenance Fee $included in per user license - $ included in per user license"
    assert rows_on(0, row) == (
        ("Annual Maintenance Fee", "$included in per user license", "-", "$ included in per user license"),)


def test_an_amount_close_to_the_words_before_it_is_a_cell_of_its_own():
    row = ("Technical Support (Per Hour) $ included in per user license included in per user license "
           "$ included in per user license")
    assert rows_on(0, row) == (("Technical Support (Per Hour)", "$ included in per user license",
                                "included in per user license", "$ included in per user license"),)


def test_running_words_have_no_cells():
    down_two_lines = spots(*((0.5 + n / 100, 0.1) for n in range(4)), *((0.1 + n / 100, 0.12) for n in range(4)))
    assert cells.rows("late work", down_two_lines) == ()
    assert cells.rows("late work", ()) == ()


def test_the_number_of_a_clause_is_not_a_cell():
    after_a_gap = spots((0.1, 0.1), (0.11, 0.1), (0.12, 0.1), (0.2, 0.1), (0.21, 0.1))
    assert cells.rows("1.2 On", after_a_gap) == ()


def test_a_quote_with_letters_that_count_twice_is_left_as_it_is():
    assert cells.rows("two", spots((0.1, 0.1), (0.5, 0.1))) == ()
