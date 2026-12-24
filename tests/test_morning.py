from dataclasses import FrozenInstanceError
from datetime import date
from itertools import permutations
from types import SimpleNamespace

import pytest

from request_to_launch import morning as am
from request_to_launch.models import Sent, replace
from request_to_launch.plan import Amendment, PlanItem

# January 2027: the 1st, 8th and 15th are Fridays, the 18th is a Monday.
TITLE = "Laserfiche document system"
INSURANCE = am.Task(
    item_id="R01", key="LAUNCH-7", kind="requirement", title="Get insurance approved", owner="both",
    owner_role="Risk Manager", due="2027-01-15")
QUESTION = am.Task(
    item_id="P01", key="LAUNCH-2", kind="question", title="Is support included?", owner="vendor",
    owner_role=None, due="2027-01-11")


def task(item_id="R01", **changes):
    return replace(INSURANCE, item_id=item_id, key=f"LAUNCH-{item_id}", **changes)


def look(*tasks, today, work_started=False, **more):
    return am.check(tasks, today, work_started=work_started, **more)


def plan_item(item_id="R01", **changes):
    base = PlanItem(id=item_id, kind="requirement", title="Get insurance approved", state="ready", owner="both",
                    owner_role="Risk Manager", due="2027-01-15", due_origin="calculated", due_reason="", sources=())
    return replace(base, **changes)


def test_a_line_says_the_date_the_work_and_who_has_to_act():
    result = look(INSURANCE, today=date(2027, 1, 12))
    assert result.lines[0].text() == (
        "Fri Jan 15, 3 business days left: Get insurance approved (LAUNCH-7). "
        "The customer and the vendor must act. Not started yet.")
    assert (result.lines[0].who, result.lines[0].due, result.status) == (
        "the customer and the vendor", "2027-01-15", "At risk")


def test_a_friday_date_seen_on_monday_is_one_business_day_late():
    line = look(task(due="2027-01-08"), today=date(2027, 1, 11)).lines[0]
    assert (line.kind, line.when) == ("late", "Fri Jan 8, 1 business day late")


def test_a_friday_date_seen_on_saturday_is_late_with_no_business_day_lost():
    line = look(INSURANCE, today=date(2027, 1, 16)).lines[0]
    assert (line.kind, line.when) == ("late", "Fri Jan 15, late by less than 1 business day")


def test_late_work_that_was_started_is_still_late():
    line = look(task(started=True), today=date(2027, 1, 20)).lines[0]  # January 18 is a holiday
    assert (line.when, line.action) == ("Fri Jan 15, 2 business days late", "Started but not finished.")


@pytest.mark.parametrize(("today", "flagged"), [
    (date(2027, 1, 7), False),  # 6 business days, the weekend does not count
    (date(2027, 1, 8), True),  # exactly 5
    (date(2027, 1, 9), True),
    (date(2027, 1, 15), True),
])
def test_unstarted_work_is_at_risk_from_five_business_days_out(today, flagged):
    assert bool(look(INSURANCE, today=today).lines) is flagged


@pytest.mark.parametrize(("today", "due", "words"), [
    (date(2027, 1, 15), "2027-01-15", "Fri Jan 15, due today"),
    (date(2027, 1, 15), "2027-01-16", "Sat Jan 16, no business days left after today"),
    (date(2027, 1, 8), "2027-01-11", "Mon Jan 11, 1 business day left"),
    (date(2027, 1, 15), "2027-01-18", "Mon Jan 18, no business days left after today"),  # a holiday
])
def test_dates_close_by_read_naturally(today, due, words):
    assert look(task(due=due), today=today).lines[0].when == words


def test_started_work_with_time_left_is_not_at_risk():
    assert look(task(started=True), today=date(2027, 1, 12)).lines == ()


def test_a_done_item_is_never_late():
    result = look(task(done=True), today=date(2027, 2, 1))
    assert (result.lines, result.soonest, result.next_date) == ((), None, None)


def test_a_late_question_names_how_many_requirements_it_blocks():
    rows = [task(f"R0{n}", due="2027-03-01", waits_for=("P01",)) for n in (1, 2)]
    finished = task("R03", due="2027-03-01", waits_for=("P01",), done=True)
    result = look(*rows, finished, QUESTION, today=date(2027, 1, 13))
    assert [line.text() for line in result.lines] == [
        "Mon Jan 11, 2 business days late: Is support included? (LAUNCH-2). "
        "The vendor must act. An answer is needed. It blocks 2 requirements."]


