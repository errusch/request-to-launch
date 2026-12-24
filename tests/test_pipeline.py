"""Runs the whole reading with recorded answers in place of Claude, on the real price pages."""
import json
import shutil
from pathlib import Path

import pytest

from request_to_launch import pipeline, problems
from request_to_launch.engine import Answer
from request_to_launch.store import DealFolder

PRICES = Path(__file__).parent / "fixtures" / "price_pages.pdf"
PICTURES = Path(__file__).parent / "fixtures" / "picture_pages.pdf"


def item(item_id, page, quote, text, **extra):
    return {"id": item_id, "page": page, "quote": quote, "text": text, "who_acts": "vendor", "role": None,
            "date_rule": None, "quantity": None, "price": None, "group": "Support", **extra}


ITEMS = [
    item("C001", 759, "Annual Support Package", "Support is part of the license."),
    item("C002", 761, "Support and Maintenance $6,798.00", "Support is charged in year 2."),
    item("C003", 761, "Grand Total (Years 1,2,3) $87,955.25", "The three year total."),
    item("C004", 761, "Year 2 Total $23,344.95", "The year 2 total."),
]
DUE = {"kind": "none", "date": None, "event": None, "days": None, "business_days": False, "text": "No date given",
       "source_item": None}
ROW = {"id": "R01", "text": "Provide support for three years", "group": "Support", "request_ids": [],
       "proposal_ids": [], "contract_ids": ["C001", "C002"], "trail": "new_in_contract", "change": None,
       "test": "Passes when the year 2 invoice matches the agreed price.", "evidence": "Invoice", "owner": "vendor",
       "owner_role": None, "accepted_by": None, "needs": None, "depends_on": [], "due": DUE}


def quote(page, words, doc="contract"):
    return {"doc": doc, "page": page, "quote": words}


def found(problem_id, title, **extra):
    base = {"id": problem_id, "title": title, "detail": "Page 759 and page 761 disagree.", "kind": "conflict",
            "level": "before_work", "level_rule": "money_in_dispute",
            "quotes": [quote(759, "Annual Support Package"), quote(761, "Support and Maintenance $6,798.00"),
                       quote(761, "Support and Maintenance $7,001.94")],
            "requirement_ids": ["R01"], "amount": "13799.94", "amount_parts": ["6798.00", "7001.94"],
            "ask": "vendor", "question": "Is support included?"}
    return {**base, **extra}


def verdict(problem_id, choice, **extra):
    return {"problem_id": problem_id, "verdict": choice, "reason": "Looked on every page.", "answered_by": [],
            "duplicate_of": None, "new_title": None, "new_detail": None, "new_question": None, "new_level": "unchanged",
            "new_level_rule": "unchanged", **extra}


ANSWERS = {
    "ground_rules": {"totals": [{"label": "Year 2", "stated": "23344.95", "parts": ["16546.95", "6798.00"],
                                 "adds_up": "yes", "covers": "", "sources": []}]},
    "read_contract": {"items": ITEMS},
    "compare": {
        "rows": [ROW, {**ROW, "id": "R02", "text": "Show support on each invoice", "contract_ids": ["C002"]},
                 {**ROW, "id": "R03", "text": "Pay interest on a late payment", "contract_ids": ["C003"]}],
        "not_used": [{"item_id": "C004", "reason": "Repeats another line"}]},
    "check_lines": {"right": ["R01", "R02", "R03"], "fixes": []},
    "group_rows": {"requirements": [
        {"id": "G01", "text": "Settle what support costs for three years", "group": "Support", "row_ids": ["R01", "R02"],
         "test": "Passes when the invoice matches the agreed price.", "evidence": "Invoice", "owner": "vendor",
         "owner_role": None, "accepted_by": None, "needs": None, "due_row": None, "depends_on": [],
         "ready_by": "work_start"}],
        "standing": [{"text": "Interest on late payment", "row_ids": ["R03"], "reason": "Applies only to a late payment"}]},
    "order_work": {"order": [{"id": "G01", "after": []}]},
    "find_problems": {
        "checks": [{"check": "price_vs_included", "result": "found", "note": "", "pages": [761], "problem_ids": ["P01"]}],
        "problems": [
            found("P01", "Support is included and also charged"),
            found("P02", "Support price again", requirement_ids=["R02"]),
            found("P03", "Total is wrong", quotes=[quote(761, "Free support for ten years")]),
            found("P04", "License price is high", level="before_launch", level_rule="blocks_launch_test"),
        ]},
    "ask_facts": {"facts": []},
    "skeptic": {"verdicts": [
        verdict("P01", "keep"),
        verdict("P02", "drop", duplicate_of="P01"),
        verdict("P04", "soften", new_title="License price needs a unit", new_level="note", new_level_rule="worth_knowing"),
    ]},
}


