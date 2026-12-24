from datetime import date

import pytest

from request_to_launch import models as m
from request_to_launch import plan

QUOTE = m.Source("contract", 716, "no later than ten (10) days prior")
TEN_DAYS = m.Due(kind="from_event", event="work_start", days=-10, text="Ten days before work starts", source=QUOTE)


def requirement(row_id="R01", **changes):
    base = m.Requirement(
        id=row_id, text="Get insurance approved", group="Paperwork", asked=(), promised=(), signed=(QUOTE,),
        trail="new_in_contract", test="Passes when the city approves it", evidence="Approval email", owner="both",
        owner_role="Risk Manager", due=TEN_DAYS)
    return m.replace(base, **changes)


def problem(problem_id="P01", **changes):
    base = m.Problem(
        id=problem_id, title="Support is included and charged", detail="d", kind="price", level="before_work",
        sources=(QUOTE,), ask="vendor", question="Which is right?")
    return m.replace(base, **changes)


def findings(rows=None, problems=()):
    rows = [requirement()] if rows is None else rows
    return m.Findings(deal="cooper-city", run={}, ground_rules={}, requirements=tuple(rows), problems=tuple(problems))


def decided(**items):
    choices = {key: m.Decision(action=value, by="Eric", at="t") if isinstance(value, str) else value
               for key, value in items.items()}
    return m.Decisions(events={"kickoff": "2027-01-11", "work_start": "2027-01-25"}, items=choices)


def test_nothing_goes_in_the_plan_until_it_is_decided():
    assert plan.build(findings(), m.Decisions()) == ()


def test_an_approved_requirement_gets_its_date_and_the_reason():
    item = plan.build(findings(), decided(R01="approve"))[0]
    assert (item.kind, item.due, item.due_origin) == ("requirement", "2027-01-15", "planned")
    assert item.due_reason == "10 days before work starts. Counted from our plan date"
    assert item.state == "ready"


def test_a_requirement_that_was_left_out_stays_out():
    assert plan.build(findings(), decided(R01="leave_out")) == ()


def test_edits_made_during_review_win():
    edit = m.Decision(action="change", by="Eric", at="t", changes={
        "text": "Get insurance approved by the city", "owner": "customer",
        "due": {"kind": "planned", "date": "2027-01-20"}})
    item = plan.build(findings(), decided(R01=edit))[0]
    assert (item.title, item.owner, item.due, item.due_origin) == (
        "Get insurance approved by the city", "customer", "2027-01-20", "planned")


def test_a_requirement_without_a_date_takes_the_date_of_its_stage():
    row = requirement(due=m.Due(kind="none"), ready_by="work_start")
    item = plan.build(findings([row]), decided(R01="approve"))[0]
    assert (item.due, item.due_origin) == ("2027-01-25", "planned")


def test_the_stage_can_be_changed_in_review():
    row = requirement(due=m.Due(kind="none"), ready_by="testing")
    edit = m.Decision(action="change", by="Eric", at="t", changes={"ready_by": "work_start"})
    assert plan.build(findings([row]), decided(R01=edit))[0].due == "2027-01-25"


def test_an_open_question_holds_back_the_requirement_it_belongs_to():
    items = plan.build(findings([requirement(problems=("P01",))], [problem()]), decided(R01="approve", P01="ask"))
    row, question = items
    assert (row.state, row.waits_for) == ("waiting", ("P01",))
    assert (question.kind, question.title) == ("question", "Support is included and charged")
    assert question.due == "2027-01-11"


def test_work_that_was_left_out_hands_on_what_it_was_waiting_for():
    rows = [requirement("R01"), requirement("R02", depends_on=("R01",)), requirement("R03", depends_on=("R02", "R01"))]
    whole = plan.build(findings(rows), decided(R01="approve", R02="approve", R03="approve"))
    assert [item.comes_after for item in whole] == [(), ("R01",), ("R02", "R01")]
    shorter = plan.build(findings(rows[:2] + [requirement("R03", depends_on=("R02",))]),
                         decided(R01="approve", R02="leave_out", R03="approve"))
    assert {item.id: item.comes_after for item in shorter} == {"R01": (), "R03": ("R01",)}


def test_a_question_knows_whether_work_can_start_without_its_answer():
    def asked(level):
        found = findings([requirement(problems=("P01",))], [problem(level=level)])
        return plan.build(found, decided(R01="approve", P01="ask"))[1]

    assert (asked("before_work").before_work, asked("before_launch").before_work) == (True, False)


