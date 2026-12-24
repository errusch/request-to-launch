from datetime import date

import pytest

from request_to_launch import models as m
from request_to_launch import view
from request_to_launch.scans import Cell, Line, Scans
from request_to_launch.seams import Drawn, Seams
from tests import small_launch as small

BOX_759 = ((0.12, 0.85, 0.59, 0.87),)
BOX_761 = ((0.12, 0.25, 0.42, 0.27), (0.67, 0.25, 0.78, 0.27))
ASKED = m.Source("request", 909, "Provide annual support", ((0.1, 0.5, 0.5, 0.52),))
INCLUDED = m.Source("contract", 759, "Annual Support Package", BOX_759)
CHARGED = m.Source("contract", 761, "Support and Maintenance $6,798.00", BOX_761)

DEAL = m.Deal(id="cooper-city", title="Document system", customer="City", vendor="Vendor", value="87955.25",
              source_url="https://example.gov/packet.pdf",
              documents=(m.Document("request", "Request", "pdf/request.pdf", 900),
                         m.Document("contract", "Contract", "pdf/contract.pdf", 712)))


def row(row_id="R01", **changes):
    base = m.Requirement(id=row_id, text="Provide support", group="Support", asked=(ASKED,), promised=(),
                         signed=(INCLUDED, CHARGED), trail="contradicts", test="Passes when the invoice matches",
                         evidence="Invoice", owner="vendor", due=m.Due(kind="none"), problems=("P01",))
    return m.replace(base, **changes)


CLEAN = row("R02", text="Train staff", group="Training", signed=(INCLUDED,), trail="kept", problems=())
PROBLEM = m.Problem(id="P01", title="Support is included and charged", detail="d", kind="price", level="before_work",
                    sources=(INCLUDED, CHARGED), ask="vendor", question="Which is right?", amount="13799.94",
                    amount_parts=("6798.00", "7001.94"))
FINDINGS = m.Findings(deal="cooper-city", run={"pages": {"request": 48, "contract": 50}}, ground_rules={},
                      requirements=(CLEAN, row()), problems=(PROBLEM,),
                      checks={"coverage": {"read": 5, "in_plan": 4, "set_aside": 1, "missing": [], "reasons": {}},
                              "held_back": 0})


TODAY = date(2026, 12, 23)


def page(decisions=None):
    return view.build(DEAL, FINDINGS, decisions or m.Decisions())


def test_the_total_is_shown_as_money_and_a_contract_may_print_none():
    assert page()["deal"]["value"] == "$87,955.25"
    assert view.build(m.replace(DEAL, value=None), FINDINGS, m.Decisions())["deal"]["value"] is None


def test_rows_follow_the_stages_then_the_topic_then_the_broken_ones():
    kept = row("R03", trail="kept", problems=())
    early = row("R04", group="Paperwork", trail="kept", problems=(), ready_by="work_start")
    findings = m.replace(FINDINGS, requirements=(kept, *FINDINGS.requirements, early))
    rows = view.build(DEAL, findings, m.Decisions())["rows"]
    assert [(r["ready_by"], r["id"]) for r in rows] == [
        ("work_start", "R04"), ("go_live", "R02"), ("go_live", "R01"), ("go_live", "R03")]


def test_the_pages_of_a_question_keep_the_order_of_the_reading():
    """The reading puts the pages that show the problem best first."""
    mixed = m.replace(PROBLEM, sources=(CHARGED, ASKED, INCLUDED))
    shown = view.build(DEAL, m.replace(FINDINGS, problems=(mixed,)), m.Decisions())["problems"][0]
    assert [(s["doc"], s["page"]) for s in shown["strips"]] == [("contract", 761), ("request", 909), ("contract", 759)]