class Recorded:
    name = "recorded"

    def __init__(self, **answers):
        self.jobs, self.prompts, self.answers = [], {}, {**ANSWERS, **answers}

    def ask(self, job, system, prompt, schema, pictures=()):
        self.jobs.append(job)
        self.prompts[job] = prompt
        return Answer(json.loads(json.dumps(self.answers[job])), seconds=1.0, cost=0.1)


def price_pages(path):
    """A deal with nothing but the three price pages of its contract."""
    (path / "pdf").mkdir()
    shutil.copy(PRICES, path / "pdf" / "contract.pdf")
    (path / "deal.json").write_text(json.dumps({
        "id": "price-pages", "title": "Document system", "customer": "A city", "vendor": "A vendor", "value": "87955.25",
        "source_url": "https://example.gov/packet.pdf",
        "documents": [{"role": "contract", "label": "Contract", "pdf": "pdf/contract.pdf", "first_page": 759}]}))
    return DealFolder(path)


@pytest.fixture
def folder(tmp_path):
    return price_pages(tmp_path)


def first_reading(kept):
    return pipeline.read_deal(kept, Recorded(), kept.path / "work", say=lambda _: None)


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    """One reading for every test that only looks at it. Findings cannot be changed once they are made."""
    return first_reading(price_pages(tmp_path_factory.mktemp("deal")))


def test_the_good_catch_comes_first_with_its_money(result):
    top = result.problems[0]
    assert (top.id, top.title, top.amount) == ("P01", "Support is included and also charged", "13799.94")
    assert top.sources[0].boxes


def test_a_problem_without_a_real_quote_is_dropped(result):
    dropped = {entry.problem.title: entry.reason for entry in result.dropped}
    assert "no quote" in dropped["Total is wrong"].lower()


def test_a_repeat_is_dropped_and_names_the_first_one(result):
    dropped = {entry.problem.title: entry.reason for entry in result.dropped}
    assert dropped["Support price again"].startswith("Same as: Support is included and also charged.")


def test_a_repeat_hands_its_lines_to_the_problem_that_stays(result):
    assert [line.problems for line in result.requirements[0].lines] == [("P01", "P02"), ("P01",)]


def repeats(**targets):
    """Raw answers where each problem is called a repeat of another one."""
    return ([found(name, f"Problem {name}", requirement_ids=[f"R{name[1:]}"]) for name in targets],
            [verdict(name, "drop" if target else "keep", duplicate_of=target) for name, target in targets.items()])


PAGES = {"contract": {759: "Annual Support Package",
                      761: "Support and Maintenance $6,798.00 Support and Maintenance $7,001.94"}}


def test_a_repeat_of_a_repeat_goes_to_the_one_that_stays():
    kept, dropped, _ = problems.sort_out(*repeats(P01="P02", P02="P03", P03=None), PAGES)
    assert [(p["id"], sorted(p["requirement_ids"])) for p in kept] == [("P03", ["R01", "R02", "R03"])]
    assert len(dropped) == 2


def test_two_problems_that_point_at_each_other_do_not_both_go():
    kept, dropped, _ = problems.sort_out(*repeats(P01="P02", P02="P01"), PAGES)
    assert ([p["id"] for p in kept], len(dropped)) == (["P02"], 1)


def test_a_repeat_that_also_cites_a_page_still_hands_over_its_lines():
    listed, said = repeats(P01=None, P02="P01")
    said[1]["answered_by"] = [quote(759, "Annual Support Package")]
    kept, dropped, _ = problems.sort_out(listed, said, PAGES)
    assert [(p["id"], p["requirement_ids"]) for p in kept] == [("P01", ["R01", "R02"])]
    assert dropped[0]["reason"].startswith("Same as: Problem P01.")


def test_a_repeat_of_an_answered_problem_goes_with_it():
    listed, said = repeats(P01=None, P02="P01")
    said[0].update(verdict="drop", answered_by=[quote(759, "Annual Support Package")])
    kept, dropped, _ = problems.sort_out(listed, said, PAGES)
    assert kept == []
    assert [(entry["problem"]["id"], entry["source"]["page"]) for entry in dropped] == [("P01", 759), ("P02", 759)]


