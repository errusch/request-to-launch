import json

import pytest

from request_to_launch import models as m
from request_to_launch import send
from request_to_launch.jira import JiraError
from request_to_launch.plan import Amendment, PlanItem

from .fakes import FakeJira

DEAL = m.Deal(id="cooper-city", title="Laserfiche document management system", customer="Cooper City, Florida",
              vendor="Global Solutions Group", value="87955.25", source_url="https://example.com/packet.pdf",
              documents=(m.Document("contract", "Contract", "pdf/contract.pdf", 712),))
QUOTE = m.Source("contract", 716, "no later than ten (10) days prior")
PROMISE = m.Source("proposal", 770, "we will\nprovide proof")
ROW = PlanItem(
    id="R01", kind="requirement", title="Get insurance approved", state="ready", owner="both", owner_role="Risk Manager",
    due="2027-01-15", due_origin="calculated", due_reason="10 days before work starts", sources=(QUOTE, PROMISE, QUOTE),
    test="Passes when the city approves it", evidence="Approval email", needs="The insurance form")
QUESTION = PlanItem(
    id="P01", kind="question", title="Support is included and charged", state="open", owner="vendor", owner_role=None,
    due="2027-01-11", due_origin="planned", due_reason="Needed by kickoff", sources=(QUOTE,), question="Which is right?")
WAITING = m.replace(ROW, id="R02", state="waiting", waits_for=("P01",))
ANSWERED = m.replace(QUESTION, state="answered", answer="It is included")
NOW = "2026-12-22T09:00:00"


def run(fake, items, decisions=None, saved=None):
    saves = saved if saved is not None else []
    return send.send_plan(fake.client(), DEAL, items, decisions or m.Decisions(), saves.append, NOW)


def words(fields):
    """All the text of a description, one line per block."""
    def inside(node):
        return node.get("text", "") + "".join(inside(child) for child in node.get("content", []))
    return [inside(block) for block in fields["description"]["content"]]


def test_a_requirement_becomes_a_task_with_its_test_and_pages():
    fields = send.fields_for(ROW, DEAL, "LAUNCH-1", "2", "LAUNCH")
    assert fields["summary"] == "R01 Get insurance approved"
    assert fields["labels"] == ["rtl-cooper-city-r01", "requirement", "owner-both"]
    assert (fields["duedate"], fields["parent"], fields["issuetype"]) == ("2027-01-15", {"key": "LAUNCH-1"}, {"id": "2"})
    assert words(fields) == [
        "Owner: The customer and the vendor", "Role: Risk Manager",
        "Passes when: the city approves it", "Keep: Approval email", "Signed off by: Not named in the documents",
        "Customer supplies: The insurance form", "Due: January 15, 2027. 10 days before work starts.",
        "no later than ten (10) days prior", "Contract, page 716", "we will provide proof", "Vendor's proposal, page 770"]
    assert "https://example.com/packet.pdf#page=716" in json.dumps(fields)


def test_a_quote_from_a_background_paper_is_named_as_one():
    report = m.Source("background", 709, "Scanning of old documents is not included")
    fields = send.fields_for(m.replace(QUESTION, sources=(QUOTE, report)), DEAL, "LAUNCH-1", "10002")
    assert "Background document, page 709" in words(fields)


def test_the_papers_are_called_what_the_deal_calls_them():
    report = m.Source("background", 709, "Scanning of old documents is not included")
    deal = m.replace(DEAL, documents=(m.Document("background", "City staff report", "pdf/report.pdf", first_page=708),))
    line = m.Line(id="R01.1", text="Scan nothing.", trail="kept", test="t", signed=(report,))
    lines = (line, m.replace(line, id="R01.2", signed=(QUOTE,)))
    question, row = m.replace(QUESTION, sources=(report,)), m.replace(ROW, lines=lines)
    assert "City staff report, page 709" in words(send.fields_for(question, deal, "LAUNCH-1", "2"))
    assert "(City staff report page 709)" in words(send.fields_for(row, deal, "LAUNCH-1", "2"))[-1]


