"""Every rule that keeps a history from saying something that cannot be true."""

import pytest

from request_to_launch import history as h
from request_to_launch.contradictions import contradictions
from request_to_launch.models import ShapeError, replace

from .small_launch import HISTORY, LAUNCH, changed, job

JOBS, STEPS, WEEKS, BILL = HISTORY.jobs, HISTORY.steps, HISTORY.weeks, HISTORY.invoices[0]


def step(name, **more):
    return tuple(replace(one, **more) if one.id == name else one for one in STEPS)


def week(number, **more):
    return tuple(replace(one, **more) if place == number else one for place, one in enumerate(WEEKS))


def test_a_history_that_holds_together_has_none():
    assert contradictions(LAUNCH) == []


@pytest.mark.parametrize(("parts", "said"), [
    ({"jobs": JOBS[1:]}, "The history has nothing on requirement R01"),
    ({"jobs": (*JOBS, JOBS[0])}, "The history has requirement R01 more than once"),
    ({"jobs": job("R01", id="R09")}, "There is no requirement R09"),
    ({"replies": HISTORY.replies[:1]}, "The history has nothing on question P02"),
    ({"steps": STEPS[1:]}, "The history has nothing on step kickoff"),
    ({"jobs": job("R01", owner="mayor")}, "There is no role mayor"),
    ({"aside": (h.Aside("R02.9", "later", "Next year."),)}, "There is no check R02.9"),
    ({"jobs": job("R03", runs=(h.Run("2025-09-29", "city", ("R04",)),))}, "There is no check R04"),
    ({"go": replace(HISTORY.go, still_open=("R07",))}, "There is no requirement R07"),
])
def test_everything_that_is_mentioned_has_to_exist(parts, said):
    assert said in contradictions(changed(**parts))


def test_a_requirement_needs_a_check_that_counts():
    aside = tuple(h.Aside(f"R02.{number}", "not_needed", "The city buys no scanner.") for number in (1, 2, 3))
    assert contradictions(changed(aside=aside)) == ["Every check of R02 is set aside, so it can never pass"]


FINAL_TEST = h.Acceptance("R03", "2025-09-24", "2025-09-26", "2025-09-30", ("Search", "Workflow"), ("Clerk", "Finance"),
                          (h.Miss("Clerk", "Search", "D01"),))


@pytest.mark.parametrize(("parts", "said"), [
    ({"row": "R09"}, "There is no requirement R09"),
    ({"misses": (h.Miss("Clark", "Search", "D01"),)}, "There is no group Clark"),
    ({"misses": (h.Miss("Clerk", "Serach", "D01"),)}, "There is no function Serach"),
    ({"misses": (h.Miss("Clerk", "Search", "D09"),)}, "There is no defect D09"),
])
def test_the_final_test_mentions_only_what_exists(parts, said):
    assert contradictions(changed(acceptance=FINAL_TEST)) == []
    assert contradictions(changed(acceptance=replace(FINAL_TEST, **parts))) == [said]


def test_the_change_that_paid_for_a_second_load_exists():
    move = replace(HISTORY.data_move, paid_by="C09")
    assert contradictions(changed(data_move=move)) == ["There is no change C09"]


@pytest.mark.parametrize("make", [
    lambda wrong: h.Charge("Work", wrong, "100.00"),
    lambda wrong: h.Charge("Work", "10", wrong),
    lambda wrong: replace(HISTORY.changes[0], amount=wrong),
    lambda wrong: replace(HISTORY, price=wrong),
    lambda wrong: replace(HISTORY, budget=wrong),
])
def test_a_mistyped_amount_gets_one_clear_sentence(make):
    with pytest.raises(ShapeError, match="'1.000,00 USD' is not an amount like 1234.56"):
        make("1.000,00 USD")


@pytest.mark.parametrize(("parts", "said"), [
    ({"jobs": job("R03", began="2025-09-27")}, "R03: September 27, 2025 is not a working day"),
    ({"steps": step("closed", planned="2025-10-13", done="2025-10-13")}, None),
    ({"steps": step("testing", moves=(h.Move("2025-09-19", "2025-09-21", "x"),))},
     "testing: September 21, 2025 is not a working day"),
    ({"invoices": (replace(BILL, paid="2025-10-13"),)}, "An invoice: October 13, 2025 is not a working day"),
])
def test_work_happens_on_working_days(parts, said):
    found = contradictions(changed(**parts))
    assert (said in found) if said else not [one for one in found if "working day" in one]


@pytest.mark.parametrize(("parts", "said"), [
    ({"jobs": job("R01", start="2025-09-15")}, "R01 is planned in the wrong order: 2025-09-15 and 2025-09-12"),
    ({"jobs": job("R03", began="2025-09-30")}, "R03 was worked on and tested in the wrong order: 2025-09-30 and 2025-09-29"),
    ({"replies": (replace(HISTORY.replies[0], asked="2025-09-11"), HISTORY.replies[1])},
     "P01 was asked and answered in the wrong order: 2025-09-11 and 2025-09-10"),
    ({"changes": (replace(HISTORY.changes[0], asked="2025-09-23"),)},
     "C01 was asked for and decided in the wrong order: 2025-09-23 and 2025-09-22"),
    ({"invoices": (replace(BILL, paid="2025-09-29"),)},
     "An invoice was sent and paid in the wrong order: 2025-09-30 and 2025-09-29"),
])
def test_days_that_belong_together_follow_each_other(parts, said):
    assert said in contradictions(changed(**parts))