def test_a_repeat_of_a_problem_without_a_quote_stays():
    listed, said = repeats(P01=None, P02="P01")
    listed[0]["quotes"] = [quote(761, "Free support for ten years")]
    kept, _, _ = problems.sort_out(listed, said, PAGES)
    assert [p["id"] for p in kept] == ["P02"]


def test_a_softened_problem_uses_the_corrected_words(result):
    soft = next(p for p in result.problems if p.title == "License price needs a unit")
    assert (soft.level, soft.check) == ("note", "softened")


def test_a_row_whose_own_contract_pages_disagree_says_so(result):
    row = result.requirements[0]
    assert row.trail == "contradicts"
    assert row.problems == ("P01", "P02")
    assert [s.page for s in row.signed] == [759, 761]


CLASH = {**ROW, "id": "R04", "text": "Settle whether support costs extra in year 2", "trail": "contradicts",
         "change": "One page includes support, another one charges it."}


def with_clash(**answers):
    """The same deal with one more line whose pages disagree, and no question about it."""
    plan, groups = ANSWERS["compare"], ANSWERS["group_rows"]
    group = {**groups["requirements"][0], "id": "G02", "text": CLASH["text"], "row_ids": ["R04"]}
    return {"compare": {**plan, "rows": [*plan["rows"], CLASH]},
            "check_lines": {"right": ["R01", "R02", "R03", "R04"], "fixes": []},
            "group_rows": {**groups, "requirements": [*groups["requirements"], group]}, **answers}


def test_pages_that_disagree_always_get_a_question(folder):
    asked = found("P01", "Support is both included and charged in year 2", requirement_ids=["R04"])
    claude = Recorded(**with_clash(ask_clashes={"problems": [asked]}))
    result = pipeline.read_deal(folder, claude, folder.path / "work", say=lambda _: None)
    row = next(row for row in result.requirements if row.text == CLASH["text"])
    one = next(problem for problem in result.problems if problem.id in row.problems)
    assert (one.title, one.kind, one.check) == (asked["title"], "conflict", "stands")
    assert one.check_reason == "A second reading of these pages found the same conflict."
    shown = claude.prompts["ask_clashes"]
    assert CLASH["change"] in shown and "Annual Support Package" in shown and "Pay interest" not in shown


def test_the_order_of_the_work_is_asked_for_by_itself(folder):
    order = {"order": [{"id": "G01", "after": []}, {"id": "G02", "after": ["G01"]}]}
    claude = Recorded(**with_clash(ask_clashes={"problems": []}, order_work=order))
    result = pipeline.read_deal(folder, claude, folder.path / "work", say=lambda _: None)
    ids = {row.text: row.id for row in result.requirements}
    last = next(row for row in result.requirements if row.text == CLASH["text"])
    assert last.depends_on == (ids["Settle what support costs for three years"],)
    assert '"stage": "work_start"' in claude.prompts["order_work"]


def test_a_clash_that_a_question_covers_is_not_asked_about_twice(folder):
    covered = [found("P01", "Support is included and also charged", requirement_ids=["R01", "R04"])]
    claude = Recorded(**with_clash(find_problems={**ANSWERS["find_problems"], "problems": covered}))
    pipeline.read_deal(folder, claude, folder.path / "work", say=lambda _: None)
    assert "ask_clashes" not in claude.jobs


FACT = {"id": "F01", "title": "Number of support calls a year is not given", "ask": "customer", "requirement_ids": ["R01"],
        "detail": "The price page lists support. No page says how much of it the customer needs.",
        "quotes": [quote(759, "Annual Support Package")], "question": "How many support calls do you make in a year?"}


def with_facts(*verdicts, **answers):
    """The same deal, with a reader who also lists what the people who do the work have to know."""
    said = {"verdicts": [*ANSWERS["skeptic"]["verdicts"], *verdicts]}
    return Recorded(**{"ask_facts": {"facts": [FACT]}, "skeptic": said, **answers})


def test_a_fact_that_no_page_gives_becomes_a_smaller_question(folder):
    claude = with_facts(verdict("F01", "keep"))
    result = pipeline.read_deal(folder, claude, folder.path / "work", say=lambda _: None)
    one = next(problem for problem in result.problems if problem.title == FACT["title"])
    assert (one.kind, one.level, one.ask, one.amount) == ("fact", "note", "customer", None)
    assert one.sources[0].page == 759
    assert one.id in result.requirements[0].problems
    assert "Support is included and also charged" in claude.prompts["ask_facts"]