def test_a_quoted_table_row_keeps_its_cells_apart():
    row = m.Source("contract", 761, "Support $6,798.00 Year 2 Total $23,344.95",
                   rows=(("Support", "$6,798.00"), ("Year 2 Total", "$23,344.95")))
    fields = send.fields_for(m.replace(ROW, sources=(row,)), DEAL, "LAUNCH-1", "10002")
    [quoted] = [block for block in fields["description"]["content"] if block["type"] == "blockquote"]
    assert [line["content"][0]["text"] for line in quoted["content"]] == ["Support | $6,798.00", "Year 2 Total | $23,344.95"]


def test_a_paper_with_its_own_address_is_opened_there():
    bid = m.Document("proposal", "Vendor's proposal", "pdf/proposal.pdf", first_page=764, url="https://example.com/bid.pdf")
    deal = m.replace(DEAL, documents=(bid, m.Document("contract", "Contract", "pdf/contract.pdf", first_page=712)))
    assert send.page_url(deal, PROMISE) == "https://example.com/bid.pdf#page=7"
    assert send.page_url(deal, QUOTE) == "https://example.com/packet.pdf#page=716"


def test_a_requirement_with_several_lines_shows_them_as_a_list_with_links():
    lines = (m.Line(id="R01.1", text="File the certificate.", trail="kept", test="t", signed=(QUOTE,), promised=(PROMISE,)),
             m.Line(id="R01.2", text="Renew it each year.", trail="kept", test="t", signed=(QUOTE,)))
    fields = send.fields_for(m.replace(ROW, lines=lines), DEAL, "LAUNCH-1", "2", "LAUNCH")
    assert words(fields)[-1] == ("R01.1 File the certificate. (Contract page 716, Vendor's proposal page 770)"
                                 "R01.2 Renew it each year. (Contract page 716)")
    assert "What it covers" in words(fields)
    assert "https://example.com/packet.pdf#page=770" in json.dumps(fields)


def test_several_questions_about_one_subject_become_a_list():
    many = m.replace(QUESTION, question="How many records are there? How big are they? Who can export them?")
    several, single = (send.fields_for(q, DEAL, "LAUNCH-1", "2")["description"]["content"][0] for q in (many, QUESTION))
    assert (several["type"], len(several["content"]), single["type"]) == ("bulletList", 3, "paragraph")
    assert several["content"][1]["content"][0]["content"][0]["text"] == "How big are they?"


def test_a_question_shows_its_answer_right_under_it_once_there_is_one():
    fields = send.fields_for(QUESTION, DEAL, "LAUNCH-1", "2", "LAUNCH")
    assert words(fields)[:3] == [
        "Which is right?", "Who answers: The vendor", "Answer needed by: January 11, 2027. Needed by kickoff."]
    assert fields["labels"] == ["rtl-cooper-city-p01", "question", "owner-vendor", "date-planned"]
    given = m.replace(QUESTION, answer="It is included", answered_by="Vendor on January 8, 2027. Written down here: email.")
    assert words(send.fields_for(given, DEAL, "LAUNCH-1", "2", "LAUNCH"))[:4] == [
        "Which is right?", "Answer: It is included", "Answered by: Vendor on January 8, 2027. Written down here: email.",
        "Answer needed by: January 11, 2027. Needed by kickoff."]


def test_work_that_waits_for_a_decision_names_every_question():
    item = m.replace(WAITING, waits_for=("P01", "P02"), undecided=("Support is included and charged", "No go-live date"))
    assert words(send.fields_for(item, DEAL, "LAUNCH-1", "2", "LAUNCH"))[:3] == [
        "It waits for a decision on: Support is included and charged", "It waits for a decision on: No go-live date",
        "Owner: The customer and the vendor"]


def test_work_that_waits_for_an_amendment_names_the_answer_behind_it():
    item = m.replace(ROW, state="waiting", amendments=(Amendment("P01"), Amendment("P02", "2027-01-20")))
    assert words(send.fields_for(item, DEAL, "LAUNCH-1", "2", "LAUNCH"))[:3] == [
        "It waits for a signed amendment. The answer to P01 changes the contract.",
        "The answer to P02 changes the contract. The amendment was signed on January 20, 2027.",
        "Owner: The customer and the vendor"]


