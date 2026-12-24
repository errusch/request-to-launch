import json
from dataclasses import replace
from datetime import datetime

import pytest

from request_to_launch import models as m
from request_to_launch import sync
from request_to_launch.salesforce import DealStatus, SalesforceError, WonDeal
from request_to_launch.store import DealFolder

from .fakes import FakeJira, FakeSales, central_time  # noqa: F401
from .test_plan import QUOTE, decided, findings, problem, requirement
from .test_send import DEAL

MONDAY = datetime.fromisoformat("2026-12-21T08:00:00-06:00")
EPIC_URL = "https://example.atlassian.net/browse/LAUNCH-1"
CHOICES = decided(R01="approve", P01="ask")


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "deal.json").write_text(json.dumps(DEAL.to_json()))
    made = DealFolder(tmp_path)
    made.save_findings(findings([requirement(problems=("P01",)), requirement("R02")], [problem()]))
    made.save_decisions(CHOICES)
    return made


@pytest.fixture
def jira():
    return FakeJira()


@pytest.fixture
def sent(folder, jira):
    """A plan that is already in Jira: the epic is 1, the requirement is 2, its question is 3."""
    sync.send(folder, jira.client(), None, MONDAY)
    return folder


def at(day, hour=8, month=1):
    """A day in 2027, after the plan was sent in December."""
    return MONDAY.replace(year=2027, month=month, day=day, hour=hour)


def planned(row_id, due, **changes):
    return requirement(row_id, due=m.Due(kind="planned", date=due), **changes)


def test_a_send_puts_the_plan_in_jira_and_links_it_to_the_deal(folder, jira):
    sales = FakeSales("006A")
    said = sync.send(folder, jira.client(), sales, MONDAY)
    assert said.complete
    assert said.lines == (
        f"Jira: 2 added. {EPIC_URL}",
        "1 requirement is not decided yet, so it is not in the plan.",
        "Salesforce: the deal now links to the plan and says Plan sent.",
    )
    assert sales.updates == [("006A", DealStatus(EPIC_URL, "Plan sent", 1, None, None))]
    assert folder.deal().salesforce_id == "006A"
    assert set(folder.decisions().sent) == {"EPIC", "R01", "P01"}
    assert "https://example.my.salesforce.com/006A" in str(jira.issues["LAUNCH-1"]["fields"]["description"])


def test_an_item_that_was_sent_and_then_undone_is_not_said_to_be_missing_from_jira(folder, jira):
    folder.save_decisions(decided(R01="approve", R02="approve"))
    sync.send(folder, jira.client(), None, MONDAY)
    folder.save_decisions(folder.decisions().without_item("R02", "Eric", "t"))
    for _ in range(2):  # the second send has nothing left to do
        said = sync.send(folder, jira.client(), None, MONDAY)
        assert said.lines[1:3] == ("1 requirement is not decided yet, so it is not in the plan.",
                                   "1 question is not decided yet, so it is not in the plan.")
    assert jira.key("R02")


def test_work_that_waits_for_a_decision_is_sent_once_and_linked_when_the_question_is_asked(folder, jira):
    folder.save_decisions(decided(R01="approve", R02="approve"))
    assert sync.send(folder, jira.client(), None, MONDAY).lines[0] == f"Jira: 2 added. {EPIC_URL}"
    assert sync.send(folder, jira.client(), None, MONDAY).lines[0] == f"Jira: 2 unchanged. {EPIC_URL}"
    assert jira.links == []
    folder.save_decisions(CHOICES)
    sync.send(folder, jira.client(), None, MONDAY)
    assert jira.links == [(jira.key("P01"), jira.key("R01"))]


def test_a_task_due_before_what_it_comes_after_is_pointed_out_after_the_send(folder, jira):
    folder.save_findings(findings([planned("R01", "2027-04-05"), planned("R02", "2027-03-01", depends_on=("R01",))]))
    folder.save_decisions(decided(R01="approve", R02="approve"))
    said = sync.send(folder, jira.client(), None, MONDAY)
    assert said.complete
    assert said.lines[1] == ('"R02 Get insurance approved" is due March 1, 2027, but it comes after '
                             '"R01 Get insurance approved", which is due April 5, 2027.')


def test_work_that_the_papers_only_limit_by_a_later_event_does_not_run_backwards(folder, jira):
    """The needs are gathered "prior to deployment", and the findings are due before testing starts."""
    prior = m.Due(kind="from_event", event="go_live", days=0, source=QUOTE)
    folder.save_findings(findings([requirement("R03", due=prior, ready_by="testing"), requirement(
        "R04", due=m.Due(kind="none"), ready_by="testing", depends_on=("R03",))]))
    choices = decided(R03="approve", R04="approve")
    folder.save_decisions(choices.with_event("testing", "2027-03-01").with_event("go_live", "2027-04-05"))
    said = sync.send(folder, jira.client(), None, MONDAY)
    assert said.lines[1:] == (sync.NO_SALESFORCE,)
    assert {jira.issues[jira.key(name)]["fields"]["duedate"] for name in ("R03", "R04")} == {"2027-03-01"}