def test_lines_set_aside_come_with_their_reason():
    checks = {"coverage": {"read": 2, "reasons": {"Q001": "Company history"}},
              "lines": {"Q001": {"doc": "request", "page": 902, "text": "Founded in 1990", "quote": "q"}}}
    shown = view.build(DEAL, m.replace(FINDINGS, checks=checks), m.Decisions())
    assert shown["set_aside"] == [{"doc": "request", "page": 902, "text": "Founded in 1990", "reason": "Company history"}]
    assert "reasons" not in shown["coverage"]


def test_each_stop_shows_its_pages_and_the_result_in_words():
    first = page()["rows"][1]
    assert first["stops"] == {"asked": [909], "signed": [759, 761]}  # this deal has no proposal
    assert first["result"] == "Pages disagree"


def test_a_deal_with_only_a_contract_does_not_say_what_nobody_asked():
    alone = m.replace(DEAL, documents=DEAL.documents[1:])
    new = row("R03", asked=(), trail="new_in_contract", problems=())
    shown = view.build(alone, m.replace(FINDINGS, requirements=(new,)), m.Decisions())["rows"][0]
    assert (shown["stops"], shown["result"]) == ({"signed": [759, 761]}, "In the contract")
    assert list(shown["lines"][0]["strips"]) == ["signed"]


def test_only_rows_with_no_open_question_and_no_changed_terms_count_as_clean():
    changed = row("R03", trail="changed", problems=())
    shown = view.build(DEAL, m.replace(FINDINGS, requirements=(*FINDINGS.requirements, changed)), m.Decisions())
    assert {r["id"]: r["clean"] for r in shown["rows"]} == {"R01": False, "R02": True, "R03": False}


def test_a_question_is_needed_earlier_when_the_work_that_waits_for_it_starts_earlier():
    later = m.replace(FINDINGS, problems=(m.replace(PROBLEM, level="before_launch"),))
    events = {"kickoff": "2027-01-04", "work_start": "2027-01-25", "testing": "2027-05-03"}

    def needed(start):
        choice = m.Decision("change", "Eric", "t", changes={"start": start})
        shown = view.build(DEAL, later, m.Decisions(events=events, items={"R01": choice}))
        return shown["problems"][0]["answer_by"]["words"]

    assert [needed("2027-03-15"), needed("2027-03-22"), needed(None)] == ["Mar 1, 2027", "Mar 8, 2027", "Apr 19, 2027"]


@pytest.mark.parametrize("problem", [PROBLEM, m.replace(PROBLEM, level="note")])
def test_a_row_that_any_question_touches_is_not_clean(problem):
    asked = m.replace(FINDINGS, requirements=(m.replace(CLEAN, problems=("P01",)),), problems=(problem,))
    settled = m.Decisions().with_item("P01", m.Decision(action="settled", by="Eric", at="t", note="Fine"))
    assert [view.build(DEAL, asked, now)["rows"][0]["clean"] for now in (m.Decisions(), settled)] == [False, False]


@pytest.mark.parametrize(("trails", "clean"), [(("kept", "kept"), True), (("kept", "new_in_contract"), False),
                                               (("kept", "changed"), False), (("kept", "asked_only"), False)])
def test_a_row_is_clean_only_when_none_of_its_lines_is_new_or_changed(trails, clean):
    lines = tuple(line(f"R02.{i}", trail) for i, trail in enumerate(trails, 1))
    findings = m.replace(FINDINGS, requirements=(m.replace(CLEAN, lines=lines),))
    assert view.build(DEAL, findings, m.Decisions())["rows"][0]["clean"] is clean


def test_a_row_without_any_page_behind_it_is_not_clean():
    bare = row("R03", trail="kept", problems=(), asked=(), signed=())
    shown = view.build(DEAL, m.replace(FINDINGS, requirements=(bare,)), m.Decisions())["rows"][0]
    assert shown["clean"] is False