def test_a_fact_that_a_page_gives_is_not_asked_for(folder):
    claude = with_facts(verdict("F01", "drop", answered_by=[quote(761, "Year 2 Total $23,344.95")]))
    result = pipeline.read_deal(folder, claude, folder.path / "work", say=lambda _: None)
    assert FACT["title"] not in [problem.title for problem in result.problems]
    assert FACT["title"] in [entry.problem.title for entry in result.dropped]


@pytest.mark.parametrize(("others", "level", "rule"), [
    (15, "before_launch", "blocks_launch_test"), (15, "before_work", "start_paper_missing"),
    (1, "before_launch", "blocks_launch_test"),
])
def test_a_fact_stays_a_smaller_question_whatever_the_second_reader_says(folder, others, level, rule):
    blocks = {"level": "before_launch", "level_rule": "blocks_launch_test"}
    waiting = [found(f"P{number:02d}", f"Question {number}", **blocks) for number in range(1, others + 1)]
    raised = verdict("F01", "soften", new_level=level, new_level_rule=rule,
                     answered_by=[quote(759, "Annual Support Package")])
    claude = Recorded(ask_facts={"facts": [FACT]}, skeptic={"verdicts": [raised]},
                      find_problems={**ANSWERS["find_problems"], "problems": waiting})
    result = pipeline.read_deal(folder, claude, folder.path / "work", say=lambda _: None)
    levels = {problem.title: problem.level for problem in result.problems}
    assert levels.pop(FACT["title"]) == "note"
    assert set(levels.values()) == {"before_launch"}


def test_a_missing_price_on_two_pages_is_not_a_clash():
    pages = [{"doc": "contract", "page": page, "quote": "q"} for page in (759, 761)]
    problem = {"kind": "price", "level_rule": "money_in_dispute", "sources": pages}
    assert not pipeline._is_clash(problem)
    assert pipeline._is_clash({**problem, "kind": "conflict"})


def test_a_line_disagrees_only_when_both_pages_are_its_own():
    pages = [{"doc": "contract", "page": page, "quote": "q"} for page in (759, 761)]
    clash = {"id": "P01", "kind": "conflict", "level_rule": "money_in_dispute", "sources": pages,
             "requirement_ids": ["R01", "R02"]}
    both, one = {"id": "R01", "trail": "kept", "signed": pages}, {"id": "R02", "trail": "kept", "signed": pages[1:]}
    linked = pipeline._link([both, one], [clash])
    assert [(row["trail"], row["problems"]) for row in linked] == [("contradicts", ["P01"]), ("kept", ["P01"])]


def test_small_lines_become_a_checklist_with_their_own_pages(result):
    row = result.requirements[0]
    assert (row.text, len(result.requirements)) == ("Settle what support costs for three years", 1)
    assert [line.id for line in row.lines] == [f"{row.id}.1", f"{row.id}.2"]
    assert row.lines[1].signed[0].boxes
    assert row.lines[0].problems == ("P01", "P02")


def test_a_rule_that_needs_no_work_is_listed_apart(result):
    assert result.terms[0].reason == "Applies only to a late payment"
    assert result.terms[0].lines[0].text == "Pay interest on a late payment"


def second_look(**changes):
    """An answer of the reader who holds the lines against the pages."""
    fix = {"id": "R01", "reason": "Page 761 has the yearly charge.", "text": "Pay for support in years 2 and 3",
           "trail": "kept", "change": None, "test": "Passes when both invoices match the agreed price.", "add": [],
           "remove": [], "due": []}
    return {"right": ["R02"], "fixes": [{**fix, **changes}]}


def test_the_second_look_corrects_a_line_before_anything_else_uses_it(folder):
    new = [quote(761, "Year 3 Total $24,045.30"), quote(761, "Words that are on no page")]
    fixes = second_look(add=new, remove=["C001"])
    engine = Recorded(check_lines=fixes)
    found = pipeline.read_deal(folder, engine, folder.path / "work", say=lambda _: None)
    line = found.requirements[0].lines[0]
    assert line.text == "Pay for support in years 2 and 3"
    assert [source.quote for source in line.signed] == [
        "Annual Support Package", "Support and Maintenance $6,798.00", "Year 3 Total $24,045.30"]
    assert "Pay for support in years 2 and 3" in engine.prompts["group_rows"]
    assert "Pay for support in years 2 and 3" in engine.prompts["find_problems"]