def test_a_task_that_only_lacks_a_link_or_a_comment_is_not_called_unsent(folder, jira):
    folder.save_decisions(CHOICES)
    jira.down_after_bulk = {"issueLink": 403}
    said = sync.send(folder, jira.client(), None, MONDAY)
    assert not said.complete
    assert said.lines[1].startswith("Only partly sent: R01. It is in Jira, but not linked to what blocks it. ")
    jira.down = {"comment": 403}
    folder.save_decisions(folder.decisions().without_item("P01", "Eric", "t"))
    said = sync.send(folder, jira.client(), None, MONDAY)
    assert said.lines[1].startswith(
        "Only partly sent: P01. It is in Jira, but the comment that it left the plan is missing. ")


def test_a_plan_without_any_date_says_so_right_after_the_send(folder, jira):
    folder.save_decisions(m.Decisions(items=CHOICES.items))
    said = sync.send(folder, jira.client(), None, MONDAY)
    assert said.lines[1:-1] == ("1 requirement is not decided yet, so it is not in the plan.",
                                "None of the 2 open items has a date. Set the plan dates on the approval page.")
    folder.save_decisions(folder.decisions().with_event("work_start", "2027-01-11"))
    assert not any("has a date" in line for line in sync.send(folder, jira.client(), None, MONDAY).lines)


def test_nothing_approved_stops_before_anything_is_sent(folder, jira):
    folder.save_decisions(m.Decisions())
    with pytest.raises(sync.SyncError, match="launch review"):
        sync.send(folder, jira.client(), FakeSales("006A"), MONDAY)
    assert jira.writes == []


def test_a_decision_made_while_the_plan_is_being_sent_is_kept(folder, jira):
    write = jira.write

    def click(method, path, body):
        if path == "issue/bulk":
            choice = m.Decision(action="leave_out", by="Eric", at="t", note="Not ours")
            folder.save_decisions(folder.decisions().with_item("R02", choice))
        return write(method, path, body)

    jira.write = click
    sync.send(folder, jira.client(), None, MONDAY)
    kept = folder.decisions()
    assert set(kept.items) == {"R01", "P01", "R02"}
    assert set(kept.sent) == {"EPIC", "R01", "P01"}


def test_a_deal_salesforce_does_not_know_stops_before_anything_is_sent(folder, jira):
    with pytest.raises(sync.SyncError, match="--make-deal"):
        sync.send(folder, jira.client(), FakeSales(), MONDAY)
    assert jira.writes == []


def test_the_deal_is_only_made_when_asked_for(folder, jira):
    sales = FakeSales()
    sync.send(folder, jira.client(), sales, MONDAY, make_deal=True)
    assert sales.made == [(DEAL.title, "2026-12-21")]
    assert folder.deal().salesforce_id == "006NEW"


def test_without_salesforce_the_plan_still_goes_to_jira_and_says_so(folder, jira):
    said = sync.send(folder, jira.client(), None, MONDAY)
    assert said.lines[-1] == "Salesforce is not connected, so the deal there did not change. Run: launch connect salesforce"


def test_a_change_salesforce_refuses_never_hides_what_went_to_jira(folder, jira):
    sales = FakeSales("006A")
    sales.refusal = SalesforceError("Salesforce refused: no access (INSUFFICIENT_ACCESS).")
    said = sync.send(folder, jira.client(), sales, MONDAY)
    assert not said.complete
    assert said.lines == (
        f"Jira: 2 added. {EPIC_URL}",
        "1 requirement is not decided yet, so it is not in the plan.",
        "The deal in Salesforce did not change. Salesforce refused: no access (INSUFFICIENT_ACCESS).",
    )


def test_a_change_salesforce_refuses_never_hides_what_is_at_risk(sent, jira):
    sent.save_salesforce_id("006A")
    sales = FakeSales()
    sales.refusal = SalesforceError("Salesforce did not answer.")
    said = sync.morning(sent, jira.client(), sales, at(5))
    assert not said.complete
    assert said.lines[1].startswith("Mon Jan 11, 4 business days left: ")
    assert said.lines[-1] == "The deal in Salesforce did not change. Salesforce did not answer."