def test_a_late_question_that_blocks_nothing_is_late_without_a_count():
    line = look(QUESTION, today=date(2027, 1, 13)).lines[0]
    assert (line.kind, line.action) == ("late", "An answer is needed.")


@pytest.mark.parametrize(("today", "flagged"), [
    (date(2026, 12, 30), False),  # 11 business days before January 15
    (date(2026, 12, 31), True),  # exactly 10, because New Year's Day does not count
])
@pytest.mark.parametrize(("held", "who", "action"), [
    ({"waits_for": ("P01",)}, "the vendor", "It waits for an answer to LAUNCH-2."),
    ({"waits_for": ("P02",), "undecided": ("Support is included and charged",)}, "the person who approves the plan",
     "It waits for a decision on: Support is included and charged."),
])
def test_work_that_waits_is_at_risk_from_ten_business_days_out(today, flagged, held, who, action):
    lines = look(task(started=True, **held), replace(QUESTION, due=None), today=today).lines
    assert [(line.kind, line.who, line.action) for line in lines] == ([("blocked", who, action)] if flagged else [])


def test_work_that_waits_for_two_people_names_both():
    second = replace(QUESTION, item_id="P02", key="LAUNCH-3", owner="finance", due=None)
    row = task(waits_for=("P01", "P02"))
    line = look(row, second, replace(QUESTION, due=None), today=date(2027, 1, 4)).lines[0]
    assert line.text().endswith("The vendor and finance must act. It waits for answers to LAUNCH-2 and LAUNCH-3.")


@pytest.mark.parametrize(("undecided", "said"), [
    (("No go-live date", "Is support included?"), '"No go-live date" and "Is support included?"'),
    (("No go-live date", "Is support included?", "Who pays for training?"), '"No go-live date" and 2 more questions.'),
])
def test_work_that_waits_for_several_decisions_names_two_questions_at_most(undecided, said):
    assert look(task(undecided=undecided), today=date(2027, 1, 4)).lines[0].call() == (
        f"The person who approves the plan must act. It waits for decisions on {said}")


def test_work_that_waits_for_an_answer_a_decision_and_a_signature_says_all_three():
    row = task(owner="customer", waits_for=("P01", "P02"), undecided=("No go-live date",), needs_amendment=True)
    assert look(row, replace(QUESTION, owner="legal", due=None), today=date(2027, 1, 4)).lines[0].call() == (
        "Legal, the person who approves the plan, the customer and the vendor must act. "
        "It waits for an answer to LAUNCH-2. It waits for a decision on: No go-live date. "
        "It waits for a signed amendment to the contract.")


def test_an_answered_question_no_longer_holds_work_back():
    row = task(waits_for=("P01",), started=True)
    assert look(row, replace(QUESTION, done=True), today=date(2027, 1, 12)).lines == ()


@pytest.mark.parametrize(("owner", "role", "who"), [
    ("customer", None, "the customer"), ("vendor", None, "the vendor"), ("both", None, "the customer and the vendor"),
    ("customer", "Risk Manager", "the customer (Risk Manager)"), ("vendor", "the Trainer", "the vendor (Trainer)"),
    ("legal", None, "legal"), ("vendor", "Project manager, dedicated technical engineer and training staff", "the vendor"),
    ("both", "Vendor side: project manager. Customer side: contracting officer", "the customer and the vendor"),
])
def test_who_has_to_act_is_a_role(owner, role, who):
    result = look(task(owner=owner, owner_role=role), today=date(2027, 1, 12))
    assert result.lines[0].who == result.soonest.who == who


def test_one_role_with_and_in_its_name_is_still_one():
    row = task(owner="customer", owner_role="Director of Finance and IT")
    text = look(row, today=date(2027, 1, 12)).lines[0].text()
    assert "The customer (Director of Finance and IT) must act." in text


def test_work_not_sent_yet_is_still_checked_and_says_so():
    text = look(replace(INSURANCE, key=""), today=date(2027, 1, 12)).lines[0].text()
    assert "Get insurance approved (not in Jira yet)." in text


