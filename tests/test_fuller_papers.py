"""The parts that make the papers of a launch complete: a test case, help, safety, news and what is still open."""

import pytest

from request_to_launch import groundwork as g
from request_to_launch import history as h
from request_to_launch.contradictions import contradictions
from request_to_launch.models import replace
from request_to_launch.reports import cutover, data, design, results, schedule

from .small_launch import HISTORY, changed
from .test_reports import F, rows

CASE = h.Case("Finance", "The test user took an invoice from last year.", (
    h.CaseStep("Scan", "Scan the invoice.", "Every page can be read."),
    h.CaseStep("Search", "Search for its number.", "The invoice comes up.")))
TEST = h.Acceptance("R02", "2025-09-25", "2025-09-26", "2025-10-01", ("Scan", "Search"), ("Clerk", "Finance"),
                    (h.Miss("Finance", "Search", "D01"),), "Everybody had an introduction on September 22.", CASE)
WAYS = (h.Way("Open on time", "Some records would be wrong."), h.Way("Load the files again", "It takes a week.", True))
SAFETY = (g.Setting("Backup", "Once a day.", ("R02",)),)
FULL = replace(
    HISTORY, acceptance=TEST,
    start=replace(HISTORY.start, news=(g.Routine("Every Friday", "The manager", "The status note"),)),
    design=replace(HISTORY.design, safety=SAFETY),
    cutover=replace(HISTORY.cutover, help="Questions go to the clerk first."),
    data_move=replace(HISTORY.data_move, left=("One file is damaged.",), ways=WAYS))
LAUNCH = changed(**{name: getattr(FULL, name) for name in ("acceptance", "start", "design", "cutover", "data_move")})


def test_the_fuller_parts_survive_the_file():
    assert h.History.from_json(FULL.to_json()) == FULL
    assert contradictions(LAUNCH) == []


def test_one_test_case_is_shown_step_by_step():
    text = results.write(LAUNCH)
    assert f"Everybody had an introduction on September 22. On Sep{F}25 people from each department" in text
    assert "The test user took an invoice from last year." in text
    assert rows(text, "One test case in full") == [
        ["1", "Scan", "Scan the invoice.", "Every page can be read.", "passed"],
        ["2", "Search", "Search for its number.", "The invoice comes up.",
         "failed, [D01](07-test-results.md#defects)", "passed"]]


@pytest.mark.parametrize(("case", "said"), [
    (replace(CASE, group="Clark"), "There is no group Clark"),
    (replace(CASE, steps=(h.CaseStep("Serach", "a", "b"),)), "There is no function Serach"),
])
def test_a_test_case_belongs_to_the_final_test(case, said):
    assert contradictions(changed(acceptance=replace(TEST, case=case))) == [said]


@pytest.mark.parametrize(("asides", "said"), [
    ((h.Aside("R02.3", "later", "x", "2025-10-01"),), "One check passed later, on Oct 1, 2025."),
    ((h.Aside("R02.1", "later", "x", "2025-10-01"), h.Aside("R02.3", "later", "x", "2025-10-02")),
     "2 checks passed later, the last one on Oct 2, 2025."),
    ((h.Aside("R02.3", "later", "x"),), "One check can only be run after the project."),
    ((h.Aside("R02.1", "later", "x", "2025-10-01"), h.Aside("R02.3", "later", "x")),
     "One check passed later, on Oct 1, 2025. One check can only be run after the project."),
])
def test_a_signature_says_which_checks_it_could_not_wait_for(asides, said):
    text = results.write(changed(aside=asides)).replace(F, " ")
    assert f"on Sep 23, 2025. {said} Proof:" in text


@pytest.mark.parametrize(("day", "said"), [
    ("2025-09-23", "R02.3 is set aside for later, but it had passed when R02 was signed off"),
    ("2025-10-13", "R02.3 passed after the project was closed"),
])
def test_a_check_for_later_passes_between_the_signature_and_the_end(day, said):
    assert contradictions(changed(aside=(h.Aside("R02.3", "later", "x", day),))) == [said]


def test_the_data_page_says_what_is_still_open():
    assert "## What is still open\n\n- One file is damaged.\n" in data.write(LAUNCH)
    assert "still open" not in data.write(changed())


def test_the_data_page_shows_the_ways_to_go_on():
    text = data.write(LAUNCH)
    assert rows(text, "The ways to go on after the first check") == [
        ["Open on time", "Some records would be wrong."], ["**Load the files again**", "It takes a week."]]
    assert "The one in bold was chosen on" not in text, "nothing had to be paid for it, so no day is known"
    assert "ways to go on" not in data.write(changed())


def test_the_ways_to_go_on_name_the_day_of_the_decision():
    paid = replace(FULL.data_move, paid_by=HISTORY.changes[0].id)
    assert "The one in bold was chosen on" in data.write(changed(data_move=paid))


def test_the_cutover_page_shows_who_helps_and_how_often_people_asked():
    text = cutover.write(LAUNCH)
    assert "## Help after the go-live\n\nQuestions go to the clerk first." in text
    assert f"| Week ending | Oct{F}3 | Oct{F}10 |" in text
    assert rows(text, "Help after the go-live") == [["Questions", "4", "1"]]
    assert "Help after" not in cutover.write(changed())


def test_the_design_covers_sign_in_connections_and_safety():
    assert rows(design.write(LAUNCH), "Sign-in, connections and safety") == [
        ["Backup", "Once a day.", "[R02](07-test-results.md#r02-deliver-r02)"]]
    assert "safety" not in design.write(changed())
    odd = replace(HISTORY.design, safety=(g.Setting("Backup", "Once a day.", ("R09",)),))
    assert contradictions(changed(design=odd)) == ["There is no requirement R09"]


def test_the_plan_says_who_hears_from_the_project():
    assert rows(schedule.write(LAUNCH), "Who hears from the project") == [["Every Friday", "The manager", "The status note"]]
    assert "Who hears" not in schedule.write(changed())