def test_what_jira_refused_is_listed_and_the_send_is_not_complete(folder, jira):
    jira.refuse = {"R01": "Date is in the past"}
    said = sync.send(folder, jira.client(), None, MONDAY)
    assert not said.complete
    assert "Not sent: R01. duedate: Date is in the past" in said.lines


def test_the_morning_note_goes_on_the_epic_and_the_deal(sent, jira):
    sales = FakeSales()
    sent.save_salesforce_id("006A")
    said = sync.morning(sent, jira.client(), sales, at(5))
    note = list(jira.notes.values())[-1]
    assert note == [
        "Morning check for Laserfiche document management system, Tuesday, January 5, 2027",
        "Mon Jan 11, 4 business days left: Support is included and charged (LAUNCH-3). The vendor must act. "
        "An answer is needed. It blocks 1 requirement.",
        "Fri Jan 15, 8 business days left: Get insurance approved (LAUNCH-2). The vendor must act. "
        "It waits for an answer to LAUNCH-3.",
        "1 requirement is not decided yet, so it is not in the plan.",
    ]
    assert list(said.lines[:4]) == note
    assert jira.comments[-1][0] == "LAUNCH-1"
    assert sales.updates == [("006A", DealStatus(EPIC_URL, "At risk", 1, "2027-01-11", "The vendor"))]


def test_the_deal_gets_the_earliest_date_at_risk_and_who_has_to_act_on_that_one(folder, jira):
    rows = [planned("R01", "2027-03-01", problems=("P01",)), planned("R02", "2027-01-25", owner="customer")]
    folder.save_findings(findings(rows, [problem(level="before_launch")]))
    folder.save_decisions(decided(R01="approve", R02="approve", P01="ask"))
    sales = FakeSales("006A")
    sync.send(folder, jira.client(), sales, MONDAY)
    said = sync.morning(folder, jira.client(), sales, at(9, month=2))
    assert said.lines[1].startswith("Mon Jan 25") and said.lines[2].startswith("Fri Feb 12")
    assert sales.updates[-1][1] == DealStatus(EPIC_URL, "At risk", 1, "2027-01-25", "The customer (Risk Manager)")


def test_the_deal_only_says_launched_when_everything_is_decided_and_written_down(sent, jira):
    sales = FakeSales()
    sent.save_salesforce_id("006A")
    jira.states = {"LAUNCH-2": "done", "LAUNCH-3": "done"}
    written = m.Decision(action="answered", by="Eric", at="t", answer=m.Answer("Included", "Vendor", "2027-01-08", "email"))
    for choices, status in [
        (CHOICES, "At risk"),  # P01 is closed in Jira, but its answer is late until it is written down
        (CHOICES.with_item("P01", written), "Plan sent"),
        (CHOICES.with_item("R02", m.Decision(action="leave_out", by="Eric", at="t", note="Not ours")), "At risk"),
        (CHOICES.with_item("P01", written).with_item("R02", m.Decision(action="leave_out", by="Eric", at="t")), "Launched"),
    ]:
        sent.save_decisions(choices)
        sync.morning(sent, jira.client(), sales, at(20))
        assert sales.updates[-1][1].status == status
        assert sync.record(sent, jira.client(), at(20)).lines[0].endswith("Ready to launch.") is (status == "Launched")


def test_a_plan_sent_before_salesforce_was_connected_says_how_to_link_it(sent, jira):
    sales = FakeSales("006A")
    assert sync.morning(sent, jira.client(), sales, at(5)).lines[-1].endswith("Send it again to link it.")
    assert sales.updates == []


def test_a_second_look_on_the_same_day_rewrites_the_note(sent, jira):
    for day, hour in [(5, 8), (5, 13), (6, 8)]:
        sync.morning(sent, jira.client(), None, at(day, hour))
    assert len(jira.notes) == 2
    assert sent.decisions().sent["NOTE"].mark == "2027-01-06"


def test_what_jira_says_is_kept_for_the_approval_page(sent, jira):
    jira.states = {"LAUNCH-2": "done", "LAUNCH-3": "working"}
    jira.history = {"LAUNCH-2": ("Dana Lee", "2027-01-05T15:00:00.000+0000")}
    sync.morning(sent, jira.client(), None, at(6))
    board = sent.board()
    assert (board.site, board.at) == ("example.atlassian.net", "2027-01-06T08:00:00-06:00")
    assert board.items == {
        "R01": m.Progress(True, True, "Dana Lee", "2027-01-05T15:00:00+00:00"), "P01": m.Progress(False, True)}


def test_a_question_closed_in_jira_without_a_written_answer_is_named(sent, jira):
    jira.states = {"LAUNCH-3": "done"}
    said = sync.morning(sent, jira.client(), None, at(5))
    assert "LAUNCH-3 is done in Jira, but its answer is not written down on the approval page." in said.lines