def test_a_later_question_is_due_ten_business_days_before_the_work_it_blocks_starts():
    row = requirement(problems=("P01",), due=m.Due(kind="planned", date="2027-03-26"))
    starts = m.Decision(action="change", by="Eric", at="t", changes={"start": "2027-02-26"})
    items = plan.build(findings([row], [problem(level="before_launch")]), decided(R01=starts, P01="ask"))
    assert items[1].due == "2027-02-11"  # February 15 is a holiday
    assert items[1].due_reason == "10 business days before the work it blocks starts"


def test_work_without_a_start_can_start_as_soon_as_its_stage_opens():
    row = requirement(problems=("P01",), due=m.Due(kind="planned", date="2027-04-30"), ready_by="go_live")
    choices = decided(R01="approve", P01="ask")
    choices = m.replace(choices, events={**choices.events, "testing": "2027-02-26", "go_live": "2027-05-03"})
    assert plan.build(findings([row], [problem(level="before_launch")]), choices)[1].due == "2027-02-11"


@pytest.mark.parametrize(("ready_by", "opens"), [("work_start", "2027-01-11"), ("testing", "2027-01-25"), ("go_live", None)])
def test_each_stage_opens_with_the_plan_date_before_it(ready_by, opens):
    row, choices = requirement(due=m.Due(kind="none"), ready_by=ready_by), decided(R01="approve")
    assert plan.starts(row, choices) == (date.fromisoformat(opens) if opens else None)


def test_work_never_starts_after_the_day_it_is_due():
    row = requirement(due=m.Due(kind="planned", date="2027-01-15"), ready_by="testing")
    late = m.Decision(action="change", by="Eric", at="t", changes={"start": "2027-01-20"})
    assert [plan.starts(row, decided(R01=choice)) for choice in ("approve", late)] == [date(2027, 1, 15)] * 2


def test_a_start_that_is_set_changes_nothing_in_the_requirement_itself():
    starts = m.Decision(action="change", by="Eric", at="t", changes={"start": "2027-01-12"})
    assert plan.edited(requirement(), starts) == requirement()


@pytest.mark.parametrize(("work", "needed", "reason"), [
    ("2027-01-20", "2027-01-11", "Needed by kickoff"),  # ten business days before is January 5, and kickoff is January 11
    ("2027-01-08", "2026-12-23", "10 business days before the work it blocks starts"),  # this work is due before kickoff
])
def test_an_answer_is_needed_by_kickoff_at_the_earliest(work, needed, reason):
    row = requirement(problems=("P01",), due=m.Due(kind="planned", date=work))
    asked = plan.build(findings([row], [problem(level="before_launch")]), decided(R01="approve", P01="ask"))[1]
    assert (asked.due, asked.due_reason) == (needed, reason)


@pytest.mark.parametrize("choice", [
    m.Decision(action="leave_out", by="Eric", at="t", note="No records are moved"),
    m.Decision(action="change", by="Eric", at="t", note="Not needed", changes={"without": ["R01.2"]}),
])
def test_a_question_is_not_dated_by_work_that_was_left_out(choice):
    early = requirement(problems=("P01",), lines=LINES, due=m.Due(kind="planned", date="2027-02-26"))
    late = requirement("R02", problems=("P01",), due=m.Due(kind="planned", date="2027-03-26"))
    rows, asked = findings([early, late], [problem(level="before_launch")]), {"R02": "approve", "P01": "ask"}
    assert plan.build(rows, decided(R01="approve", **asked))[2].due == "2027-02-11"
    assert plan.build(rows, decided(R01=choice, **asked))[-1].due == "2027-03-12"


def test_a_question_that_blocks_nothing_in_the_plan_says_so():
    questions = [problem(name, level="before_launch") for name in ("P01", "P02")]
    items = plan.build(findings([requirement(problems=("P01",))], questions), decided(R01="leave_out", P01="ask", P02="ask"))
    assert [(item.id, item.due, item.due_reason) for item in items] == [
        ("P01", None, "It blocks nothing in the plan"), ("P02", None, "It blocks nothing in the plan")]


def test_a_question_whose_work_has_no_date_yet_says_so():
    row = requirement(problems=("P01",), due=m.Due(kind="none"), ready_by="go_live")
    items = plan.build(findings([row], [problem(level="before_launch")]), decided(R01="approve", P01="ask"))
    assert (items[1].due, items[1].due_reason) == (None, "Nothing it blocks has a date yet")


def test_an_answer_releases_the_requirement():
    answer = m.Decision(action="answered", by="Eric", at="t", answer=m.Answer("Included", "Vendor", "2027-01-08", "email"))
    items = plan.build(findings([requirement(problems=("P01",))], [problem()]), decided(R01="approve", P01=answer))
    assert items[0].state == "ready"
    assert (items[1].state, items[1].answer) == ("answered", "Included")
    assert items[1].answered_by == "Vendor on January 8, 2027. Written down here: email."