def test_only_five_lines_with_the_most_blocking_first_then_the_earliest_date():
    late = [task(f"R0{n}", due=f"2027-01-{n + 3:02d}") for n in range(1, 7)]  # January 4 to 9
    waiting = task("R09", due="2027-03-01", waits_for=("P01",))
    result = look(*reversed(late), waiting, QUESTION, today=date(2027, 1, 12))
    assert [line.item_id for line in result.lines] == ["P01", "R01", "R02", "R03", "R04"]
    assert result.more == 2
    assert "and 2 more" in am.note(result, TITLE)


def asked_and_waiting(due):
    asked = [replace(QUESTION, item_id=f"P0{n}", key=f"LAUNCH-{n}", due=due) for n in range(1, 6)]
    return [*asked, *(task(f"R0{n}", due="2027-03-01", waits_for=(f"P0{n}",)) for n in range(1, 6))]


def test_what_is_late_stands_before_what_still_has_time():
    late = task("R09", due="2027-01-25")
    result = look(*asked_and_waiting("2027-02-15"), late, today=date(2027, 2, 9))
    assert ([line.item_id for line in result.lines], result.more) == (["R09", "P01", "P02", "P03", "P04"], 1)


def test_what_is_due_today_stands_right_after_what_is_late():
    late, now = task("R09", due="2027-02-08"), task("R08", due="2027-02-09")
    result = look(*asked_and_waiting("2027-02-15"), now, late, today=date(2027, 2, 9))
    assert ([line.item_id for line in result.lines], result.more) == (["R09", "R08", "P01", "P02", "P03"], 2)


def test_the_earliest_date_is_always_among_the_five_lines():
    late = task("R09", due="2027-01-25", owner="customer", owner_role="Risk Manager")
    result = look(*asked_and_waiting("2027-02-01"), late, today=date(2027, 2, 9))
    assert [line.item_id for line in result.lines] == ["P01", "P02", "P03", "P04", "R09"]
    assert (result.soonest.due, result.soonest.who) == ("2027-01-25", "the customer (Risk Manager)")
    assert look(late, today=date(2027, 1, 4)).soonest is None


def test_everybody_with_work_on_the_earliest_date_is_named():
    owners = [("vendor", "Trainer"), ("customer", "Risk Manager"), ("customer", None), ("finance", None)]
    tasks = [task(f"R0{n}", owner=owner, owner_role=role) for n, (owner, role) in enumerate(owners, 1)]
    later = task("R09", due="2027-01-18", owner="legal", owner_role=None)
    result = look(*tasks, later, today=date(2027, 1, 12))
    assert (result.soonest.due, result.soonest.who) == ("2027-01-15", "the vendor, the customer and finance")


def test_what_has_to_be_settled_before_work_starts_comes_first():
    start, later = task("P05", kind="question", before_work=True), task("P01", kind="question")
    work = [task(f"R0{n}", due="2027-03-01", waits_for=("P01",)) for n in (1, 2)]
    assert [line.item_id for line in look(later, start, *work, today=date(2027, 1, 12)).lines] == ["P05", "P01"]


def test_the_order_never_depends_on_the_input_order():
    tasks = (task("R02"), task("R01"), QUESTION, task("R03", due=None), task("R04", due="2027-01-20", waits_for=("P01",)))
    today = date(2027, 1, 13)
    results = {am.check(order, today, work_started=True) for order in permutations(tasks)}
    assert len(results) == 1
    assert len({am.launch_record(order) for order in permutations(tasks)}) == 1


def test_a_quiet_day_names_the_next_date():
    later = task("R02", due="2027-03-01", title="Train the staff.")
    result = look(later, task(due="2027-02-26"), today=date(2027, 1, 12))
    assert (result.next_date, result.next_title, result.status) == ("2027-02-26", "Get insurance approved", "Plan sent")
    assert am.note(result, TITLE) == [
        "Morning check for Laserfiche document system, Tuesday, January 12, 2027",
        "Nothing is late or at risk. The next date is Friday, February 26, 2027: Get insurance approved."]