@pytest.mark.parametrize(("signed_on", "said"), [
    (None, "This answer changes the contract. It needs a signed amendment."),
    ("2027-01-20", "This answer changes the contract. The amendment was signed on January 20, 2027."),
])
def test_an_answer_that_changes_the_contract_says_whether_the_amendment_is_signed(signed_on, said):
    item = m.replace(ANSWERED, amendments=(Amendment("P01", signed_on),))
    assert words(send.fields_for(item, DEAL, "LAUNCH-1", "2", "LAUNCH"))[1:3] == ["Answer: It is included", said]


def test_a_task_without_a_date_says_why_and_a_long_title_is_cut():
    item = m.replace(ROW, title="word " * 100, due=None, due_origin="waiting", due_reason="Work has no start date")
    fields = send.fields_for(item, DEAL, "LAUNCH-1", "2", "LAUNCH")
    assert "duedate" not in fields
    assert "Due: No date yet. Work has no start date." in words(fields)
    assert len(fields["summary"]) < 255


@pytest.mark.parametrize(("item", "labels"), [
    (ROW, []), (WAITING, ["waiting"]),
    (m.replace(WAITING, amendments=(Amendment("P02"),)), ["waiting", "needs-amendment"]),
    (m.replace(ANSWERED, due_origin="none", amendments=(Amendment("P01"),)), ["needs-amendment"]),
    (m.replace(ANSWERED, due_origin="none", amendments=(Amendment("P01", "2027-01-20"),)), []),
])
def test_the_labels_say_what_waits_and_what_needs_a_signature(item, labels):
    assert send.fields_for(item, DEAL, "LAUNCH-1", "2", "LAUNCH")["labels"][3:] == labels


def test_the_first_send_creates_the_epic_the_tasks_and_the_links():
    fake, saves = FakeJira(), []
    decisions, report = run(fake, [ROW, WAITING, QUESTION], saved=saves)
    assert report.created == ("R01", "R02", "P01")
    assert report.failed == ()
    assert report.epic_url == "https://example.atlassian.net/browse/LAUNCH-1"
    assert fake.links == [(fake.key("P01"), fake.key("R02"))]
    assert set(saves[0].sent) == {"EPIC"}
    assert saves[-1] == decisions
    assert decisions.sent["R02"] == m.Sent(fake.key("R02"), NOW, "10053", WAITING.mark(), WAITING.proof())


PLANNED = m.Decisions(events={"kickoff": "2027-01-11", "go_live": "2027-04-12"})
SALESFORCE = "https://example.my.salesforce.com/006A"


def epic(fake):
    return words(fake.issues["LAUNCH-1"]["fields"])


def test_the_epic_shows_the_parties_the_dates_and_the_deal():
    fake = FakeJira()
    send.send_plan(fake.client(), DEAL, [ROW], PLANNED, lambda _: None, NOW, deal_url=SALESFORCE)
    assert epic(fake) == [
        "Customer: Cooper City, Florida", "Vendor: Global Solutions Group",
        "Our plan dates, set on the approval page.", "Kickoff: January 11, 2027", "Go-live: April 12, 2027",
        "Deal in Salesforce", "Built from the documents of this deal."]


def test_the_epic_leaves_out_plan_dates_and_the_deal_when_there_are_none():
    fake = FakeJira()
    run(fake, [ROW])
    assert epic(fake) == ["Customer: Cooper City, Florida", "Vendor: Global Solutions Group",
                          "Built from the documents of this deal."]


def test_a_moved_date_or_a_new_deal_link_updates_the_epic_and_nothing_else():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW], PLANNED)
    fake.writes.clear()
    moved = decisions.with_event("go_live", "2027-05-03")
    after, _ = send.send_plan(fake.client(), DEAL, [ROW], moved, lambda _: None, NOW, deal_url=SALESFORCE)
    assert [(method, path) for method, path, _ in fake.writes] == [("PUT", "issue/LAUNCH-1")]
    assert "Go-live: May 3, 2027" in epic(fake) and "Deal in Salesforce" in epic(fake)
    fake.writes.clear()
    send.send_plan(fake.client(), DEAL, [ROW], after, lambda _: None, NOW, deal_url=SALESFORCE)
    assert fake.writes == []