def test_work_due_before_something_it_comes_after_is_pointed_out():
    first = row("R03", problems=(), due=m.Due(kind="planned", date="2027-04-05"))
    second = row("R04", problems=(), depends_on=("R03",), due=m.Due(kind="planned", date="2027-03-01"))
    shown = view.build(DEAL, m.replace(FINDINGS, requirements=(first, second)), m.Decisions())["rows"]
    assert {r["id"]: r["too_early_for"] for r in shown} == {"R03": [], "R04": ["R03"]}


def test_a_date_is_held_against_what_came_before_the_work_that_was_left_out():
    first = row("R03", problems=(), due=m.Due(kind="planned", date="2027-04-05"))
    middle = row("R05", problems=(), depends_on=("R03",), due=m.Due(kind="none"))
    last = row("R04", problems=(), depends_on=("R05",), due=m.Due(kind="planned", date="2027-03-01"))
    decisions = m.Decisions().with_item("R05", m.Decision("leave_out", "Eric", "2026-12-23T08:00:00-06:00"))
    shown = view.build(DEAL, m.replace(FINDINGS, requirements=(first, middle, last)), decisions)["rows"]
    assert {r["id"]: r["too_early_for"] for r in shown} == {"R03": [], "R05": [], "R04": ["R03"]}


def test_the_pictures_are_cut_where_the_page_can_be_cut():
    drawn = Drawn(pages={"contract-761": Seams(starts=((0.2, True),), ends=((0.3, True),))})
    amounts = (m.Source("contract", 761, "6798.00", ((0.67, 0.25, 0.78, 0.27),)),)
    findings = m.replace(FINDINGS, problems=(m.replace(PROBLEM, amount_places=amounts),))
    strip = view.build(DEAL, findings, m.Decisions(), drawn=drawn)["problems"][0]["strips"][1]
    assert (strip["top"], strip["bottom"], strip["money"]) == (0.2, 0.3, [[0.67, 0.25, 0.78, 0.27]])


def test_the_page_shows_how_far_each_item_is_in_jira():
    keys = {"R02": "LAUNCH-7", "P01": "LAUNCH-9", "NOTE": "LAUNCH-1"}
    sent = m.Decisions(sent={name: m.Sent(key, "t") for name, key in keys.items()})
    board = m.Board(at="2027-01-16T08:00:00-06:00", site="x.atlassian.net", items={
        "R02": m.Progress(done=True, started=True, done_by="Dana Lee", done_at="2027-01-15T12:00:00+00:00")})
    jira = view.build(DEAL, FINDINGS, sent, board)["jira"]
    assert jira["items"]["R02"] == {
        "key": "LAUNCH-7", "url": "https://x.atlassian.net/browse/LAUNCH-7", "done": True, "started": True,
        "by": "Dana Lee", "on": "January 15, 2027"}
    assert (jira["items"]["P01"]["done"], jira["items"]["P01"]["on"]) == (False, None)
    assert set(jira["items"]) == {"R02", "P01"}


def test_a_plan_that_was_sent_but_not_looked_at_yet_has_no_links():
    jira = view.build(DEAL, FINDINGS, m.Decisions(sent={"R02": m.Sent("LAUNCH-7", "t")}))["jira"]
    assert jira["items"]["R02"]["url"] is None


def test_only_words_copied_from_a_picture_carry_that_label():
    """Page 761 prints the charge itself. Only the cell below it was copied from a picture."""
    cell = Line(0.6, 0.62, (Cell("Year 3 is free", 0.1, 0.4),))
    free = m.Source("contract", 761, "Year 3 is free", ((0.1, 0.6, 0.4, 0.62),))
    problem = m.replace(PROBLEM, sources=(CHARGED, free))
    findings = m.replace(FINDINGS, requirements=(row(signed=(CHARGED, free)),), problems=(problem,))
    shown = view.build(DEAL, findings, m.Decisions(), scans=Scans({"contract-761": (cell,)}))
    for bands in (shown["rows"][0]["lines"][0]["strips"]["signed"], shown["problems"][0]["strips"]):
        assert [(band["quote"], band["copied"]) for band in bands] == [(CHARGED.quote, False), (free.quote, True)]
    assert "copied" not in shown