def test_the_second_look_leaves_a_trace(folder):
    """Each note carries the final number of its line."""
    found = pipeline.read_deal(folder, Recorded(check_lines=second_look()), folder.path / "work", say=lambda _: None)
    said = {(entry["what"], entry["id"]) for entry in found.checks["changes"] if "what" in entry}
    assert {("line corrected", "R01.1"), ("line not looked at twice", "T1.1")} <= said


def test_a_line_from_an_older_paper_inside_the_contract_says_so(folder):
    ground = {**ANSWERS["ground_rules"], "carried_in": [
        {"what": "The vendor's price sheet", "written_by": "vendor", "first_page": 759, "last_page": 761}]}
    found = pipeline.read_deal(folder, Recorded(ground_rules=ground), folder.path / "work", say=lambda _: None)
    assert found.requirements[0].lines[1].origin == "The vendor's price sheet"


def test_new_words_of_a_softened_problem_bring_their_page(folder):
    softer = {"verdicts": [verdict("P01", "keep"), verdict("P02", "drop", duplicate_of="P01"), verdict(
        "P04", "soften", new_title="License price needs a unit", answered_by=[quote(761, "Year 3 Total $24,045.30")])]}
    found = pipeline.read_deal(folder, Recorded(skeptic=softer), folder.path / "work", say=lambda _: None)
    soft = next(p for p in found.problems if p.title == "License price needs a unit")
    assert soft.sources[-1].quote == "Year 3 Total $24,045.30"


def test_an_amount_printed_twice_in_a_row_is_marked_at_the_total():
    unit, total, below = (0.5, 0.2, 0.6, 0.22), (0.8, 0.2, 0.9, 0.22), (0.5, 0.4, 0.6, 0.42)
    assert pipeline._last_in_row((unit, total, below)) == (total, below)


def test_every_line_is_counted(result):
    cover = result.checks["coverage"]
    assert (cover["read"], cover["in_plan"], cover["set_aside"], cover["missing"]) == (4, 3, 1, [])
    assert result.checks["totals"][0]["result"] == "adds up"


def test_a_requirement_needs_a_quote_that_is_on_its_page(folder):
    """Without one nobody could check it. The passage it came from is listed as set aside, with the reason."""
    wrong = item("C005", 761, "Free training for ten years", "Training is free for ten years.")
    rows = [*ANSWERS["compare"]["rows"], {**ROW, "id": "R04", "text": "Give free training", "contract_ids": ["C005"]}]
    engine = Recorded(read_contract={"items": [*ITEMS, wrong]}, compare={**ANSWERS["compare"], "rows": rows})
    kept = pipeline.read_deal(folder, engine, folder.path / "work", say=lambda _: None)
    assert [row.text for row in kept.requirements] == ["Settle what support costs for three years"]
    cover = kept.checks["coverage"]
    assert (cover["read"], cover["in_plan"], cover["set_aside"], cover["missing"]) == (5, 3, 2, [])
    assert cover["reasons"]["C005"] == "Its quote isn't on the page it names."


def test_an_explanation_names_the_final_numbers(folder):
    """Claude explains a line it set aside with the numbers of its first list. The reader only knows the final ones."""
    aside = [{"item_id": "C004", "reason": "The charge itself is in R01 to R03. Section R1 stays."}]
    kept = pipeline.read_deal(folder, Recorded(compare={**ANSWERS["compare"], "not_used": aside}), folder.path / "work",
                              say=lambda _: None)
    assert kept.checks["coverage"]["reasons"]["C004"] == (
        'The charge itself is in R01 and the standing rules under "Interest on late payment". Section R1 stays.')


def test_a_check_points_to_the_final_number_of_its_question(folder):
    """Two of the four questions on Claude's list were dropped, so its fourth one became the second."""
    listed = ANSWERS["find_problems"]
    answers = {**listed, "checks": [{**listed["checks"][0], "problem_ids": ["P03", "P04", "P01"]}]}
    kept = pipeline.read_deal(folder, Recorded(find_problems=answers), folder.path / "work", say=lambda _: None)
    titles = {p.id: p.title for p in kept.problems}
    assert [titles[i] for i in kept.checks["questions_asked"][0]["problem_ids"]] == [
        "License price needs a unit", "Support is included and also charged"]


def test_pictures_of_the_cited_pages_are_saved(folder):
    first_reading(folder)
    assert folder.picture("contract", 761).exists()
    assert folder.drawn().pages["contract-761"].ends


