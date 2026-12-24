"""Pictures of the cited pages are drawn once, and again when their PDF is replaced."""
import shutil
from pathlib import Path

import pytest

from request_to_launch import models as m
from request_to_launch import pictures
from request_to_launch.scans import Cell, Line, Scans
from request_to_launch.store import DealFolder

FIXTURES = Path(__file__).parent / "fixtures"
DEAL = m.Deal(id="d", title="t", customer="c", vendor="v", value="1", source_url="https://example.gov",
              documents=(m.Document("contract", "Contract", "contract.pdf", 759),))
PAGE = [("contract", 759)]


@pytest.fixture
def folder(tmp_path):
    shutil.copy(FIXTURES / "price_pages.pdf", tmp_path / "contract.pdf")
    return DealFolder(tmp_path)


def test_every_cited_page_gets_a_picture_and_its_seams(folder):
    pictures.draw(folder, DEAL, PAGE)
    assert folder.picture("contract", 759).exists()
    assert folder.drawn().pages["contract-759"].starts


def test_a_page_is_not_drawn_twice(folder):
    pictures.draw(folder, DEAL, PAGE)
    folder.picture("contract", 759).write_bytes(b"kept")
    pictures.draw(folder, DEAL, PAGE)
    assert folder.picture("contract", 759).read_bytes() == b"kept"


def test_a_replaced_pdf_is_drawn_again(folder):
    pictures.draw(folder, DEAL, PAGE)
    before = folder.picture("contract", 759).read_bytes(), folder.drawn()
    shutil.copy(FIXTURES / "tall_letters.pdf", folder.path / "contract.pdf")
    pictures.draw(folder, DEAL, PAGE)
    assert folder.picture("contract", 759).read_bytes() != before[0]
    assert folder.drawn() != before[1]


def test_any_page_can_be_drawn_for_reading(folder):
    assert pictures.sheet(folder, DEAL, "contract", 761)[:4] == b"RIFF"
    assert "Year 2 Total" in pictures.words(folder, DEAL, "contract", 761)


@pytest.mark.parametrize("page", [758, 762])
def test_a_page_outside_the_document_is_a_clear_error(folder, page):
    with pytest.raises(pictures.PageMissing):
        pictures.sheet(folder, DEAL, "contract", page)


def test_a_page_is_cut_anew_when_other_words_were_copied_from_it(folder):
    pictures.draw(folder, DEAL, PAGE)
    before = folder.drawn().pages["contract-759"]
    folder.save_scans(Scans({"contract-759": (Line(0.5, 0.52, (Cell("Signed", 0.01, 0.99),)),)}))
    pictures.draw(folder, DEAL, PAGE)
    assert folder.drawn().pages["contract-759"].sides != before.sides
