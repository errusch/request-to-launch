"""The price pages of a public contract (packet pages 759 to 761) are the fixture."""
import io
from pathlib import Path

import pypdfium2 as pdfium
import pytest
from PIL import Image

from request_to_launch import documents as docs

PRICES = Path(__file__).parent / "fixtures" / "price_pages.pdf"


@pytest.fixture(scope="module")
def pages():
    return docs.read_pdf(PRICES, first_page=759)


def test_pages_keep_the_printed_page_numbers(pages):
    assert sorted(pages) == [759, 760, 761]


def test_a_price_stays_on_the_same_line_as_its_label(pages):
    assert "Support and Maintenance $6,798.00" in pages[761]


@pytest.mark.parametrize(
    "quote",
    [
        "Support and Maintenance $6,798.00",
        "Support  and\nMaintenance $6,798.00",
        "Year 3 Total $24,045.30",
    ],
)
def test_finds_a_quote_whatever_the_line_breaks(pages, quote):
    assert docs.has_quote(pages[761], quote)


def test_curly_quotes_and_long_dashes_match_plain_ones():
    assert docs.has_quote("The \u201cBase\u201d fee \u2013 paid yearly", 'The "Base" fee - paid yearly')


@pytest.mark.parametrize("quote", ["Support and Maintenance $6,789.00", "", "   ", "support team on site"])
def test_rejects_words_that_are_not_on_the_page(pages, quote):
    assert not docs.has_quote(pages[761], quote)


def test_boxes_cover_the_quoted_line_and_nothing_else():
    boxes = docs.quote_boxes(PRICES, 2, "Support and Maintenance $6,798.00")
    assert boxes
    x0 = min(b[0] for b in boxes)
    x1 = max(b[2] for b in boxes)
    assert 0.10 < x0 < 0.15 and 0.72 < x1 < 0.82
    assert all(0.24 < b[1] < b[3] < 0.28 for b in boxes)


def test_boxes_for_a_quote_over_several_lines_make_one_box_per_line():
    boxes = docs.quote_boxes(PRICES, 0, "Annual Maintenance Fee $included in per user license")
    assert len(boxes) >= 2
    assert all(0 <= v <= 1 for box in boxes for v in box)


def test_no_boxes_when_the_quote_is_missing():
    assert docs.quote_boxes(PRICES, 2, "Free support for ten years") == ()


def test_render_writes_a_picture_of_the_page(tmp_path):
    out = docs.render_page(PRICES, 2, tmp_path / "p761.webp", width=800)
    assert out.exists() and out.stat().st_size > 5_000


def test_a_page_outside_the_file_is_a_clear_error():
    with pytest.raises(docs.DocumentError, match="page 10 is not in it"):
        docs.quote_boxes(PRICES, 9, "anything")


def test_a_missing_file_is_a_clear_error(tmp_path):
    with pytest.raises(docs.DocumentError, match="nope.pdf"):
        docs.read_pdf(tmp_path / "nope.pdf", first_page=1)


def test_join_pages_marks_every_page(pages):
    text = docs.join_pages(pages)
    assert text.startswith("--- page 759\n") and "\n--- page 761\n" in text
    assert docs.split_pages(text)[761].strip() == pages[761].strip()


# One page of the proposal uses a font that reports every letter five times too tall.
TALL = Path(__file__).parent / "fixtures" / "tall_letters.pdf"


def test_a_mark_is_one_line_high_when_the_font_says_its_letters_are_huge():
    [seventh] = docs.quote_boxes(TALL, 0, "We have included optional pricing for Forms Portal in the price table.")
    [eighth] = docs.quote_boxes(TALL, 0, "We have included the cost for 1-3 years.")
    assert seventh[3] - seventh[1] < 0.02
    assert seventh[3] <= eighth[1] + 0.002


def test_a_quote_with_a_word_broken_at_the_end_of_a_line_is_marked():
    quote = ("8 Participant (Read-Only) Users, eight (8) Laserfiche Participant (Read-Only Users), "
             "Public Portal (Up to 1,000)")
    assert len(docs.quote_boxes(TALL, 0, quote)) == 2


def test_finds_every_place_an_amount_is_printed():
    [charged] = docs.amount_boxes(PRICES, 2, "6798.00")
    assert 0.67 < charged[0] < charged[2] < 0.8 and 0.24 < charged[1] < charged[3] < 0.28
    assert len(docs.amount_boxes(PRICES, 1, "1800.00")) == 2


@pytest.mark.parametrize("amount", ["798.00", "6798.0", "99.00"])
def test_part_of_a_longer_number_is_not_the_amount(amount):
    assert docs.amount_boxes(PRICES, 2, amount) == ()


# Small pictures


def sheet_with(path, *pages):
    """A PDF with a page for each list of gray pictures, given by their left, top, right and bottom."""
    pdf = pdfium.PdfDocument.new()
    jpeg = io.BytesIO()
    Image.new("RGB", (40, 40), "gray").save(jpeg, "JPEG")
    for boxes in pages:
        page = pdf.new_page(1000, 1000)
        for left, top, right, bottom in boxes:
            picture = pdfium.PdfImage.new(pdf)
            picture.load_jpeg(jpeg)
            picture.set_matrix(pdfium.PdfMatrix().scale((right - left) * 1000, (bottom - top) * 1000)
                               .translate(left * 1000, (1 - bottom) * 1000))
            page.insert_obj(picture)
        page.gen_content()
    pdf.save(str(path))
    return path


def test_a_small_picture_counts_when_it_is_on_one_page_only(tmp_path):
    header, moved, cell = (0.1, 0.02, 0.3, 0.06), (0.104, 0.022, 0.303, 0.061), (0.1, 0.5, 0.3, 0.52)
    found = docs.small_pictures(sheet_with(tmp_path / "a.pdf", [header, cell], [moved]))
    assert set(found) == {0}
    assert found[0] == (pytest.approx(cell, abs=0.002),)


def test_specks_lines_and_large_pictures_are_not_small_pictures(tmp_path):
    speck, rule, large = (0.1, 0.5, 0.12, 0.52), (0.1, 0.6, 0.9, 0.603), (0.1, 0.1, 0.6, 0.4)
    assert docs.small_pictures(sheet_with(tmp_path / "a.pdf", [speck, rule, large])) == {}


def test_a_quote_mark_beside_a_picture_of_words_counts(tmp_path):
    mark, words = (0.1, 0.5, 0.11, 0.51), (0.12, 0.498, 0.3, 0.512)
    assert len(docs.small_pictures(sheet_with(tmp_path / "a.pdf", [mark, words]))[0]) == 2


def test_a_picture_behind_words_that_can_be_read_is_not_a_small_picture():
    assert docs.small_pictures(PRICES) == {}