def test_the_amounts_of_a_sum_are_found_on_the_cited_pages(result):
    places = result.problems[0].amount_places
    assert [(p.page, p.quote) for p in places] == [(761, "6798.00"), (761, "7001.94")]
    assert all(place.boxes for place in places)


def test_a_second_run_uses_the_saved_answers(folder):
    first_reading(folder)
    again = Recorded()
    pipeline.read_deal(folder, again, folder.path / "work", say=lambda _: None)
    assert again.jobs == []


def test_the_page_of_a_date_is_the_corrected_one(folder):
    dated = item("C009", 760, "Year 2 Total $23,344.95", "The year 2 total.")
    raw = {"items": {"contract": [dated]}, "ground": {}, "rows": [{**ROW, "contract_ids": ["C009"], "added": [], "due": {
        **DUE, "kind": "stated", "date": "2027-03-01", "text": "By March 1, 2027", "source_item": "C009"}}]}
    rows, _ = pipeline._rows(raw, {"contract": {760: "", 761: "Year 2 Total $23,344.95 due March 1, 2027"}})
    assert (rows[0]["due"]["kind"], rows[0]["due"]["source"]["page"]) == ("stated", 761)


def cells(top, *texts):
    return {"top": top, "bottom": top + 30, "cells": [{"text": text, "left": 50 + 300 * n, "right": 250 + 300 * n}
                                                      for n, text in enumerate(texts)]}


PRICE_SHEET = {"pictures": [
    {"picture": 1, "lines": [cells(300, "Technical Support (Per Hour)", "$ Included in per user license cost")]},
    {"picture": 2, "lines": [cells(700, "Support and Maintenance", "$ 6,798.00"), cells(740, "[unreadable]")]}]}
SHEET_ITEMS = [item("S001", 767, "Technical Support (Per Hour) $ Included in per user license cost", "Support is included."),
               item("S002", 768, "Support and Maintenance $ 6,798.00", "Support is charged in year 2.")]


@pytest.fixture
def with_price_sheet(folder):
    """The same deal with a proposal whose prices are pasted pictures."""
    shutil.copy(PICTURES, folder.path / "pdf" / "proposal.pdf")
    deal = json.loads((folder.path / "deal.json").read_text())
    proposal = {"role": "proposal", "label": "Proposal", "pdf": "pdf/proposal.pdf", "first_page": 767}
    (folder.path / "deal.json").write_text(json.dumps({**deal, "documents": [*deal["documents"], proposal]}))
    row, *others = ANSWERS["compare"]["rows"]
    engine = Recorded(read_pictures=PRICE_SHEET, read_proposal={"items": SHEET_ITEMS}, compare={
        **ANSWERS["compare"], "rows": [{**row, "proposal_ids": ["S001", "S002"]}, *others]})
    found = pipeline.read_deal(folder, engine, folder.path / "work", say=lambda _: None)
    return engine, found


def test_prices_in_a_picture_are_copied_before_the_reading_starts(folder, with_price_sheet):
    engine, _ = with_price_sheet
    assert engine.jobs[0] == "read_pictures"
    assert "--- page 767, partly copied from a picture" in engine.prompts["read_proposal"]
    assert "Support and Maintenance   $ 6,798.00" in engine.prompts["read_proposal"]
    assert (folder.path / "work" / "read_pictures_proposal_1.json").exists()


def test_a_quote_from_a_picture_is_marked_on_the_page(folder, with_price_sheet):
    promised = with_price_sheet[1].requirements[0].lines[0].promised
    assert [(source.page, len(source.boxes)) for source in promised] == [(767, 2), (768, 2)]
    assert "proposal-768" in folder.drawn().pages


def test_words_nobody_could_read_are_named(with_price_sheet):
    assert with_price_sheet[1].checks["hard_to_read"] == {"proposal": [768]}


def test_a_document_without_any_words_stops_the_reading(folder, monkeypatch):
    monkeypatch.setattr(pipeline.documents, "read_pdf", lambda *_: {759: "", 760: ""})
    with pytest.raises(pipeline.documents.DocumentError, match="contract.pdf has no words"):
        pipeline.read_deal(folder, Recorded(), folder.path / "work", say=lambda _: None)


def test_a_new_reading_keeps_ids_that_already_have_decisions(folder):
    result = first_reading(folder)
    folder.save_findings(result)
    second = pipeline.read_deal(folder, Recorded(), folder.path / "work2", say=lambda _: None)
    assert [r.id for r in second.requirements] == [r.id for r in result.requirements]
    assert [p.id for p in second.problems] == [p.id for p in result.problems]
