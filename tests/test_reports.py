"""The documents of a launch, from the traceability matrix to the closeout."""

import json
import logging
import re
from datetime import date
from pathlib import Path

import pytest

from request_to_launch import cli, reports
from request_to_launch import history as h
from request_to_launch.contradictions import contradictions
from request_to_launch.models import replace
from request_to_launch.reports import closeout, data, flow, issues, matrix, names, pages, results, schedule, status, timeline
from request_to_launch.reports.markdown import anchor, cell, day, folded, full_day, paper, table
from request_to_launch.store import DealFolder, StoreError

from .small_launch import DEAL, FINDINGS, HISTORY, LAUNCH, changed, job, with_idle_question

PROJECT = Path(__file__).parents[1]
EXAMPLE = DealFolder(PROJECT / "deals" / "cooper-city")
LINK = re.compile(r"\]\((?!https?:)([^)#]*)(#[^)]*)?\)")
F = "\u00a0"


def rows(text, heading=None):
    """The rows of the first table, or of the first one below a heading, each as a list of cells."""
    part = text if heading is None else text.split(f"## {heading}\n", 1)[1]
    block = part[part.index("| "):].split("\n\n", 1)[0].split("\n")
    return [[one.strip() for one in line.strip("| ").split(" | ")] for line in block if line.startswith("|")][2:]


def dead_links(texts):
    """Every link between the documents that leads nowhere."""
    papers = {name: {anchor(line.lstrip("# ")) for line in text.split("\n") if line.startswith("#")}
              for name, text in texts.items() if name.endswith(".md")}
    return [(name, target, part) for name in papers for target, part in LINK.findall(texts[name])
            if (target or name) not in texts or (part and part not in papers[target or name])]


# Markdown


def test_a_table_keeps_its_shape():
    assert table(("A", "B"), [("1|2", "x\ny")], right=(1,)) == "| A | B |\n| --- | ---: |\n| 1\\|2 | x y |"
    assert cell(None) == "None"


def test_dates_never_break_across_lines():
    assert (day("2026-01-20"), full_day("2026-01-20")) == (f"Jan{F}20", f"Jan{F}20,{F}2026")


def test_an_empty_part_leaves_no_gap():
    assert paper("Title", "One", "", "Two") == "# Title\n\nOne\n\nTwo\n"
    assert folded("Open", "x") == "<details>\n<summary>Open</summary>\n\nx\n\n</details>"


def test_a_heading_gets_the_address_github_gives_it():
    assert anchor("R01 Name the project's leads, soon") == "#r01-name-the-projects-leads-soon"


# Pages of the deal


def test_pages_in_a_row_are_named_by_the_first_and_the_last():
    assert pages.listed("contract", [759, 760, 761, 725, 726]) == (
        "[725][contract 725], [726][contract 726], [759][contract 759] to [761][contract 761]")
    assert pages.listed("contract", []) == "none"


def test_each_link_gets_its_address_once_at_the_end():
    text = pages.with_addresses(DEAL, "See [759][contract 759] and [759][contract 759].")
    assert text.count("[contract 759]: https://example.gov/packet.pdf#page=759\n") == 1
    assert pages.with_addresses(DEAL, "No links.") == "No links."


def test_a_background_paper_goes_by_its_own_name():
    source = replace(FINDINGS.problems[0].sources[0], doc="background", page=710)
    report = replace(DEAL.documents[0], role="background", label="City staff report", first_page=708)
    deal = replace(DEAL, documents=(*DEAL.documents, report))
    assert pages.named(deal, [source]) == "city staff report page [710][background 710]"


# The documents


def test_the_matrix_follows_a_requirement_from_its_page_to_the_day_it_passed():
    text = matrix.write(LAUNCH)
    assert rows(text, "Building the system") == [[
        "[R02](07-test-results.md#r02-deliver-r02)", "Deliver R02", "none", "none", "[759][contract 759]",
        "[P02](03-issue-and-decision-log.md#smaller-points)", "Vendor project manager", f"Sep{F}19",
        f"Sep{F}23, [D01](07-test-results.md#defects)"]]
    assert "The 3 requirements have 5 checks between them." in text
    assert "1 passed by their first due date and 2 later." in text