@pytest.mark.parametrize(("parts", "said"), [
    ({"jobs": job("R02", runs=(h.Run("2025-09-23", "city", ("R02.1",)),))}, "R02.2 was never run"),
    ({"jobs": job("R02", runs=(h.Run("2025-09-23", "city", failed=("R02.2",)),))}, "R02.2 never passed"),
    ({"jobs": job("R02", runs=(*JOBS[1].runs, h.Run("2025-09-23", "city", ("R02.3",))))},
     "R02.3 is set aside and was run all the same"),
    ({"defects": ()}, "R02.2 failed, and no defect says why"),
    ({"defects": (*HISTORY.defects, replace(HISTORY.defects[0], id="D02", check="R03"))},
     "A defect names R03, which never failed"),
])
def test_every_check_passes_in_the_end_and_every_failure_is_explained(parts, said):
    assert said in contradictions(changed(**parts))


@pytest.mark.parametrize(("parts", "said"), [
    ({"jobs": job("R03", began="2025-09-22", runs=(h.Run("2025-09-22", "city"),))},
     "R03 passed before R02, which comes first"),
    ({"replies": (replace(HISTORY.replies[0], answered="2025-09-15"), HISTORY.replies[1])},
     "R01 passed before P01 was answered"),
    ({"jobs": job("R02", began="2025-09-11")}, "Work of a later stage began before R01 passed"),
    ({"steps": step("testing", done="2025-09-22", moves=())}, "R02 had not passed when the final test started"),
    ({"steps": step("go_live", done="2025-09-26", moves=())}, "R03 had not passed when the system went live"),
])
def test_nothing_passes_before_what_it_waits_for(parts, said):
    assert said in contradictions(changed(**parts))


def test_a_requirement_that_needs_the_live_system_may_pass_after_the_go_live():
    parts = {"steps": step("go_live", done="2025-09-26", moves=()), "go": replace(HISTORY.go, still_open=("R03",))}
    assert not [one for one in contradictions(changed(**parts)) if "went live" in one]


def test_a_step_happens_on_its_last_planned_day():
    assert "The step testing happened on 2025-09-25, but the plan ends with 2025-09-24" in contradictions(
        changed(steps=step("testing", done="2025-09-25")))


@pytest.mark.parametrize(("load", "said"), [
    ({"second": 101}, "More records of Clerk arrived than there were"),
    ({"wrong_second": 2}, "The second check found more wrong records than the limit allows"),
])
def test_the_records_add_up(load, said):
    move = HISTORY.data_move
    assert contradictions(changed(data_move=replace(move, loads=(replace(move.loads[0], **load),)))) == [said]


@pytest.mark.parametrize(("bills", "said"), [
    ((replace(BILL, charges=BILL.charges[:1]),), "The invoices add up to $1,000.00, but $1,300.00 was agreed"),
    ((replace(BILL, charges=BILL.charges[:1]), replace(BILL, charges=BILL.charges[1:])), "There are 2 invoices in 2025-09"),
    ((replace(BILL, charges=(h.Charge("Work", "10", "100.00"), h.Charge("Work", "2", "150.00"))),), "Work has 2 prices"),
])
def test_the_invoices_add_up(bills, said):
    assert contradictions(changed(invoices=bills)) == [said]


def test_invoices_need_a_price_to_add_up_to():
    assert contradictions(changed(price=None)) == ["There are invoices, but the history has no price they add up to"]


def test_a_launch_without_money_or_records_is_fine():
    assert contradictions(changed(invoices=(), data_move=None, price=None, budget=None, changes=())) == []


@pytest.mark.parametrize(("weeks", "said"), [
    (week(1, state="on_plan"), "The week of September 19, 2025 is called on_plan, but it was late"),
    (week(3, state="closed"), "The week of October 3, 2025 is called closed, but it was live"),
    (week(4, state="live"), "The week of October 10, 2025 is called live, but it was closed"),
    (WEEKS[:1] + WEEKS[2:], "There is no weekly note between September 12, 2025 and September 26, 2025"),
    (week(4, ends="2025-10-09"), "The week that ends on October 9, 2025 does not end on a Friday"),
    (week(0, needs=(h.Need("city", "Which list counts?", "2025-09-12"),)),
     "In the week of 2025-09-12 a decision was needed by 2025-09-12, which was over"),
])
def test_a_weekly_note_says_what_was_true_that_day(weeks, said):
    assert said in contradictions(changed(weeks=weeks))


def test_a_week_with_something_overdue_is_not_on_plan():
    late = (replace(HISTORY.replies[0], answered="2025-09-15"), HISTORY.replies[1])
    assert "The week of September 12, 2025 is called on_plan, but it was at_risk" in contradictions(changed(replies=late))