@pytest.mark.parametrize(("due", "words"), [
    ("2027-02-26", "Nothing is late or at risk. The next date is Friday, February 26, 2027, with 2 items due."),
    ("2027-01-12", "Nothing is late or at risk. 2 items are due today."),
])
def test_several_items_on_the_next_date_are_counted(due, words):
    same = (task("R01", due=due, started=True), task("R02", due=due, started=True), task("R03", due="2027-03-01"))
    assert am.note(look(*same, today=date(2027, 1, 12)), TITLE)[1:] == [words]


def test_the_next_date_skips_dates_that_have_passed():
    result = look(INSURANCE, task("R02", due="2027-03-01"), today=date(2027, 1, 18))
    assert result.next_date == "2027-03-01"


def test_undated_work_is_one_count_and_only_once_work_has_started():
    tasks = (task(due=None), task("R02", due=None), task("R03", due=None, done=True), replace(QUESTION, due="2027-03-01"))
    before, after = (look(*tasks, today=date(2027, 1, 12), work_started=started) for started in (False, True))
    next_one = "The next date is Monday, March 1, 2027: Is support included?"
    assert am.note(before, TITLE)[1:] == [f"Nothing is late or at risk. {next_one}"]
    assert am.note(after, TITLE)[1:] == [f"Nothing is late or at risk. {next_one}", "2 requirements have no date yet."]


def test_one_undated_requirement_reads_as_one():
    result = look(INSURANCE, task("R02", due=None), today=date(2027, 1, 12), work_started=True)
    assert am.note(result, TITLE)[1:] == [result.lines[0].text(), "1 requirement has no date yet."]


@pytest.mark.parametrize(("tasks", "said"), [
    ((task(due=None), task("R02", due=None), task("R03", done=True), replace(QUESTION, due=None)),
     "None of the 3 open items has a date. Set the plan dates on the approval page."),
    ((task(due=None), replace(QUESTION, done=True)),
     "The only open item has no date. Set the plan dates on the approval page."),
])
@pytest.mark.parametrize("work_started", [False, True])
def test_a_plan_without_any_date_says_so_every_morning(tasks, said, work_started):
    assert am.note(look(*tasks, today=date(2027, 1, 12), work_started=work_started), TITLE)[1:] == [said]


def test_a_question_that_holds_up_no_work_does_not_ask_for_plan_dates():
    result = look(task(done=True), replace(QUESTION, due=None), today=date(2027, 1, 12), work_started=True)
    assert am.note(result, TITLE)[1:] == ["Nothing is late or at risk. No open item has a date coming up."]


def test_tasks_take_their_progress_from_jira():
    items = (plan_item(waits_for=("P01",)), plan_item("R02"), plan_item("P01", kind="question", state="open"),
             plan_item("P02", kind="question", state="answered"))
    sent = {"R01": Sent("LAUNCH-7", "t"), "R02": Sent("LAUNCH-8", "t"), "P01": Sent("LAUNCH-9", "t")}
    states = {"LAUNCH-7": SimpleNamespace(done=False, started=True),
              "LAUNCH-8": SimpleNamespace(done=True, started=True, done_by="Dana Lee", done_at="2027-01-14")}
    first, second, asked, answered = am.tasks_from(items, sent, states)
    assert (first.key, first.started, first.done, first.waits_for) == ("LAUNCH-7", True, False, ("P01",))
    assert (second.done, second.done_by, second.done_at) == (True, "Dana Lee", "2027-01-14")
    assert (asked.key, asked.done, asked.started) == ("LAUNCH-9", False, False)
    assert (answered.key, answered.done) == ("", True)
    with pytest.raises(FrozenInstanceError):
        first.done = True


def test_started_work_due_today_is_named_as_due_today():
    result = look(task(started=True), today=date(2027, 1, 15))
    assert am.note(result, TITLE)[1:] == ["Nothing is late or at risk. Due today: Get insurance approved."]


def test_a_title_that_is_a_question_keeps_its_own_ending():
    quiet = am.note(look(QUESTION, today=date(2026, 12, 21)), TITLE)
    assert quiet[1] == "Nothing is late or at risk. The next date is Monday, January 11, 2027: Is support included?"
    asked = "Is the server on?"
    assert am.RecordEntry(asked, False, None, None).text() == "Not passed: Is the server on?"
    assert am.RecordEntry(asked, True, None, None).text() == "Passed: Is the server on? Marked done in Jira."