def test_a_question_shows_what_was_asked_what_came_back_and_how_late():
    text = issues.write(changed(replies=(replace(HISTORY.replies[0], effect="Both are in the plan."), HISTORY.replies[1])))
    assert rows(text, "Questions") == [["[P01](03-issue-and-decision-log.md#p01-p01-is-not-clear)", "P01 is not clear",
                                        "City project manager", f"Sep{F}8", f"Sep{F}10"]]
    assert ("Answer: Yes, both of them. (City project manager, September 10, 2025, needed by September 8, 2025, "
            "2 business days late)\n\nResult: Both are in the plan.") in text
    assert "1 answer came later than needed." in issues.outcome(LAUNCH)


def test_every_document_names_the_system_the_customer_and_the_months():
    assert names.header(LAUNCH) == "Document system for City, September 2025 to October 2025. Written for the tests."
    written = [text for name, text in reports.files(LAUNCH).items() if name.endswith(".md")]
    assert {text.splitlines()[2] for text in written} == {names.header(LAUNCH)}


def test_the_log_shows_what_changed_after_the_contract():
    asked = rows(issues.write(LAUNCH), "Changes after the contract was signed")
    assert asked == [["C01", f"Sep{F}19", "Vendor project manager", "Two more hours.",
                      f"Approved, City project manager, Sep{F}22", "The records matter.", "$300.00, Amendment 1"]]
    assert "## Changes" not in issues.write(changed(changes=()))


def test_a_question_nothing_waits_for_is_listed_without_a_date():
    text = issues.write(with_idle_question())
    assert rows(text, "Questions")[1][3:] == ["no date", f"Sep{F}17"]
    assert "Answer: Both. (City project manager, September 17, 2025)" in text


def test_the_plan_says_how_far_each_date_moved_and_why():
    text = schedule.write(LAUNCH)
    assert rows(text, "Dates")[3] == ["Go-live", f"Sep{F}26", f"Sep{F}30", "2 business days later", "A test failed."]
    assert rows(text, "Who does what")[0][-2:] == ["1", "2"]
    assert "## Risks" not in text


@pytest.mark.parametrize(("last", "said"), [("2025-09-26", "on time"), ("2025-09-29", "1 business day later"),
                                            ("2025-09-24", "2 business days earlier")])
def test_a_moved_date_is_counted_in_business_days(last, said):
    assert schedule.later(date(2025, 9, 26), date.fromisoformat(last)) == said


def test_the_data_page_counts_what_is_missing():
    text = data.write(LAUNCH)
    assert rows(text, "Records by department") == [["Clerk", "100", "5", "20", "10", "1", "10", "3", "1"],
                                                   ["All", "100", "5", "20", "10", "1", "10", "3", "1"]]
    assert "Cause: The export stopped.\n\nFix: It ran again." in text
    assert "## Scope" not in text and "Cost:" not in text


def test_the_data_page_names_its_scope_its_price_and_its_requirements():
    findings = replace(FINDINGS, requirements=tuple(replace(row, group="Data") for row in FINDINGS.requirements))
    stage, field = h.Stage("2025-09-15", "2025-09-15", "Load", "Done"), h.Field("Type", "Code", "Looked up.")
    move = replace(HISTORY.data_move, scope="Everything moves.", paid_by="C01", fields=(field,), stages=(stage,))
    text = data.write(replace(changed(data_move=move), findings=findings))
    assert text.index("Everything moves.") < text.index("Deliver R01")
    assert "Cost: $300.00. Two more hours. Amendment 1 was approved on September 22, 2025." in text
    assert (rows(text, "Loads and checks"), rows(text, "Data mapping")) == (
        [[f"Sep{F}15", "Load", "Done"]], [["Type", "Code", "Looked up."]])


def test_a_launch_without_a_data_move_has_no_page_for_it():
    without = changed(data_move=None)
    assert (data.write(without), data.outcome(without)) == ("", "")
    assert names.DATA not in reports.files(without)