def test_what_the_checks_could_not_read_or_add_up_is_shown():
    total = {"label": "Year 2", "stated": "100.00", "parts": ["60.00", "30.00"], "result": "off by 10.00"}
    totals = [total, {**total, "result": "adds up"}]
    checks = {"coverage": {"read": 1}, "hard_to_read": {"contract": [770]}, "totals": totals}
    shown = view.build(DEAL, m.replace(FINDINGS, checks=checks), m.Decisions())["coverage"]
    assert shown["hard_to_read"] == [{"doc": "contract", "pages": [770]}]
    assert shown["totals_off"] == ["Year 2 says $100.00. Its parts add up to $90.00."]


def test_progress_counts_decisions():
    done = m.Decisions().with_item("R02", m.Decision(action="approve", by="Eric", at="t"))
    counts = page(done)["counts"]
    assert (counts["requirements"], counts["requirements_decided"]) == (2, 1)
    assert (counts["to_settle"], counts["to_settle_decided"]) == (1, 0)


def test_the_page_gets_the_money_as_a_sum():
    problem = page()["problems"][0]
    assert problem["sum"] == {"parts": ["$6,798.00", "$7,001.94"], "total": "$13,799.94", "working": []}


def test_an_amount_nobody_printed_shows_how_it_was_worked_out():
    rise = m.replace(PROBLEM, amount="1460.31", amount_parts=("481.95", "978.36"),
                     amount_working=("16546.95-16065.00", "17043.36-16065.00"))
    shown = view.build(DEAL, m.replace(FINDINGS, problems=(rise,)), m.Decisions())["problems"][0]["sum"]
    assert shown["working"] == ["$481.95 is $16,546.95 less $16,065.00", "$978.36 is $17,043.36 less $16,065.00"]


def test_dates_say_where_they_come_from():
    due = page()["rows"][1]["due"]
    assert (due["date"], due["origin"], due["reason"]) == (None, "none", "The documents give no date")


def line(line_id, trail, **changes):
    return m.replace(m.Line(id=line_id, text=f"Line {line_id}", trail=trail, test="Passes when it works"), **changes)


OFFER = m.Source("proposal", 769, "Support is included")
THREE = m.replace(DEAL, documents=(*DEAL.documents, m.Document("proposal", "Proposal", "pdf/proposal.pdf", 764)))
ALL, SIGNED = {"asked": (ASKED,), "promised": (OFFER,), "signed": (INCLUDED,)}, {"signed": (INCLUDED,)}
SIDES = {"kept": ALL, "changed": ALL, "new_in_contract": SIGNED, "asked_only": {"asked": (ASKED,)},
         "promised_only": {"promised": (OFFER,)}}
KEPT, NEW, CHANGED, ASKED_ONLY, PROMISED = "kept", "new_in_contract", "changed", "asked_only", "promised_only"


def shown_with(lines, **changes):
    findings = m.replace(FINDINGS, requirements=(row(lines=tuple(lines), problems=(), **changes),))
    return view.build(THREE, findings, m.Decisions())["rows"][0]


@pytest.mark.parametrize(("trails", "expected"), [
    ((KEPT,) * 3, "Same in all documents"),
    ((KEPT, *(NEW,) * 9), "9 of 10 lines are new in the contract"),
    ((*(KEPT,) * 5, NEW), "1 of 6 lines is new in the contract, 5 are the same in all documents"),
    ((*(NEW,) * 8, CHANGED, KEPT, KEPT), "1 of 11 lines changed, 8 are new in the contract"),
    ((KEPT, CHANGED, ASKED_ONLY, PROMISED), "1 of 4 lines changed, 2 are not in the contract itself"),
    ((ASKED_ONLY, PROMISED), "None of the 2 lines is in the contract itself"),
    ((CHANGED, CHANGED), "Terms changed"),
])
def test_a_requirement_says_what_its_lines_say(trails, expected):
    lines = [line(f"R01.{i}", trail, **SIDES[trail]) for i, trail in enumerate(trails, 1)]
    shown = shown_with(lines, trail="partly")
    assert (shown["result"], shown["brief"]) == (expected, expected.split(", ")[0]), "the list shows what matters most"