def test_three_open_questions_read_as_a_list_and_an_unsent_one_is_quoted():
    asked = (replace(QUESTION, due=None), replace(QUESTION, item_id="P02", key="LAUNCH-3", owner="finance", due=None),
             replace(QUESTION, item_id="P03", key="", owner="legal", due=None))
    line = look(task(waits_for=("P01", "P02", "P03")), *asked, today=date(2027, 1, 4)).lines[0]
    assert line.text().endswith("The vendor, finance and legal must act. "
                                'It waits for answers to LAUNCH-2, LAUNCH-3 and "Is support included?"')


@pytest.mark.parametrize("role", ["End users", "Risk Manager", "Director of Operations"])
def test_the_sentence_is_right_for_one_person_and_for_a_team(role):
    text = look(task(owner="customer", owner_role=role), today=date(2027, 1, 12)).lines[0].text()
    assert f"The customer ({role}) must act." in text


@pytest.mark.parametrize(("due", "today", "words"), [  # counted by hand on a calendar
    ("2027-01-10", date(2027, 1, 11), "Sun Jan 10, 1 business day late"),
    ("2027-01-11", date(2027, 1, 10), "Mon Jan 11, 1 business day left"),
    ("2027-01-10", date(2027, 1, 9), "Sun Jan 10, no business days left after today"),
    ("2028-02-28", date(2028, 3, 1), "Mon Feb 28, 2 business days late"),
    ("2026-12-31", date(2027, 1, 4), "Thu Dec 31, 1 business day late"),
])
def test_counts_across_weekends_leap_day_and_new_year(due, today, words):
    assert look(task(due=due), today=today).lines[0].when == words


@pytest.mark.parametrize("owner", ["vendor", "customer", "both"])
def test_work_that_needs_an_amendment_is_held_back_until_both_sides_have_signed(owner):
    row = task(owner=owner, needs_amendment=True)
    line = look(row, today=date(2027, 1, 4)).lines[0]
    assert (line.kind, line.call()) == (
        "blocked", "The customer and the vendor must act. It waits for a signed amendment to the contract.")
    assert look(replace(row, done=True), today=date(2027, 1, 4)).lines == ()


def test_work_that_comes_after_unfinished_work_says_so():
    first, second = task("R02", due=None), task("R01", comes_after=("R02",))
    line = look(first, second, today=date(2027, 1, 12)).lines[0]
    assert line.action == "Not started yet. It comes after LAUNCH-R02, which is not finished."
    assert look(replace(first, done=True), second, today=date(2027, 1, 12)).lines[0].action == "Not started yet."


def test_work_that_is_due_before_what_it_comes_after_is_named():
    first = task("R03", title="Assess current records.", due="2027-04-05")
    second = task("R04", title="Present the findings", due="2027-03-01", comes_after=("R02", "R03", "R05"))
    others = (task("R02", due="2027-03-15"), task("R05", due=None), task("R06", due="2027-04-05", comes_after=("R03",)))
    assert am.out_of_order((second, *others, first)) == [
        '"R04 Present the findings" is due March 1, 2027, but it comes after "R03 Assess current records", '
        "which is due April 5, 2027."]


def test_the_order_of_finished_work_no_longer_matters():
    first, second = task("R03", due="2027-04-05"), task("R04", due="2027-03-01", comes_after=("R03",))
    assert am.out_of_order((replace(first, done=True), second)) == am.out_of_order((first, replace(second, done=True))) == []
    assert am.out_of_order((first, replace(second, due=None))) == []


@pytest.mark.parametrize(("signed_on", "needs_amendment"), [(None, True), ("2027-01-20", False)])
@pytest.mark.parametrize("state", ["waiting", "answered"])
def test_a_task_carries_its_amendment_its_open_decisions_and_what_it_comes_after(state, signed_on, needs_amendment):
    item = plan_item(state=state, comes_after=("R02",), undecided=("No go-live date",),
                     amendments=(Amendment("P01", signed_on),))
    [made] = am.tasks_from((item,), {}, {})
    assert (made.needs_amendment, made.comes_after, made.undecided) == (needs_amendment, ("R02",), ("No go-live date",))