def test_a_send_says_what_it_is_doing_while_it_works(caplog):
    caplog.set_level("INFO", logger="launch")
    fake = FakeJira()
    decisions, _ = run(fake, [WAITING, QUESTION])
    assert caplog.messages == ["Adding 2 tasks to Jira.", "Linking 1 task to what blocks it."]
    caplog.clear()
    run(fake, [m.replace(WAITING, due="2027-01-20"), QUESTION], decisions)
    assert caplog.messages == ["Updating 1 task in Jira.", "Linking 1 task to what blocks it."]


def test_sending_twice_changes_nothing():
    fake, saves = FakeJira(), []
    items = [ROW, WAITING, QUESTION]
    decisions, _ = run(fake, items)
    fake.writes.clear()
    again, report = run(fake, items, decisions, saves)
    assert (fake.writes, saves, again) == ([], [], decisions)
    assert (report.created, report.updated, report.unchanged) == ((), (), ("R01", "R02", "P01"))


def test_items_are_found_by_label_when_the_saved_keys_are_lost():
    fake = FakeJira()
    run(fake, [ROW, QUESTION])
    decisions, report = run(fake, [ROW, QUESTION])
    assert len(fake.issues) == 3
    assert (report.created, report.updated) == ((), ("R01", "P01"))
    assert decisions.sent["EPIC"].key == "LAUNCH-1"


def test_tasks_from_another_copy_of_the_plan_say_when_this_plan_leaves_them_out():
    fake = FakeJira()
    run(fake, [ROW, WAITING, QUESTION])
    decisions, report = run(fake, [ROW])
    assert (report.updated, report.taken_out) == (("R01",), ("R02", "P01"))
    assert decisions.sent["P01"].key == fake.key("P01")
    fake.writes.clear()
    assert run(fake, [ROW], decisions)[1].taken_out == ()
    assert fake.writes == []


def test_a_second_copy_that_stops_halfway_still_finds_the_other_tasks_later():
    fake, kept = FakeJira(), []
    run(fake, [ROW, WAITING, QUESTION])
    fake.down = {"issue/LAUNCH-1": 403}  # the epic cannot be changed
    with pytest.raises(JiraError):
        run(fake, [ROW], saved=kept)
    fake.down = {}
    _, report = run(fake, [ROW], kept[-1])
    assert (report.updated, report.taken_out) == (("R01",), ("R02", "P01"))


def test_a_partial_failure_keeps_what_worked_and_gives_the_reason():
    fake = FakeJira()
    fake.refuse = {"R01": "Bad date"}
    decisions, report = run(fake, [ROW, WAITING, QUESTION])
    assert report.created == ("R02", "P01")
    assert report.failed == (("R01", "duedate: Bad date"),)
    assert "R01" not in decisions.sent
    fake.refuse = {}
    _, report = run(fake, [ROW, WAITING, QUESTION], decisions)
    assert (report.created, report.unchanged) == (("R01",), ("R02", "P01"))


def test_a_requirement_is_linked_later_when_its_question_failed():
    fake = FakeJira()
    fake.refuse = {"P01": "Bad date"}
    decisions, _ = run(fake, [WAITING, QUESTION])
    assert fake.links == []
    fake.refuse = {}
    decisions, report = run(fake, [WAITING, QUESTION], decisions)
    assert fake.links == [(fake.key("P01"), fake.key("R02"))]
    assert run(fake, [WAITING, QUESTION], decisions)[1].unchanged == ("R02", "P01")


def test_work_that_waits_for_an_undecided_question_is_sent_only_once():
    fake = FakeJira()
    decisions, _ = run(fake, [WAITING])
    fake.writes.clear()
    _, report = run(fake, [WAITING], decisions)
    assert (fake.writes, report.unchanged) == ([], ("R02",))


