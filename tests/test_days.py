"""How a launch stood on a given day."""

from datetime import date
from decimal import Decimal

import pytest

from request_to_launch import history as h
from request_to_launch.models import ShapeError, replace

from .small_launch import HISTORY, LAUNCH, changed, job


def day(text):
    return date.fromisoformat(text)


@pytest.mark.parametrize(("on", "stood"), [
    ("2025-09-12", "waiting"), ("2025-09-15", "working"), ("2025-09-18", "failed"), ("2025-09-22", "failed"),
    ("2025-09-23", "passed")])
def test_a_requirement_waits_then_works_then_fails_then_passes(on, stood):
    assert LAUNCH.stand("R02", day(on)) == stood


def test_a_requirement_has_passed_once_its_last_check_has():
    assert [LAUNCH.passed_on(row) for row in LAUNCH.jobs] == [day("2025-09-12"), day("2025-09-23"), day("2025-09-29")]
    assert (LAUNCH.passed(day("2025-09-19")), LAUNCH.passed(day("2025-09-26"))) == (("R01",), ("R01", "R02"))


def test_a_requirement_whose_check_failed_last_has_not_passed():
    failed = changed(jobs=job("R02", runs=(h.Run("2025-09-18", "city", failed=("R02.2",)),)))
    assert (failed.passed_on("R02"), failed.stand("R02", day("2025-10-10"))) == (None, "failed")


def test_a_check_that_is_set_aside_holds_nothing_up():
    assert (LAUNCH.checks("R02"), LAUNCH.needed("R02")) == (("R02.1", "R02.2", "R02.3"), ("R02.1", "R02.2"))
    assert (LAUNCH.checks("R03"), LAUNCH.tries("R02.3")) == (("R03",), ())


def test_every_try_of_a_check_is_kept():
    assert [(one.on, one.passed) for one in LAUNCH.tries("R02.2")] == [(day("2025-09-18"), False), (day("2025-09-23"), True)]
    assert [one.passed for one in LAUNCH.tries("R02.1")] == [True]


def test_the_plan_is_the_first_one_whatever_was_moved_later():
    assert (LAUNCH.planned(day("2025-09-19")), LAUNCH.planned(day("2025-09-26"))) == (("R01", "R02"), ("R01", "R02", "R03"))


@pytest.mark.parametrize(("known_on", "go_live", "due"), [
    ("2025-09-18", "2025-09-26", "2025-09-19"), ("2025-09-19", "2025-09-30", "2025-09-23"),
    (None, "2025-09-30", "2025-09-23")])
def test_a_date_moves_on_the_day_somebody_decides_it(known_on, go_live, due):
    known = day(known_on) if known_on else None
    assert (LAUNCH.when("go_live", known), LAUNCH.due("R02", known)) == (day(go_live), day(due))


def test_a_step_is_over_from_the_day_it_happened():
    assert [LAUNCH.is_over("go_live", day(on)) for on in ("2025-09-29", "2025-09-30")] == [False, True]
    open_end = changed(steps=(*HISTORY.steps[:-1], replace(HISTORY.steps[-1], done=None)))
    assert open_end.is_over("closed", day("2026-01-01")) is False


def test_an_answer_counts_from_the_day_it_came():
    assert [LAUNCH.open_points(day(on)) for on in ("2025-09-01", "2025-09-09", "2025-09-10")] == [(), ("P01",), ()]
    assert LAUNCH.open_points(day("2025-09-10"), notes=True) == ("P02",)


def test_an_answer_can_be_late():
    assert (LAUNCH.answer_due("P01"), LAUNCH.days_late("P01")) == (day("2025-09-08"), 2)
    assert (LAUNCH.answer_due("P02"), LAUNCH.days_late("P02")) == (None, 0)


def test_overdue_are_the_work_and_the_questions_that_should_be_finished():
    assert [LAUNCH.overdue(day(on)) for on in ("2025-09-08", "2025-09-09", "2025-09-12")] == [(), ("P01",), ()]
    assert LAUNCH.overdue(day("2025-09-27")) == ("R03",)


def test_the_plan_can_be_shown_as_it_stood_on_a_day():
    early, now = LAUNCH.decisions(day("2025-09-09")), LAUNCH.decisions()
    assert (early.items["P01"].action, now.items["P01"].action) == ("ask", "answered")
    assert (early.events["go_live"], now.events["go_live"]) == ("2025-09-26", "2025-09-30")
    assert now.items["P01"].answer.by_role == "City project manager"
    assert now.items["R02"].changes == {
        "owner": "vendor", "owner_role": "Vendor project manager", "accepted_by": "City project manager",
        "start": "2025-09-15", "due": {"kind": "planned", "date": "2025-09-23"}}
    assert "P01" not in LAUNCH.decisions(day("2025-09-01")).items


def test_a_requirement_counts_as_approved_after_the_answers_on_it():
    choices = LAUNCH.decisions().items
    assert choices["R01"].at >= choices["P01"].at
    assert LAUNCH.decisions(day("2025-09-09")).items["R01"].at < choices["P01"].at


def test_a_smaller_point_answered_late_does_not_move_the_approval():
    late = changed(replies=(HISTORY.replies[0], replace(HISTORY.replies[1], answered="2025-10-02")))
    assert late.decisions().items["R02"].at.startswith("2025-09-02")


def test_a_defect_is_open_from_the_failed_test_to_the_good_one():
    defect = HISTORY.defects[0]
    assert (LAUNCH.found(defect).on, LAUNCH.fixed(defect).on) == (day("2025-09-18"), day("2025-09-23"))
    on = ("2025-09-17", "2025-09-18", "2025-09-22", "2025-09-23")
    assert [len(LAUNCH.open_defects(day(one))) for one in on] == [0, 1, 1, 0]


def test_money_counts_invoices_and_signed_amendments():
    assert [LAUNCH.invoiced(day(on)) for on in ("2025-09-29", "2025-09-30")] == [Decimal(0), Decimal("1300.00")]
    assert [LAUNCH.agreed(day(on)) for on in ("2025-09-19", "2025-09-22")] == [Decimal("1000.00"), Decimal("1300.00")]


def test_a_history_reads_back_the_way_it_was_written():
    assert h.History.from_json(HISTORY.to_json()) == HISTORY


@pytest.mark.parametrize("wrong", [
    lambda: h.Role("x", "bank", "Banker", "Pays."), lambda: h.Step("party", "2025-09-08"),
    lambda: h.Aside("R01.1", "forgotten", "Oops."), lambda: replace(HISTORY.weeks[0], state="great"),
    lambda: replace(HISTORY.defects[0], weight="huge"), lambda: replace(HISTORY.changes[0], choice="maybe")])
def test_words_nobody_knows_are_refused(wrong):
    with pytest.raises(ShapeError):
        wrong()