def amended(signed_on=None):
    answer = m.Answer("Not included", "Vendor", "2027-01-08", "email", changes_contract=True, signed_on=signed_on)
    return m.Decision(action="answered", by="Eric", at="t", answer=answer)


def test_an_answer_that_changes_the_contract_waits_for_an_amendment():
    items = plan.build(findings([requirement(problems=("P01",))], [problem()]), decided(R01="approve", P01=amended()))
    assert [(item.state, item.unsigned) for item in items] == [("waiting", True), ("answered", True)]
    assert [item.amendments for item in items] == [(plan.Amendment("P01"),)] * 2


def test_a_signed_amendment_releases_the_requirement():
    rows, signed = findings([requirement(problems=("P01",))], [problem()]), amended("2027-01-20")
    items = plan.build(rows, decided(R01="approve", P01=signed))
    assert [(item.state, item.unsigned) for item in items] == [("ready", False), ("answered", False)]
    assert [item.amendments for item in items] == [(plan.Amendment("P01", "2027-01-20"),)] * 2


@pytest.mark.parametrize(("other", "waits_for"), [(amended("2027-01-20"), ()), ("ask", ("P01",))])
def test_one_missing_signature_holds_work_back_whatever_else_it_hangs_on(other, waits_for):
    rows = findings([requirement(problems=("P01", "P02"))], [problem(), problem("P02")])
    item = plan.build(rows, decided(R01="approve", P01=other, P02=amended("")))[0]
    assert (item.state, item.waits_for, item.unsigned) == ("waiting", waits_for, True)


def test_an_answer_that_leaves_the_contract_alone_needs_no_amendment():
    answer = m.Decision(action="answered", by="Eric", at="t", answer=m.Answer("Included", "Vendor", "2027-01-08", "email"))
    items = plan.build(findings([requirement(problems=("P01",))], [problem()]), decided(R01="approve", P01=answer))
    assert [item.amendments for item in items] == [(), ()]


def test_settled_problems_are_not_sent():
    items = plan.build(findings([requirement(problems=("P01",))], [problem()]), decided(R01="approve", P01="settled"))
    assert [item.id for item in items] == ["R01"]


def test_labels_are_safe_for_jira():
    item = plan.build(findings(), decided(R01="approve"))[0]
    assert plan.label("Cooper City!", item.id) == "rtl-cooper-city-r01"


def test_the_fingerprint_changes_only_when_the_item_changes():
    first = plan.build(findings(), decided(R01="approve"))[0]
    same = plan.build(findings(), decided(R01="approve"))[0]
    moved = plan.build(findings(), decided(R01="approve").with_event("work_start", "2027-02-01"))[0]
    assert first.mark() == same.mark()
    assert first.mark() != moved.mark()


def test_the_fingerprint_shows_the_state_it_was_made_in():
    first = plan.build(findings(), decided(R01="approve"))[0]
    assert first.mark().startswith("ready-")


def test_questions_are_grouped_into_one_message_for_each_person():
    problems = [problem(), problem("P02", ask="customer", title="No go-live date", question="When is go-live?")]
    messages = plan.messages(findings([], problems), decided(P01="ask", P02="ask"), "Document system")
    assert set(messages) == {"vendor", "customer"}
    assert "Which is right?" in messages["vendor"] and "page 716" in messages["vendor"]


def test_several_questions_about_one_subject_each_get_a_line_in_the_message():
    many = problem(question="How many records are there? How big are they? Who can export them?")
    written = plan.messages(findings([], [many]), decided(P01="ask"), "Document system")["vendor"]
    assert "1. How many records are there?\n   How big are they?\n   Who can export them?" in written


def cites(doc, *pages):
    return tuple(m.Source(doc, page, "words") for page in pages)


@pytest.mark.parametrize(("sources", "said"), [
    (cites("contract", 716), "See contract page 716."),
    (cites("contract", 759, 761, 759), "See contract pages 759 and 761."),
    ((*cites("proposal", 768, 767, 767, 766), *cites("contract", 759, 761)),
     "See proposal pages 766 to 768 and contract pages 759 and 761."),
    ((*cites("request", 903), *cites("proposal", 1, 2, 3, 7, 8, 12), *cites("contract", 712)),
     "See request page 903, proposal pages 1 to 3, 7, 8 and 12 and contract page 712."),
])
def test_a_message_names_its_pages_in_a_few_words(sources, said):
    written = plan.messages(findings([], [problem(sources=sources)]), decided(P01="ask"), "Document system")["vendor"]
    assert f"   {said}\n" in written