def test_with_nothing_but_a_contract_no_line_is_called_new():
    older = line("R01.3", NEW, **SIGNED, origin="the customer's question list with the vendor's answers")
    lines = [line("R01.1", NEW, **SIGNED), line("R01.2", NEW, **SIGNED), older]
    only = m.replace(DEAL, documents=tuple(doc for doc in DEAL.documents if doc.role == "contract"))
    row_ = row(lines=tuple(lines), problems=(), trail=NEW, asked=(), promised=())
    shown = view.build(only, m.replace(FINDINGS, requirements=(row_,), problems=()), m.Decisions())["rows"][0]
    assert shown["result"] == "1 of 3 lines is in a document attached to the contract, 2 are in the contract"


@pytest.mark.parametrize(("trail", "sides", "expected"), [
    (KEPT, ALL, "Same in all documents"),
    (KEPT, {**ALL, "promised": ()}, "In the request and the contract"),
    (KEPT, {**ALL, "asked": ()}, "In the proposal and the contract"),
    (PROMISED, {**ALL, "signed": ()}, "In the request and the proposal, not in the contract itself"),
    (PROMISED, SIDES[PROMISED], "In the proposal, not in the contract itself"),
    (ASKED_ONLY, SIDES[ASKED_ONLY], "In the request, not in the contract itself"),
    (NEW, SIGNED, "New in the contract"),
    ("contradicts", {"signed": (INCLUDED, CHARGED)}, "Pages disagree"),
    ("contradicts", {"signed": (INCLUDED, m.replace(INCLUDED, quote="other words"))}, "This page disagrees with itself"),
])
def test_a_line_says_which_papers_hold_it(trail, sides, expected):
    shown = shown_with([line("R01.1", trail, **sides)], trail=trail)
    assert (shown["result"], shown["lines"][0]["result"]) == (expected, expected)


def test_a_line_from_an_older_paper_inside_the_contract_is_not_called_new():
    older = line("R01.1", NEW, **SIGNED, origin="the customer's question list with the vendor's answers")
    shown = shown_with([older, m.replace(older, id="R01.2"), line("R01.3", KEPT, **ALL)], trail=NEW)
    assert shown["result"] == "2 of 3 lines are in a document attached to the contract"
    assert (shown["lines"][0]["result"], shown["lines"][0]["origin"]) == (
        "In a document attached to the contract", "the customer's question list with the vendor's answers")


def test_pages_that_disagree_say_on_how_many_lines():
    lines = [line("R01.1", "contradicts", signed=(INCLUDED, CHARGED)), line("R01.2", KEPT, **ALL)]
    assert shown_with(lines)["result"] == "Pages disagree on 1 of 2 lines"


def test_every_line_brings_its_own_pages_and_open_questions():
    broken = line("R01.1", "contradicts", signed=(INCLUDED, CHARGED), problems=("P01",))
    lines = (broken, line("R01.2", "kept", asked=(ASKED,)))
    findings = m.replace(FINDINGS, requirements=(row(lines=lines),))
    first, second = view.build(DEAL, findings, m.Decisions())["rows"][0]["lines"]
    assert [s["page"] for s in first["strips"]["signed"]] == [759, 761]
    assert (first["open"], second["open"]) == (["P01"], [])
    assert (second["stops"]["asked"], second["result"]) == ([909], "In the request")


