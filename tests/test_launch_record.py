"""When the deal may say Launched and the launch record may say Ready to launch, and what they say until then."""

from datetime import date

import pytest

from request_to_launch import morning as am
from request_to_launch.models import replace

from .fakes import central_time  # noqa: F401
from .test_morning import QUESTION, TITLE, look, task


def test_everything_done_is_launched():
    tasks = (task(done=True), task("R02", done=True), replace(QUESTION, done=True))
    result = look(*tasks, today=date(2027, 3, 1), work_started=True)
    assert (result.status, result.lines, result.undated, result.soonest) == ("Launched", (), "", None)
    assert am.note(result, TITLE)[1:] == ["Every requirement in the plan passed, and no question is open."]


UNDECIDED = ("11 questions are not decided yet, so they are not in the plan.",)


def closed(count, **changes):
    """Questions that were closed in Jira. The keys count up from LAUNCH-47."""
    return tuple(replace(QUESTION, item_id=f"P{n:02d}", key=f"LAUNCH-{n + 46}", done=True, **changes)
                 for n in range(1, count + 1))


@pytest.mark.parametrize(("questions", "said"), [
    ((), UNDECIDED[0]),
    (closed(1, unwritten=True), "LAUNCH-47 is done in Jira, but its answer is not written down on the approval page."),
    (closed(3, unwritten=True), "LAUNCH-47, LAUNCH-48 and LAUNCH-49 are done in Jira, "
                                "but their answers are not written down on the approval page."),
    (closed(12, unwritten=True), "LAUNCH-47, LAUNCH-48 and 10 more are done in Jira, "
                                 "but their answers are not written down on the approval page."),
    (closed(1, needs_amendment=True), "The answer to LAUNCH-47 changes the contract, "
                                      "but no signing date is written down on the approval page."),
    (closed(2, needs_amendment=True), "The answers to LAUNCH-47 and LAUNCH-48 change the contract, "
                                      "but no signing dates are written down on the approval page."),
    ((replace(QUESTION, key="", done=True, needs_amendment=True),),
     'The answer to "Is support included?" changes the contract, '
     "but no signing date is written down on the approval page."),
])
def test_nothing_is_launched_while_something_is_missing_on_the_approval_page(questions, said):
    undecided = () if questions else UNDECIDED
    result = look(task(done=True), *questions, today=date(2027, 3, 1), undecided=undecided)
    assert result.status == "Plan sent"
    assert am.note(result, TITLE)[1:] == ["Nothing is late or at risk. No open item has a date coming up.", said]
    assert am.launch_record((task(done=True), *questions), undecided).text() == [
        "1 of 1 requirements passed. Not ready to launch.", said,
        "Passed: Get insurance approved. Marked done in Jira."]


def test_an_empty_plan_is_not_a_launch():
    assert look(today=date(2027, 1, 12)).status == "Plan sent"
    assert not am.launch_record(()).ready


@pytest.mark.parametrize(("marked_at", "day"), [
    ("2027-01-16T01:30:00+00:00", "January 15, 2027"),  # half past seven in the evening here
    ("2027-01-16T06:00:00+00:00", "January 16, 2027"),
    ("2027-01-15", "January 15, 2027"),
])
def test_the_launch_record_uses_the_date_on_this_computer(central_time, marked_at, day):  # noqa: F811
    text = am.RecordEntry("Get insurance approved", True, "Dana Lee", marked_at).text()
    assert text == f"Passed: Get insurance approved. Marked done in Jira by Dana Lee on {day}."


def test_the_launch_record_says_who_marked_it_and_what_is_left(central_time):  # noqa: F811
    passed = task(done=True, done_by="Dana Lee", done_at="2027-01-14T09:30:00.000-0600")
    record = am.launch_record((task("R02", title="Train the staff"), passed, QUESTION))
    assert (record.passed, record.open_questions, record.ready) == (1, ("Is support included?",), False)
    assert record.text() == [
        "1 of 2 requirements passed. Not ready to launch.",
        "Not passed: Train the staff.",
        "Open question: Is support included?",
        "Passed: Get insurance approved. Marked done in Jira by Dana Lee on January 14, 2027."]


def test_the_launch_record_is_ready_when_all_passed_and_nothing_is_open():
    record = am.launch_record((task(done=True), replace(QUESTION, done=True)))
    assert record.ready
    assert record.text() == [
        "1 of 1 requirements passed. Ready to launch.", "Passed: Get insurance approved. Marked done in Jira."]


def test_an_open_question_keeps_the_launch_from_being_ready():
    assert not am.launch_record((task(done=True), QUESTION)).ready


def test_an_open_question_keeps_the_status_from_saying_launched():
    tasks = (task(done=True), QUESTION)
    assert look(*tasks, today=date(2027, 1, 13)).status == "At risk"
    assert look(*tasks, today=date(2026, 12, 21)).status == "Plan sent"
    assert not am.launch_record(tasks).ready