def test_a_question_asked_later_is_linked_to_work_that_did_not_change():
    fake = FakeJira()
    decisions, _ = run(fake, [WAITING])
    fake.down = {"issueLink": 403}
    decisions, report = run(fake, [WAITING, QUESTION], decisions)
    assert [name for name, _ in report.failed] == ["R02"]
    fake.down = {}
    decisions, _ = run(fake, [WAITING, QUESTION], decisions)
    assert fake.links == [(fake.key("P01"), fake.key("R02"))]
    fake.writes.clear()
    assert run(fake, [WAITING, QUESTION], decisions)[1].unchanged == ("R02", "P01")
    assert fake.writes == []


def test_a_new_order_takes_away_the_old_link_and_leaves_everything_else():
    """A link somebody made by hand stays, and so does the link to a question that has its answer now."""
    fake, first, second = FakeJira(), ROW, m.replace(ROW, id="R03")
    third = m.replace(WAITING, comes_after=("R01",))
    decisions, _ = run(fake, [first, second, third, QUESTION])
    key = {name: fake.key(name) for name in ("P01", "R01", "R02", "R03")}
    assert fake.links == [(key["P01"], key["R02"]), (key["R01"], key["R02"])]
    fake.links.append((key["R03"], key["R01"]))
    now = m.replace(third, waits_for=(), comes_after=("R03",))
    decisions, _ = run(fake, [first, second, now, QUESTION], decisions)
    assert fake.links == [(key["P01"], key["R02"]), (key["R03"], key["R01"]), (key["R03"], key["R02"])]
    decisions, _ = run(fake, [first, second, m.replace(now, comes_after=()), QUESTION], decisions)
    assert fake.links == [(key["P01"], key["R02"]), (key["R03"], key["R01"])]


def test_an_old_link_that_jira_does_not_take_away_is_tried_again():
    fake, first, after = FakeJira(), ROW, m.replace(ROW, id="R03", comes_after=("R01",))
    decisions, _ = run(fake, [first, after])
    fake.down = {"issueLink/0": 403}
    decisions, report = run(fake, [first, m.replace(after, comes_after=())], decisions)
    assert ([name for name, _ in report.failed], len(fake.links)) == (["R03"], 1)
    fake.down = {}
    run(fake, [first, m.replace(after, comes_after=())], decisions)
    assert fake.links == []


def test_work_that_could_not_be_made_is_not_linked_when_its_question_goes_through():
    fake = FakeJira()
    fake.refuse = {"R02": "Bad date"}
    decisions, report = run(fake, [WAITING, QUESTION])
    assert (report.created, report.failed) == (("P01",), (("R02", "duedate: Bad date"),))
    fake.refuse = {}
    run(fake, [WAITING, QUESTION], decisions)
    assert fake.links == [(fake.key("P01"), fake.key("R02"))]


def test_work_that_could_not_be_updated_is_tried_again_when_its_question_goes_through():
    fake = FakeJira()
    decisions, _ = run(fake, [WAITING])
    moved = m.replace(WAITING, due="2027-01-20")
    fake.down = {fake.key("R02"): 400}
    decisions, report = run(fake, [moved, QUESTION], decisions)
    assert ([name for name, _ in report.failed], report.created) == (["R02"], ("P01",))
    fake.down = {}
    assert run(fake, [moved, QUESTION], decisions)[1].updated == ("R02",)
    assert fake.links == [(fake.key("P01"), fake.key("R02"))]


def test_a_create_that_timed_out_but_arrived_is_found_again():
    fake = FakeJira()
    fake.lost = {"issue", "issue/bulk"}
    decisions, report = run(fake, [ROW, QUESTION])
    assert report.created == ("R01", "P01")
    assert len(fake.issues) == 3
    assert [path for _, path, _ in fake.writes] == ["issue", "issue/bulk"]
    fake.lost = set()
    assert run(fake, [ROW, QUESTION], decisions)[1].unchanged == ("R01", "P01")


def test_new_items_are_not_made_twice_when_the_look_after_the_create_fails():
    fake, saves = FakeJira(), []
    fake.down_after_bulk = {"search/jql": 503}
    with pytest.raises(JiraError):
        run(fake, [ROW, QUESTION], saved=saves)
    fake.down, fake.down_after_bulk = {}, {}
    fake.hidden = {i["id"] for i in fake.issues.values()}  # search has not caught up yet
    decisions, report = run(fake, [ROW, QUESTION], saves[-1])
    assert (report.created, report.updated) == ((), ("R01", "P01"))
    assert len(fake.issues) == 3
    assert set(decisions.sent) == {"EPIC", "R01", "P01"}


