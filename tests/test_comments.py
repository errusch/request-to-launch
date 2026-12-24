from itertools import permutations

import pytest

from request_to_launch import models as m
from request_to_launch.plan import Amendment

from .fakes import FakeJira
from .test_send import ANSWERED, NOW, QUESTION, ROW, WAITING, run

GONE = "No longer in the approved plan."
FREE = "It no longer blocks anything."
CLOSE_IT = f"{FREE} You can close it."
TAKEN_BACK = "There is no decision on it on the approval page."
SETTLED = "It was settled on the approval page. Reason: Finance confirmed the price."
UNSIGNED = ("Answered on the approval page. The answer changes the contract, so the work that depends on it waits for a "
            "signed amendment. You can close this question.")


def said_on(fake, item_id):
    """Every comment on one task, oldest first."""
    return [text for key, text in fake.comments if key == fake.key(item_id)]


def with_choice(decisions, item_id, action, note=""):
    """The decisions with one more, or with one taken back when there is no action."""
    if action is None:
        return m.replace(decisions, items={name: kept for name, kept in decisions.items.items() if name != item_id})
    return decisions.with_item(item_id, m.Decision(action=action, by="Eric", at="t", note=note))


def test_an_item_that_left_the_plan_gets_one_comment_and_stays():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    decisions = decisions.with_sent("NOTE", m.Sent("LAUNCH-1", NOW, "7"))
    fake.down = {"comment": 403}
    decisions, report = run(fake, [ROW], decisions)
    assert (report.taken_out, report.failed[0][0]) == ((), "P01")
    fake.down = {}
    decisions, report = run(fake, [ROW], decisions)
    assert report.taken_out == ("P01",)
    _, report = run(fake, [ROW], decisions)
    assert report.taken_out == ()
    assert len(fake.comments) == 1
    assert len(fake.issues) == 3


@pytest.mark.parametrize(("item_id", "action", "note", "said"), [
    ("P01", "settled", "Finance confirmed the price.", SETTLED),
    ("P01", "settled", "", "It was settled on the approval page."),
    ("P01", "not_a_problem", "Page 720 gives the date.",
     "It was marked as not a problem on the approval page. Reason: Page 720 gives the date."),
    ("R01", "leave_out", "The city withdrew it.",
     "It was left out on the approval page. Reason: The city withdrew it."),
])
def test_an_item_that_left_the_plan_says_what_happened_and_that_it_can_be_closed(item_id, action, note, said):
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    kept = [item for item in (ROW, QUESTION) if item.id != item_id]
    run(fake, kept, with_choice(decisions, item_id, action, note))
    assert said_on(fake, item_id) == [f"{GONE} {said} {CLOSE_IT}"]


@pytest.mark.parametrize("item_id", ["P01", "R02"])
def test_an_item_nobody_has_decided_on_again_is_not_called_finished(item_id):
    fake = FakeJira()
    decisions, _ = run(fake, [WAITING, QUESTION])
    run(fake, [item for item in (WAITING, QUESTION) if item.id != item_id], decisions)
    assert said_on(fake, item_id) == [f"{GONE} {TAKEN_BACK}"]


def test_an_item_the_papers_no_longer_give_says_so():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    run(fake, [], with_choice(with_choice(decisions, "R01", "change", "Shorter"), "P01", "ask"))
    said = f"{GONE} It is no longer in the list that was read from the documents. {CLOSE_IT}"
    assert (said_on(fake, "R01"), said_on(fake, "P01")) == ([said], [said])


def test_an_item_that_is_out_of_the_plan_for_another_reason_says_so_once_more():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    decisions, _ = run(fake, [ROW], decisions)
    settled = with_choice(decisions, "P01", "settled", "Finance confirmed the price.")
    decisions, report = run(fake, [ROW], settled)
    assert report.taken_out == ("P01",)
    assert run(fake, [ROW], decisions)[1].taken_out == ()
    corrected = with_choice(decisions, "P01", "settled", "The vendor confirmed the price.")
    run(fake, [ROW], corrected)
    assert said_on(fake, "P01") == [
        f"{GONE} {TAKEN_BACK}", f"{GONE} {SETTLED} {CLOSE_IT}",
        f"{GONE} It was settled on the approval page. Reason: The vendor confirmed the price. {CLOSE_IT}"]


def test_an_item_that_comes_back_into_the_plan_says_so_once():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    decisions, _ = run(fake, [QUESTION], decisions)
    fake.down = {"comment": 403}
    decisions, report = run(fake, [ROW, QUESTION], decisions)
    assert (report.updated, report.failed[0][0]) == ((), "R01")
    assert "comment" in report.failed[0][1]
    fake.down = {}
    decisions, report = run(fake, [ROW, QUESTION], decisions)
    assert report.updated == ("R01",)
    run(fake, [m.replace(ROW, due="2027-01-20"), QUESTION], decisions)
    assert said_on(fake, "R01")[1:] == ["Back in the approved plan."]