@pytest.mark.parametrize("trail", ["kept", "asked_only", "changed", "contradicts", "new_in_contract"])
def test_a_line_without_a_page_never_claims_a_paper(trail):
    shown = shown_with([line("R01.1", trail)])
    assert shown["lines"][0]["result"] == "No page found for it"


def test_a_line_left_out_in_review_stays_visible():
    lines = (line("R01.1", "kept", signed=(CHARGED,)), line("R01.2", "asked_only"))
    findings = m.replace(FINDINGS, requirements=(row(lines=lines),))
    choice = m.Decision(action="change", by="Eric", at="t", note="Not needed", changes={"without": ["R01.2"]})
    shown = view.build(DEAL, findings, m.Decisions().with_item("R01", choice))["rows"][0]
    assert [entry["left_out"] for entry in shown["lines"]] == [False, True]
    assert shown["result"] == "In the contract"


def answered(at="2026-12-20", **changes):
    answer = m.replace(m.Answer("It is included", "Vendor", "2026-12-20", "Email"), **changes)
    return m.Decision(action="answered", by="Eric", at=at, answer=answer)


def test_an_answer_without_its_signature_shows_on_the_question_and_on_the_work():
    waits, signed = answered(changes_contract=True), answered(changes_contract=True, signed_on="2026-12-21")
    for choice, expected in ((waits, ["P01"]), (signed, []), (answered(), [])):
        shown = page(m.Decisions(items={"P01": choice}))
        assert (shown["problems"][0]["unsigned"], shown["rows"][1]["unsigned"]) == (bool(expected), expected)


def test_an_answer_that_came_after_the_approval_is_pointed_out():
    yes = m.Decision(action="approve", by="Eric", at="2026-12-21")
    for at, expected in (("2026-12-20", []), ("2026-12-22", ["P01"])):
        assert page(m.Decisions(items={"R01": yes, "P01": answered(at)}))["rows"][1]["since"] == expected
    out = m.replace(yes, action="leave_out")
    assert page(m.Decisions(items={"R01": out, "P01": answered("2026-12-22")}))["rows"][1]["since"] == []


def test_pages_disagree_until_a_question_about_them_is_closed():
    findings = m.replace(FINDINGS, problems=(m.replace(PROBLEM, kind="conflict", level="note"),))
    asked, settled = (m.Decision(action=action, by="Eric", at="t", note="n") for action in ("ask", "settled"))
    shown = [view.build(DEAL, findings, m.Decisions(items=items))["rows"][1]["disagrees"]
             for items in ({}, {"P01": asked}, {"P01": settled})]
    assert shown == [True, True, False]
    assert page()["rows"][0]["disagrees"] is False


def test_a_question_counts_only_the_work_that_is_still_in_the_plan():
    def rows(choice):
        return page(m.Decisions(items={"R01": choice} if choice else {}))["problems"][0]["rows"]

    assert rows(None) == ["R01"]
    assert rows(m.Decision(action="approve", by="Eric", at="t")) == ["R01"]
    assert rows(m.Decision(action="leave_out", by="Eric", at="t", note="Withdrawn")) == []


def test_a_question_says_which_pages_it_is_about():
    assert page()["problems"][0]["see"] == "See contract pages 759 and 761."


def test_the_page_and_the_message_name_a_background_document_as_the_deal_does():
    report = m.Document("background", "City staff report", "pdf/report.pdf", 708)
    behind = m.replace(PROBLEM, sources=(m.Source("background", 710, "Paper records"), CHARGED))
    asked = m.Decisions(items={"P01": m.Decision(action="ask", by="Eric", at="t")})
    deal, findings = m.replace(DEAL, documents=(*DEAL.documents, report)), m.replace(FINDINGS, problems=(behind,))
    made = view.build(deal, findings, asked, today=TODAY)
    assert made["problems"][0]["see"] == "See City staff report page 710 and contract page 761."
    assert "See City staff report page 710 and contract page 761." in made["messages"]["vendor"]