def test_a_create_that_never_arrived_is_reported_not_repeated():
    fake = FakeJira()
    fake.down = {"issue/bulk": 503}
    decisions, report = run(fake, [ROW])
    assert report.failed == (("R01", send.NOT_SEEN),)
    assert fake.waits == [5, 15]
    assert set(decisions.sent) == {"EPIC"}


@pytest.mark.parametrize("status", [400, 503])
def test_without_an_epic_nothing_is_sent(status):
    fake = FakeJira()
    fake.down = {"issue": status}
    with pytest.raises(JiraError):
        run(fake, [ROW])
    assert fake.issues == {}


def test_a_refused_batch_is_reported_for_every_item():
    fake = FakeJira()
    fake.down = {"issue/bulk": 403}
    assert [name for name, _ in run(fake, [ROW, QUESTION])[1].failed] == ["R01", "P01"]


def test_a_changed_date_updates_one_task_and_keeps_labels_added_by_hand():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW, QUESTION])
    fake.issues[fake.key("R01")]["fields"]["labels"].append("my-own")
    fake.writes.clear()
    moved = m.replace(ROW, due="2027-01-20", due_origin="planned")
    decisions, report = run(fake, [moved, QUESTION], decisions)
    assert (report.updated, report.unchanged) == (("R01",), ("P01",))
    [(method, path, body)] = fake.writes
    assert (method, path) == ("PUT", f"issue/{fake.key('R01')}")
    assert body["fields"]["duedate"] == "2027-01-20"
    assert body["fields"]["labels"] == ["rtl-cooper-city-r01", "requirement", "owner-both", "date-planned", "my-own"]
    assert not {"project", "issuetype", "parent", "status"} & set(body["fields"])
    run(fake, [m.replace(ROW, due=None), QUESTION], decisions)
    assert fake.writes[-1][2]["fields"]["duedate"] is None


def test_a_failed_update_is_tried_again_next_time():
    fake = FakeJira()
    decisions, _ = run(fake, [ROW])
    moved = m.replace(ROW, due="2027-01-20")
    fake.down = {fake.key("R01"): 400}
    decisions, report = run(fake, [moved], decisions)
    assert report.failed == (("R01", "Jira refused the request: Refused"),)
    fake.down = {}
    assert run(fake, [moved], decisions)[1].updated == ("R01",)


def test_a_failed_link_is_reported_and_repaired():
    fake = FakeJira()
    fake.down = {"issueLink": 403}
    decisions, report = run(fake, [WAITING, QUESTION])
    assert report.failed[0][0] == "R02"
    assert "not linked" in report.failed[0][1]
    fake.down = {}
    run(fake, [WAITING, QUESTION], decisions)
    assert len(fake.links) == 1


def test_a_missing_due_date_field_stops_with_the_clicks():
    fake = FakeJira()
    fake.task_fields.remove("duedate")
    with pytest.raises(JiraError, match="Space settings, Work types, Task. Drag in Due date, choose Save changes"):
        run(fake, [ROW])
    assert fake.writes == []


def test_a_token_that_stopped_working_is_not_called_a_missing_space():
    fake = FakeJira()
    fake.space_there, fake.token_works = False, False
    with pytest.raises(JiraError, match="did not accept the email and token"):
        run(fake, [ROW])


def test_other_setup_problems_stop_before_anything_is_sent():
    fake = FakeJira()
    fake.space_there = False
    with pytest.raises(JiraError, match="Create space, Kanban, Team-managed"):
        run(fake, [ROW])
    fake = FakeJira()
    fake.task_fields.remove("parent")
    with pytest.raises(JiraError, match="no field for parent"):
        run(fake, [ROW])
    fake = FakeJira()
    fake.required = ["team"]
    with pytest.raises(JiraError, match="insists on .*team"):
        run(fake, [ROW])
    assert fake.writes == []
