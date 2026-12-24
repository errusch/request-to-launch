"""The sentences about due dates and plan dates, as the page shows them."""

import pytest

from request_to_launch import models as m
from request_to_launch import view, wording
from tests.test_view import DEAL, FINDINGS, TODAY, row

TEN_DAYS = m.Source("contract", 716, "no later than ten (10) days prior to the start of work")
BEFORE_WORK = {"kind": "from_event", "event": "work_start", "days": -10, "source": TEN_DAYS}
NO_DATE = "The documents give no date."


@pytest.mark.parametrize(("due", "events", "said"), [
    ({"kind": "none"}, {}, f"Before work starts. {NO_DATE}"),
    ({"kind": "none", "text": "No date given"}, {}, f"Before work starts. {NO_DATE}"),
    ({"kind": "none", "text": "No date given; billing period not stated"}, {},
     f"Before work starts. {NO_DATE} Billing period not stated."),
    ({"kind": "none", "text": "No date given for the answer. A bond may be due."}, {},
     f"Before work starts. {NO_DATE} A bond may be due."),
    ({"kind": "none"}, {"work_start": "2027-01-25"}, f"Before work starts, Jan 25, 2027 in our plan. {NO_DATE}"),
    ({**BEFORE_WORK, "text": "Ten days before work"}, {},
     "Before work starts. Ten days before work. See contract page 716."),
    ({**BEFORE_WORK, "text": "Ten (10) days prior to the start of work"}, {},
     'Before work starts. The documents say: "Ten (10) days prior to the start of work". See contract page 716.'),
    ({**BEFORE_WORK, "text": "Ten days before work"}, {"work_start": "2027-01-25"},
     "Before work starts, Jan 15, 2027. Ten days before work. See contract page 716. Counted from our plan date."),
    ({**BEFORE_WORK, "text": "Before work starts. The request agrees."}, {},
     "Before work starts. The request agrees. See contract page 716."),
    ({"kind": "from_event", "event": "kickoff", "days": 5}, {},
     "Before work starts. 5 days after kickoff. That date is not set yet."),
    ({"kind": "planned", "date": "2027-01-20"}, {},
     "Before work starts, Jan 20, 2027. Our plan date, set on the approval page."),
    ({"kind": "stated", "date": "2027-01-20", "source": TEN_DAYS}, {},
     "Before work starts, Jan 20, 2027. Written in the contract."),
])
def test_a_due_date_starts_with_the_stage_and_says_the_rest_once(due, events, said):
    findings = m.replace(FINDINGS, requirements=(row(due=m.Due(**due), ready_by="work_start"),))
    assert view.build(DEAL, findings, m.Decisions(events=events), today=TODAY)["rows"][0]["due"]["said"] == said


def test_a_day_that_is_over_is_marked():
    asked = m.replace(FINDINGS, requirements=(row(due=m.Due(kind="planned", date="2026-12-01")),))
    shown = view.build(DEAL, asked, m.Decisions(events={"kickoff": "2026-12-15"}), today=TODAY)
    assert (shown["rows"][0]["due"]["over"], shown["problems"][0]["answer_by"]["over"]) == (True, True)
    assert shown["rows"][0]["due"]["said"].endswith("That day has passed.")
    later = view.build(DEAL, FINDINGS, m.Decisions(events={"kickoff": "2026-12-23"}), today=TODAY)
    assert later["problems"][0]["answer_by"]["over"] is False


@pytest.mark.parametrize(("events", "backwards", "warning"), [
    ({}, None, None),
    ({"kickoff": "2026-12-23", "go_live": "2027-04-01"}, None, None),
    ({"testing": "2027-05-01", "go_live": "2027-04-01"}, *["Go-live is on April 1, before testing starts on May 1."] * 2),
    ({"work_start": "2027-01-15", "testing": "2026-12-28"},
     *["Testing starts on December 28, 2026, before work starts on January 15, 2027."] * 2),
    ({"kickoff": "2026-12-15", "go_live": "2027-01-04"}, None, "The date for kickoff, December 15, 2026, has passed."),
    ({"work_start": "2027-01-15", "go_live": "2026-01-15"},
     "Go-live is on January 15, 2026, before work starts on January 15, 2027.",
     "Go-live is on January 15, 2026, before work starts on January 15, 2027. "
     "The date for go-live, January 15, 2026, has passed."),
])
def test_plan_dates_that_run_backwards_or_are_over_are_pointed_out(events, backwards, warning):
    shown = view.build(DEAL, FINDINGS, m.Decisions(events=events), today=TODAY)
    assert (shown["events_backwards"], shown["events_warning"]) == (backwards, warning)


def test_numbers_of_the_first_list_become_the_final_ones():
    places = {"R02": "R07", "R16": "R10", "R27": "R10", "R50": "R06", "R99": "R20", "R100": 'the rules under "Records"'}
    said = {
        "The papers are in R02, R16, R27 and R50.": "The papers are in R07, R10 and R06.",
        "See R99 to R100.": 'See R20 and the rules under "Records".',
        "The proof is in R27, and R02 names the day.": "The proof is in R10, and R07 names the day.",
        "Article R5 to R7 of the city code": "Article R5 to R7 of the city code",
    }
    assert {text: wording.with_final_numbers(text, places) for text in said} == said