@pytest.mark.parametrize(("today", "asks"), [(date(2027, 1, 11), True), (date(2027, 1, 12), False)])
def test_a_message_never_asks_for_an_answer_on_a_day_that_is_over(today, asks):
    written = plan.messages(findings([], [problem()]), decided(P01="ask"), "Document system", today)["vendor"]
    assert ("Please answer by January 11, 2027." in written) is asks


def test_a_background_paper_can_stand_behind_a_question():
    behind = problem(sources=(*cites("background", 708), *cites("contract", 716)))
    written = plan.messages(findings([], [behind]), decided(P01="ask"), "Document system")["vendor"]
    assert "See background document page 708 and contract page 716." in written


def test_a_message_calls_a_background_document_by_its_own_name():
    behind = problem(sources=(*cites("background", 708), *cites("contract", 716)))
    names = {"background": "City staff report"}
    written = plan.messages(findings([], [behind]), decided(P01="ask"), "Document system", names=names)["vendor"]
    assert "See City staff report page 708 and contract page 716." in written


def test_a_note_that_was_asked_has_no_deadline_because_nothing_waits_for_it():
    row = requirement(problems=("P01",), due=m.Due(kind="planned", date="2027-02-26"))
    items = plan.build(findings([row], [problem(level="note")]), decided(R01="approve", P01="ask"))
    assert [(item.id, item.state) for item in items] == [("R01", "ready"), ("P01", "open")]
    assert (items[1].due, items[1].due_reason) == (None, "It blocks nothing in the plan")


def test_the_answers_that_still_need_a_signature_are_named():
    items = decided(P01=amended(), P02=amended("2027-01-20"), P03="ask").items
    assert plan.unsigned(("P01", "P02", "P03", "P04"), items) == ("P01",)


def test_a_question_nobody_decided_yet_also_holds_back_its_requirement_and_is_named():
    items = plan.build(findings([requirement(problems=("P01",))], [problem()]), decided(R01="approve"))
    assert [(i.id, i.state, i.waits_for) for i in items] == [("R01", "waiting", ("P01",))]
    assert items[0].undecided == ("Support is included and charged",)


def test_a_question_that_was_asked_is_not_undecided():
    rows = findings([requirement(problems=("P01", "P02"))], [problem(), problem("P02", title="No go-live date")])
    row = plan.build(rows, decided(R01="approve", P01="ask"))[0]
    assert (row.waits_for, row.undecided) == (("P01", "P02"), ("No go-live date",))


def test_a_note_never_holds_anything_back():
    items = plan.build(findings([requirement(problems=("P01",))], [problem(level="note")]), decided(R01="approve"))
    assert (items[0].state, items[0].undecided) == ("ready", ())


LINES = (
    m.Line(id="R01.1", text="File the certificate", trail="kept", test="Passes when it is on file", signed=(QUOTE,)),
    m.Line(id="R01.2", text="Add pollution cover", trail="asked_only", test="Passes when it is waived or filed",
           asked=(m.Source("request", 930, "pollution liability"),), problems=("P01",)),
)


def test_the_checklist_goes_into_the_plan():
    item = plan.build(findings([requirement(lines=LINES)]), decided(R01="approve"))[0]
    assert [line.id for line in item.lines] == ["R01.1", "R01.2"]


def test_a_line_left_out_in_review_takes_its_pages_and_its_question_with_it():
    row = requirement(lines=LINES, trail="partly", asked=LINES[1].asked, problems=("P01",))
    choice = m.Decision(action="change", by="Eric", at="t", note="No waste is moved", changes={"without": ["R01.2"]})
    item = plan.build(findings([row], [problem()]), decided(R01=choice))[0]
    assert [line.id for line in item.lines] == ["R01.1"]
    assert (item.state, item.sources) == ("ready", (QUOTE,))
    assert plan.edited(row, choice).trail == "kept"


def test_a_requirement_without_lines_is_its_own_single_line():
    line = plan.lines_of(requirement(change="Two pages differ"))[0]
    assert (line.id, line.text) == ("R01", "Get insurance approved")
    assert (line.trail, line.change) == ("new_in_contract", "Two pages differ")


def test_a_question_keeps_its_pages_in_the_order_of_the_reading():
    pages = (*cites("contract", 761), *cites("request", 945), *cites("contract", 759))
    item = plan.build(findings([], [problem(sources=pages)]), decided(P01="ask"))[0]
    assert [source.page for source in item.sources] == [761, 945, 759]