def test_a_question_closed_in_jira_stays_open_until_its_answer_is_written_down(folder, jira):
    folder.save_findings(findings([planned("R01", "2027-02-01", problems=("P01",))], [problem()]))
    sync.send(folder, jira.client(), None, MONDAY)
    jira.states = {"LAUNCH-3": "done"}
    said = "\n".join(sync.morning(folder, jira.client(), None, at(13)).lines)
    assert "Support is included and charged (LAUNCH-3). The person who approves the plan must act." in said
    assert "It is done in Jira. Its answer has to be written down on the approval page. It blocks 1 requirement." in said
    assert "Nothing is late or at risk" not in said
    assert "Open question: Support is included and charged" in sync.record(folder, jira.client(), at(13)).lines


def change(**changes):
    return m.Decision(action="change", by="Eric", at="t", changes=changes)


def test_a_launch_test_that_changed_after_its_task_was_done_has_to_pass_again(sent, jira):
    jira.states = {"LAUNCH-2": "done"}
    jira.history = {"LAUNCH-2": ("Dana Lee", "2027-01-05T15:00:00.000+0000")}
    assert "1 of 1 requirements passed" in sync.record(sent, jira.client(), at(5, 12)).lines[0]

    harder = change(test="500 people sign in at once.")
    sent.save_decisions(replace(sent.decisions(), items={**CHOICES.items, "R01": harder}))
    sync.send(sent, jira.client(), None, at(6))
    [said] = [words for key, words in jira.comments if key == "LAUNCH-2"]
    assert said == ("The requirement or its launch test changed after this task was closed. "
                    "Open it again and close it when the new test passes.")
    record = sync.record(sent, jira.client(), at(7)).lines
    assert record[0] == "0 of 1 requirements passed. Not ready to launch."
    assert "LAUNCH-2 is done in Jira, but its launch test changed after that. It has to pass again." in record
    assert sent.board().items["R01"].done  # what Jira says is kept as it is

    jira.history = {"LAUNCH-2": ("Dana Lee", "2027-01-08T15:00:00.000+0000")}
    assert "1 of 1 requirements passed" in sync.record(sent, jira.client(), at(9)).lines[0]


def test_a_new_date_does_not_undo_a_test_that_passed(sent, jira):
    jira.states = {"LAUNCH-2": "done"}
    jira.history = {"LAUNCH-2": ("Dana Lee", "2027-01-05T15:00:00.000+0000")}
    due = m.Due(kind="stated", date="2027-02-03").to_json()
    sent.save_decisions(replace(sent.decisions(), items={**CHOICES.items, "R01": change(due=due)}))
    assert "1 updated" in " ".join(sync.send(sent, jira.client(), None, at(6)).lines)
    assert [key for key, _ in jira.comments] == []
    assert "1 of 1 requirements passed" in sync.record(sent, jira.client(), at(7)).lines[0]


def test_the_launch_record_says_what_passed_and_who_marked_it(sent, jira, central_time):  # noqa: F811
    jira.states = {"LAUNCH-2": "done"}
    jira.history = {"LAUNCH-2": ("Dana Lee", "2027-01-14T15:00:00.000+0000")}
    said = sync.record(sent, jira.client(), at(15))
    assert said.lines == (
        "1 of 1 requirements passed. Not ready to launch.",
        "1 requirement is not decided yet, so it is not in the plan.",
        "Open question: Support is included and charged",
        "Passed: Get insurance approved. Marked done in Jira by Dana Lee on January 14, 2027.",
    )
    sync.record(sent, jira.client(), at(16))
    assert list(jira.notes.values()) == [list(said.lines)]  # one record, rewritten


@pytest.mark.parametrize("step", [sync.record, lambda *given: sync.morning(given[0], given[1], None, given[2])])
def test_a_plan_that_was_never_sent_has_nothing_to_look_at(folder, jira, step):
    with pytest.raises(sync.SyncError, match="launch send"):
        step(folder, jira.client(), MONDAY)


def test_won_deals_that_wait_for_a_plan_are_listed():
    sales = FakeSales(won=[WonDeal("006A", "Laserfiche system", "Cooper City", "87955.25", "2027-01-04"),
                           WonDeal("006B", "Scale house software", None, None, "2027-01-02")])
    assert sync.won(sales).lines == (
        "2 won deals have no launch plan yet.",
        "Laserfiche system for Cooper City, $87,955.25, closed 2027-01-04 (006A)",
        "Scale house software, closed 2027-01-02 (006B)",
    )
    assert sync.won(FakeSales()).lines == ("No won deal is waiting for a launch plan.",)