def test_work_that_was_left_out_does_not_make_other_work_too_early():
    first = row("R03", problems=(), due=m.Due(kind="planned", date="2027-04-05"))
    second = row("R04", problems=(), depends_on=("R03",), due=m.Due(kind="planned", date="2027-03-01"))
    out = m.Decisions(items={"R03": m.Decision(action="leave_out", by="Eric", at="t", note="Withdrawn")})
    shown = view.build(DEAL, m.replace(FINDINGS, requirements=(first, second)), out)["rows"]
    assert {r["id"]: r["too_early_for"] for r in shown} == {"R03": [], "R04": []}


@pytest.mark.parametrize(("value", "status", "expected"), [
    ("87955.25", "signed", "City buys from Vendor for $87,955.25. Both sides have signed."),
    (None, "unsigned", "City buys from Vendor. This copy is not signed by both sides."),
    (None, "unclear", "City buys from Vendor. This copy does not show that both sides signed."),
    (None, None, "City buys from Vendor."),
])
def test_the_page_says_who_buys_from_whom_for_how_much_and_who_signed(value, status, expected):
    rules = {"copy_status": {"status": status, "text": "t"}} if status else {}
    shown = view.build(m.replace(DEAL, value=value), m.replace(FINDINGS, ground_rules=rules), m.Decisions())
    assert shown["deal"]["about"] == expected


def test_a_fork_that_comes_from_a_question_names_the_question():
    clash, asked = m.replace(PROBLEM, kind="conflict"), row(lines=(line("R01.1", "kept", signed=(INCLUDED,)),))
    findings = m.replace(FINDINGS, requirements=(asked,), problems=(clash,))
    shown = view.build(DEAL, findings, m.Decisions())["rows"][0]
    assert (shown["result"], shown["fork"]) == ("Pages disagree", {"stop": "signed", "pages": [759, 761], "question": "P01"})


def test_the_fork_names_only_the_pages_that_disagree():
    other = line("R01.2", "kept", signed=(m.Source("contract", 730, "q"),))
    lines = (line("R01.1", "contradicts", signed=(INCLUDED, CHARGED)), other)
    assert view.fork(row(lines=lines)) == {"stop": "signed", "pages": [759, 761]}
    twice = (m.Source("request", 905, "a"), m.Source("request", 917, "b"))
    assert view.fork(row(lines=(line("R01.1", "contradicts", asked=twice),))) == {"stop": "asked", "pages": [905, 917]}
    assert view.fork(row(trail="kept", lines=(line("R01.1", "kept"),))) is None


def test_the_page_knows_whether_the_request_and_proposal_still_count():
    rules = {"proposal_standing": {"counts": "yes", "text": "It ranks last."},
             "documents": [{"role": "request", "part_of_contract": "unclear"},
                           {"role": "request", "part_of_contract": "yes"}]}
    shown = view.build(DEAL, m.replace(FINDINGS, ground_rules=rules), m.Decisions())
    assert shown["standing"] == {"asked": "yes", "promised": "yes", "text": "It ranks last."}
    assert page()["standing"] == {"asked": "unclear", "promised": "unclear", "text": ""}


def test_rules_that_need_no_work_are_listed_with_their_pages():
    lines = (line("T1.1", "kept", signed=(INCLUDED,)),)
    term = m.Term(text="Ending the contract", reason="Only if something goes wrong", lines=lines)
    shown = view.build(DEAL, m.replace(FINDINGS, terms=(term,)), m.Decisions())["terms"][0]
    assert (shown["text"], shown["reason"]) == ("Ending the contract", "Only if something goes wrong")
    assert shown["lines"] == [{"text": "Line T1.1", "places": [{"doc": "contract", "page": 759}]}]


def cites(doc, *pages):
    return tuple(m.Source(doc, page, f"words on {page}") for page in pages)