def test_a_first_check_that_found_nothing_did_not_fail():
    assert "The first load left out 10." in data.outcome(LAUNCH)
    assert "first load" not in data.outcome(changed(defects=()))


def test_each_week_shows_the_numbers_of_its_friday():
    text = status.write(LAUNCH)
    assert rows(text, "The numbers")[1] == [f"Sep{F}19", "Late", "1", "2", "0", "1", f"Sep{F}30", "$0.00"]
    assert "Support got 1 question this week." in text


def test_a_week_lists_the_decisions_it_needs():
    need = h.Need("city", "Decide about the data.", "2025-09-22")
    weeks = (HISTORY.weeks[0], replace(HISTORY.weeks[1], needs=(need,)), *HISTORY.weeks[2:])
    assert ("Decisions needed:\n\n- City project manager, by September 22, 2025: Decide about the data."
            in status.write(changed(weeks=weeks)))


def test_the_results_show_every_try_and_what_was_never_run():
    text = results.write(LAUNCH)
    assert "3 passed the first time and 1 passed after a fix. 1 weren't needed" in text
    assert (f"| R02.2 | Passes when R02.2 works | contract page [759][contract 759] | Failed Sep{F}18, passed Sep{F}23, "
            "[D01](07-test-results.md#defects) |") in text
    assert "| Not needed. The city buys no scanner. |" in text
    assert rows(text, "Defects") == [["D01<br>[R02](07-test-results.md#r02-deliver-r02)", "High", "Files were missing.",
                                      "The export stopped.", "It ran again.", f"Sep{F}18", f"Sep{F}23"]]


def test_a_signature_names_the_role_as_a_sentence_would():
    text = results.write(LAUNCH)
    assert "Signed off by the city project manager on" in text
    assert "Signed off by the Vendor project manager on" in text  # nobody wrote down how to say it


def test_a_signature_can_carry_a_note():
    noted = changed(jobs=(replace(LAUNCH.jobs["R01"], note="Both sides signed the page that day."), *HISTORY.jobs[1:]))
    text = results.write(noted)
    assert f"on Sep{F}12,{F}2025. Both sides signed the page that day. Proof: " in text


def test_a_check_for_later_says_when_it_can_run():
    later = changed(aside=(h.Aside("R02.3", "later", "Only a year shows it."),))
    assert "| After the project. Only a year shows it. |" in results.write(later)
    done = changed(aside=(h.Aside("R02.3", "later", "Only the real start shows it.", "2025-10-01"),))
    assert f"| Passed Oct{F}1. Only the real start shows it. |" in results.write(done)


def test_the_final_test_is_a_grid_of_departments_and_functions():
    test = h.Acceptance("R02", "2025-09-25", "2025-09-26", "2025-10-01", ("Scan", "Search"), ("Clerk", "Finance"),
                        (h.Miss("Finance", "Search", "D01"),))
    found = rows(results.write(changed(acceptance=test)), "Final test by the departments (UAT)")
    assert found == [["Clerk", "passed", "passed"],
                     ["Finance", "passed", f"failed, [D01](07-test-results.md#defects), passed Sep{F}26"]]


def test_the_closeout_adds_up_what_was_planned_agreed_and_paid():
    text = closeout.write(LAUNCH)
    amounts = [row[1] for row in rows(text, "First-year cost")]
    assert amounts == ["$1,500.00", "$1,000.00", "$300.00", "$1,300.00", "$1,300.00"]
    assert rows(text, "Invoices")[0][1:3] == ["Work<br>Data", "$1,300.00"]
    assert ("All 3 requirements passed. The city project manager signed off the last one, "
            "[R03](07-test-results.md#r03-deliver-r03), on September 29, 2025.") in text


def test_a_charge_by_the_hour_shows_the_hours():
    bill = h.Invoice("2025-09-30", "2025-10-08", (h.Charge("Work", "10", "100.00", "hours"),))
    assert "Work, 10 hours at $100.00" in closeout.write(changed(invoices=(bill,)))


