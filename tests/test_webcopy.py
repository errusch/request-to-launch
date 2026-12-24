"""The copy for a web address holds the page, its data and the documents, but no decision and nothing about this computer."""
import json
import shutil
from pathlib import Path

import pytest

from request_to_launch import webcopy
from request_to_launch.models import replace
from request_to_launch.store import DealFolder

from .small_launch import LAUNCH
from .test_pictures import DEAL, FIXTURES
from .test_plan import decided, findings, problem, requirement


@pytest.fixture
def folder(tmp_path):
    kept = DealFolder(tmp_path / "deal")
    kept.path.mkdir()
    shutil.copy(FIXTURES / "price_pages.pdf", kept.path / "contract.pdf")
    (kept.path / "deal.json").write_text(json.dumps(DEAL.to_json()))
    kept.save_findings(replace(findings([requirement()], [problem()]), run={"pages": {"contract": 3}}))
    kept.save_decisions(decided(R01="approve", P01="ask"))
    return kept


@pytest.fixture
def copy(folder, tmp_path):
    out = tmp_path / "site"
    assert webcopy.write(folder, out) == 3
    return out


def test_a_copy_holds_every_page_of_the_papers_and_its_words(copy):
    assert sorted(path.name for path in (copy / "pages").iterdir()) == [f"contract-{n}.webp" for n in (759, 760, 761)]
    assert "Year 2 Total" in json.loads((copy / "words" / "contract-761").read_text())["text"]


def test_a_web_server_may_read_every_file_of_a_copy(copy):
    closed = [str(path) for path in copy.rglob("*") if path.is_file() and path.stat().st_mode & 0o044 != 0o044]
    assert closed == []


def test_a_copy_opens_as_a_copy(copy):
    assert json.loads((copy / "api" / "deal").read_text())["is_copy"] is True
    assert (copy / "index.html").exists() and (copy / "app.js").exists() and (copy / "fonts").is_dir()


def test_a_copy_starts_without_the_decisions_made_here(copy):
    shown = json.loads((copy / "api" / "deal").read_text())
    assert [item["decision"] for item in (*shown["rows"], *shown["problems"])] == [None, None]


def test_a_copy_says_nothing_about_this_computer(copy, folder):
    written = "".join(path.read_text() for path in copy.rglob("*") if path.is_file() and path.suffix in ("", ".html", ".js"))
    assert str(folder.path) not in written and str(Path.home()) not in written


def deal_in(copy):
    return json.loads((copy / "api" / "deal").read_text())


@pytest.fixture
def launched(folder):
    """The same folder with a launch that is over, and one decision somebody made here since."""
    for name, record in (("findings", LAUNCH.findings), ("history", LAUNCH.history)):
        (folder.path / f"{name}.json").write_text(json.dumps(record.to_json()))
    return folder


def test_a_copy_takes_the_launch_record_along(copy, launched):
    assert not (copy / "api" / "launch").exists()
    assert deal_in(copy)["record"] is None and "made" not in deal_in(copy)
    webcopy.write(launched, copy)
    assert len(json.loads((copy / "api" / "launch").read_text())["weeks"]) == 5
    assert deal_in(copy)["record"]["live"] == "September 30, 2025"


def test_a_copy_of_a_finished_launch_brings_the_decisions_of_its_record(copy, launched):
    """The page starts from them. The rows themselves stay undecided, so a visitor can also start from the beginning."""
    webcopy.write(launched, copy)
    shown = deal_in(copy)
    assert [item["decision"] for item in (*shown["rows"], *shown["problems"])] == [None] * 5
    made = shown["made"]
    assert {name: choice["by"] for name, choice in made["decisions"].items()} == dict.fromkeys(
        ("R01", "R02", "R03", "P01", "P02"), "Business analyst")
    assert made["rows"]["R02"]["passed"] == "September 23, 2025" and made["rows"]["R02"]["due"]["over"] is False
    assert made["rows"]["R02"]["starts"] == "Sep 15, 2025."
    assert made["events"]["go_live"] == "2025-09-30"


def test_a_copy_can_be_written_again(copy, folder):
    assert webcopy.write(folder, copy) == 3