@pytest.mark.parametrize(("sides", "expected"), [
    ({"signed": cites("contract", 759, 760, 761)}, {"stop": "signed", "pages": [759, 760, 761]}),
    ({"asked": cites("request", 921, 941, 942), "signed": cites("contract", 723, 724)},
     {"stop": "asked", "pages": [921, 941, 942]}),
    ({"asked": cites("request", 920)}, {"stop": "asked", "pages": [920]}),
    ({"promised": cites("proposal", 769), "signed": cites("contract", 744)}, {"stop": "signed", "pages": [744]}),
])
def test_the_fork_sits_at_the_document_that_disagrees_with_itself(sides, expected):
    lines = (line("R01.1", "kept", signed=cites("contract", 700)), line("R01.2", "contradicts", **sides))
    shown = view.build(DEAL, m.replace(FINDINGS, requirements=(row(lines=lines),)), m.Decisions())["rows"][0]
    assert shown["fork"] == expected
    assert [x["fork"] for x in shown["lines"]] == [None, expected]


def finished(decisions=None, launch=small.LAUNCH, today=TODAY):
    """The small launch on the approval page, long after it was over."""
    return view.build(launch.deal, launch.findings, decisions or launch.decisions(), today=today, launch=launch)


def test_a_requirement_shows_the_day_its_test_passed():
    rows = {row["id"]: row for row in finished()["rows"]}
    assert [rows[name]["passed"] for name in ("R01", "R02", "R03")] == [
        "September 12, 2025", "September 23, 2025", "September 29, 2025"]
    assert not any(row["due"]["over"] or "has passed" in row["due"]["said"] for row in rows.values())


def test_a_requirement_that_has_not_passed_shows_no_such_day():
    launch = small.changed(jobs=small.job("R03", runs=()))
    rows = {row["id"]: row for row in finished(launch=launch)["rows"]}
    assert (rows["R02"]["passed"], rows["R03"]["passed"]) == ("September 23, 2025", None)
    assert rows["R03"]["due"]["over"] is True


def test_a_test_counts_only_for_what_was_approved_before_it():
    """Somebody who opens the requirement again and approves it later has to run its test again."""
    made = small.LAUNCH.decisions()
    late = m.replace(made, items={**made.items, "R02": m.Decision("approve", "Eric", "2026-12-23T09:00:00-06:00")})
    out = m.replace(made, items={**made.items, "R02": m.Decision("leave_out", "Eric", "2025-09-02T09:00:00-05:00")})
    undecided = m.replace(made, items={name: choice for name, choice in made.items.items() if name != "R02"})
    for decisions in (late, out, undecided):
        assert next(row for row in finished(decisions)["rows"] if row["id"] == "R02")["passed"] is None


def test_a_smaller_point_answered_after_the_test_passed_changes_nothing_on_the_requirement():
    first, note = small.HISTORY.replies
    late = small.changed(replies=(first, m.replace(note, answered="2025-10-02")))
    shown = next(row for row in finished(launch=late)["rows"] if row["id"] == "R02")
    assert (shown["passed"], shown["since"]) == ("September 23, 2025", [])


def test_nobody_has_to_set_a_plan_date_once_every_test_has_passed():
    assert finished()["events_warning"] is None
    open_still = finished(launch=small.changed(jobs=small.job("R03", runs=())))
    assert open_still["events_warning"].startswith("The date for kickoff, September 8, 2025, has passed.")


def test_the_page_says_where_the_launch_record_comes_from_and_when_the_system_went_live():
    source = {"about": "Written for the tests.", "label": "for the tests"}
    assert finished()["record"] == {**source, "live": "September 30, 2025"}
    waiting = [m.replace(step, done=None) if step.id in ("go_live", "closed") else step for step in small.HISTORY.steps]
    assert finished(launch=small.changed(steps=tuple(waiting)))["record"]["live"] is None
    assert page()["record"] is None