@pytest.mark.parametrize(("item_id", "said"), [
    ("R01", "Back in the approved plan. This task is closed. Open it again if the work is still to be done."),
    ("P01", "Back in the approved plan. This task is closed. Open it again."),
])
def test_a_closed_task_that_comes_back_into_the_plan_asks_to_be_opened(item_id, said):
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    decisions, _ = run(fake, [item for item in (ROW, QUESTION) if item.id != item_id], decisions)
    fake.states = {fake.key(item_id): "done"}
    run(fake, [ROW, QUESTION], decisions)
    assert said_on(fake, item_id)[1:] == [said]


def test_an_answer_says_once_that_the_question_can_be_closed():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    fake.down = {"comment": 403}
    decisions, report = run(fake, [ROW, ANSWERED], decisions)
    assert (report.updated, report.failed[0][0]) == ((), "P01")
    fake.down = {}
    decisions, report = run(fake, [ROW, ANSWERED], decisions)
    assert report.updated == ("P01",)
    decisions, _ = run(fake, [ROW, ANSWERED], decisions)
    run(fake, [ROW, m.replace(ANSWERED, due="2027-01-12")], decisions)
    assert said_on(fake, "P01") == [f"Answered on the approval page. {CLOSE_IT}"]
    assert fake.states == {}


def test_a_question_answered_before_it_was_ever_sent_can_be_closed_too():
    fake = FakeJira()
    fake.down = {"comment": 403}
    decisions, report = run(fake, [ROW, ANSWERED])
    assert (report.created, report.failed[0][0]) == (("R01",), "P01")
    fake.down = {}
    decisions, _ = run(fake, [ROW, ANSWERED], decisions)
    run(fake, [ROW, ANSWERED], decisions)
    assert said_on(fake, "P01") == [f"Answered on the approval page. {CLOSE_IT}"]
    assert len(fake.issues) == 3


def test_a_question_that_is_already_closed_is_not_asked_to_be_closed():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    fake.states = {fake.key("P01"): "done"}
    decisions, _ = run(fake, [ROW, ANSWERED], decisions)
    run(fake, [ROW], with_choice(decisions, "P01", "settled"))
    assert said_on(fake, "P01") == [
        f"Answered on the approval page. {FREE}", f"{GONE} It was settled on the approval page. {FREE}"]


@pytest.mark.parametrize(("state", "ending"), [("to do", ""), ("done", " This task is closed. Open it again.")])
def test_an_answered_question_that_is_opened_again_says_that_it_needs_an_answer(state, ending):
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, ANSWERED])
    fake.states = {fake.key("P01"): state}
    decisions, _ = run(fake, [ROW, QUESTION], decisions)
    run(fake, [ROW, m.replace(QUESTION, due="2027-01-12")], decisions)
    assert said_on(fake, "P01")[1:] == [f"Open again on the approval page. It still needs an answer.{ending}"]


HOLDS = m.replace(ANSWERED, amendments=(Amendment("P01"),))
SIGNED = m.replace(ANSWERED, amendments=(Amendment("P01", "2027-01-20"),))


@pytest.mark.parametrize("later", [SIGNED, ANSWERED])
def test_an_answer_says_again_where_it_stands_once_no_signature_is_missing_any_more(later):
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    decisions, _ = run(fake, [ROW, HOLDS], decisions)
    decisions, _ = run(fake, [ROW, later], decisions)
    run(fake, [ROW, later], decisions)
    assert said_on(fake, "P01") == [UNSIGNED, f"Answered on the approval page. {CLOSE_IT}"]


STANDS = {  # how a question can stand: its place in the plan, the decision, and what the last comment has to say then
    "taken back": (None, None, f"{GONE} {TAKEN_BACK}"),
    "settled": (None, "settled", f"{GONE} {SETTLED} {CLOSE_IT}"),
    "no problem": (None, "not_a_problem", f"{GONE} It was marked as not a problem on the approval page. "
                                          f"Reason: Finance confirmed the price. {CLOSE_IT}"),
    "answered": (ANSWERED, "answered", f"Answered on the approval page. {CLOSE_IT}"),
    "signed": (SIGNED, "answered", f"Answered on the approval page. {CLOSE_IT}"),
    "not signed": (HOLDS, "answered", UNSIGNED),
}


@pytest.mark.parametrize(("before", "now"), list(permutations(STANDS, 2)))
def test_the_last_comment_on_a_question_is_true_whatever_was_decided_before(before, now):
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    for stand in (before, now):
        item, action, _ = STANDS[stand]
        chosen = with_choice(decisions, "P01", action, "Finance confirmed the price.")
        decisions, _ = run(fake, [ROW, *([item] if item else [])], chosen)
    assert said_on(fake, "P01")[-1].removeprefix("Back in the approved plan. ") == STANDS[now][2]


@pytest.mark.parametrize("before", STANDS)
def test_a_question_that_is_asked_again_never_keeps_an_old_word_on_its_task(before):
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    item, action, _ = STANDS[before]
    decisions, _ = run(fake, [ROW, *([item] if item else [])], with_choice(decisions, "P01", action, "Settled by email."))
    run(fake, [ROW, QUESTION], with_choice(decisions, "P01", "ask"))
    again = "Open again on the approval page. It still needs an answer." if item else "Back in the approved plan."
    assert said_on(fake, "P01")[-1] == again