def test_the_weekly_notes_count_no_invoices_when_nobody_kept_them():
    assert "| Invoiced |" in status.write(LAUNCH)
    assert "Invoiced" not in status.write(changed(price=None, budget=None, invoices=(), changes=()))


def test_a_price_without_invoices_says_nothing_about_payments():
    text = closeout.write(changed(invoices=()))
    assert "Agreed in the end" in text
    assert "Invoiced and paid" not in text


def test_a_launch_without_prices_says_nothing_about_cost():
    text = closeout.write(changed(price=None, budget=None, invoices=(), changes=()))
    assert "## First-year cost" not in text and "## Invoices" not in text


def test_the_closeout_lists_what_carries_on_by_date():
    rest = (h.CarryOn("Second", "city", "2026-03-01"), h.CarryOn("First", "vendor", "2026-01-15"))
    text = closeout.write(changed(carry_on=rest, lessons=(h.Lesson("It ran late.", "Ask first."),)))
    assert [row[0] for row in rows(text, "Open items after closeout")] == ["First", "Second"]
    assert rows(text, "Lessons learned") == [["It ran late.", "Ask first."]]


# The whole folder


def test_the_folder_starts_with_a_page_that_names_every_document():
    texts = reports.files(LAUNCH)
    assert list(texts) == ["README.md", *reports.DOCUMENTS, *timeline.files(LAUNCH), *flow.files(LAUNCH)]
    front = texts["README.md"]
    assert HISTORY.about in front and all(f"]({name})" in front for name in reports.DOCUMENTS)


def test_every_document_says_where_its_data_comes_from():
    short = {flow.WIDE_FILE, flow.PHONE_FILE}  # the map of the process has only the label
    for name, text in reports.files(LAUNCH).items():
        assert (HISTORY.label if name in short else HISTORY.about) in text


def test_no_link_between_the_documents_is_dead():
    assert dead_links(reports.files(LAUNCH)) == []


def test_nothing_is_written_while_the_history_contradicts_itself(tmp_path):
    early = changed(jobs=job("R01", began="2025-10-30"))
    with pytest.raises(reports.ReportError, match="cannot be true"):
        reports.write(early, tmp_path / "launch")
    assert not (tmp_path / "launch").exists()


# The command


@pytest.fixture
def folder(tmp_path):
    made = DealFolder(tmp_path / "deal")
    made.path.mkdir()
    (made.path / "deal.json").write_text(json.dumps(DEAL.to_json()))
    made.save_findings(FINDINGS)
    (made.path / "history.json").write_text(json.dumps(HISTORY.to_json()))
    return made


def test_the_report_command_writes_the_folder(folder, tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="launch")
    assert cli.main(["report", str(folder.path), str(tmp_path / "launch")]) == 0
    assert (tmp_path / "launch" / "README.md").read_text() == reports.files(LAUNCH)["README.md"]
    assert caplog.messages == [f"15 files are in {tmp_path / 'launch'}. Start with README.md."]


def test_a_deal_without_a_history_gets_a_plain_message(folder, tmp_path, caplog):
    (folder.path / "history.json").unlink()
    assert folder.history() is None
    assert cli.main(["report", str(folder.path), str(tmp_path / "launch")]) == 1
    assert caplog.messages[-1] == (f"Stopped: history.json is missing in {folder.path}. It holds the owners, dates, answers "
                                   "and test results")


def test_a_broken_history_names_its_file(folder):
    (folder.path / "history.json").write_text('{"about": 5}')
    with pytest.raises(StoreError, match=r"^history\.json: "):
        folder.history()


# The example


def test_the_history_of_the_example_holds_together():
    assert not contradictions(reports.launch_of(EXAMPLE))


def test_the_example_has_no_dead_links():
    assert dead_links(reports.files(reports.launch_of(EXAMPLE))) == []


def test_the_launch_folder_of_the_project_is_up_to_date():
    kept = {path.name: path.read_text() for path in (PROJECT / "launch").iterdir()}
    assert kept == reports.files(reports.launch_of(EXAMPLE)), "Run: launch report deals/cooper-city launch"
