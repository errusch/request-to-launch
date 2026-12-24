"""The data of the status page, Friday by Friday."""

import json

from request_to_launch import history as h
from request_to_launch.models import replace
from request_to_launch.reports import weeks

from .small_launch import HISTORY, LAUNCH, changed, with_idle_question

PAGE = weeks.build(LAUNCH)
FIRST, SECOND, THIRD, LIVE, CLOSED = PAGE["weeks"]


def test_the_page_can_be_sent_to_a_browser():
    assert json.loads(json.dumps(PAGE)) == PAGE


def test_the_page_starts_with_the_deal_and_the_label_of_the_record():
    assert (PAGE["title"], PAGE["customer"], PAGE["label"]) == ("Document system", "City", HISTORY.label)
    assert [step["name"] for step in PAGE["steps"]] == ["Kickoff", "Work starts", "Final test", "Go-live", "Closed"]


def test_requirements_come_in_the_order_of_the_first_plan():
    assert [row["id"] for row in PAGE["rows"]] == ["R01", "R02", "R03"]
    assert PAGE["rows"][1] == {
        "id": "R02", "text": "Deliver R02", "stage": "testing", "owner": "Vendor project manager", "start": "2025-09-15",
        "due": "2025-09-19", "began": "2025-09-15", "passed": "2025-09-23", "failed": ["2025-09-18"]}


def test_a_week_knows_only_the_dates_of_its_friday():
    assert (FIRST["steps"]["go_live"], SECOND["steps"]["go_live"]) == ("2025-09-26", "2025-09-30")
    assert (FIRST["moved"], SECOND["moved"]) == ({}, {"R02": "2025-09-23"})


def test_a_week_counts_what_passed_against_the_first_plan():
    assert [(week["passed"], week["planned"]) for week in PAGE["weeks"]] == [(1, 1), (1, 2), (2, 3), (3, 3), (3, 3)]
    assert SECOND["stand"] == {"R01": "passed", "R02": "failed", "R03": "waiting"}


def test_a_week_lists_what_is_new():
    assert FIRST["new"] == {"passed": ["R01"], "fixed": [], "answered": ["P01", "P02"]}
    assert SECOND["new"] == {"passed": [], "fixed": [], "answered": []}
    assert THIRD["new"] == {"passed": ["R02"], "fixed": ["D01"], "answered": []}


def test_what_comes_next_is_sorted_by_its_date():
    assert FIRST["next"] == [{"id": "R02", "due": "2025-09-19"}, {"id": "R03", "due": "2025-09-26"}]
    assert LIVE["next"] == []


def test_a_defect_is_open_until_its_fix_passed():
    assert [week["defects"] for week in PAGE["weeks"]] == [[], ["D01"], [], [], []]
    assert PAGE["defects"] == {"D01": {"seen": "Files were missing.", "found": "2025-09-18"}}


def test_open_questions_say_who_owes_them_and_by_when():
    early = replace(HISTORY.weeks[0], ends="2025-09-05")
    first = weeks.build(changed(weeks=(early, *HISTORY.weeks)))["weeks"][0]
    assert first["questions"] == [
        {"id": "P01", "title": "P01 is not clear", "who": "City project manager", "due": "2025-09-08"}]
    assert FIRST["questions"] == []


def test_a_question_nothing_waits_for_has_no_date_and_comes_last():
    launch = with_idle_question()
    early = replace(launch.history, weeks=(replace(HISTORY.weeks[0], ends="2025-09-05"), *HISTORY.weeks))
    asked = weeks.build(replace(launch, history=early))["weeks"][0]["questions"]
    assert [(one["id"], one["due"]) for one in asked] == [("P01", "2025-09-08"), ("P03", None)]


def test_decisions_and_money_are_those_of_the_week():
    need = h.Need("city", "Decide.", "2025-09-22")
    asked = weeks.build(changed(weeks=(replace(HISTORY.weeks[0], needs=(need,)), *HISTORY.weeks[1:])))["weeks"][0]
    assert asked["needs"] == [{"who": "City project manager", "by": "2025-09-22", "text": "Decide."}]
    assert (FIRST["invoiced"], FIRST["agreed"]) == ("$0.00", "$1,000.00")
    assert (LIVE["invoiced"], LIVE["agreed"]) == ("$1,300.00", "$1,300.00")


def test_a_launch_without_invoices_says_nothing_about_money():
    for without in ({"invoices": ()}, {"invoices": (), "price": None, "budget": None, "changes": ()}):
        assert {(week["invoiced"], week["agreed"]) for week in weeks.build(changed(**without))["weeks"]} == {(None, None)}
