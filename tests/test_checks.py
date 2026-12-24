import pytest

from request_to_launch import checks

PAGES = {
    "contract": {
        713: "The Contract Documents consist of this Agreement and the Contractor's Proposal.",
        716: "no later than ten (10) days prior to the commencement of any Work under this Agreement",
        720: "The Work shall be finished by March 1, 2027 at the latest.",
        760: "Annual Support Package $ included in per user license",
        761: "Year 2\nSupport and Maintenance $6,798.00\nYear 3\nSupport and Maintenance $7,001.94",
    },
    "request": {909: "Provide Annual maintenance and support services for every licensed user of the system."},
}


def problem(**changes):
    base = {
        "id": "P01", "title": "Support is included on one page and charged on another", "detail": "d", "kind": "price",
        "level": "before_work", "level_rule": "money_in_dispute", "ask": "vendor", "question": "Which is right?",
        "sources": [
            {"doc": "contract", "page": 760, "quote": "Annual Support Package $ included in per user license"},
            {"doc": "contract", "page": 761, "quote": "Support and Maintenance $6,798.00"},
            {"doc": "contract", "page": 761, "quote": "Support and Maintenance $7,001.94"},
        ],
        "requirement_ids": ["R01"], "amount": "13799.94", "amount_parts": ["6798.00", "7001.94"],
        "check": "stands", "check_reason": "",
    }
    return {**base, **changes}


def test_exact_quotes_pass():
    kept, notes = checks.check_sources(problem()["sources"], PAGES)
    assert len(kept) == 3
    assert notes == []


def test_a_quote_on_the_wrong_page_is_moved_to_the_right_one():
    kept, notes = checks.check_sources(
        [{"doc": "contract", "page": 760, "quote": "Support and Maintenance $6,798.00"}], PAGES)
    assert kept[0]["page"] == 761
    assert notes[0]["what"] == "page corrected"


def test_a_quote_with_a_wrong_ending_is_cut_to_the_exact_part():
    words = "Provide Annual maintenance and support services for every licensed user at no cost"
    kept, notes = checks.check_sources([{"doc": "request", "page": 909, "quote": words}], PAGES)
    assert kept[0]["quote"] == "Provide Annual maintenance and support services for every licensed user"
    assert notes[0]["what"] == "quote shortened"


def test_made_up_words_are_removed():
    kept, notes = checks.check_sources([{"doc": "contract", "page": 761, "quote": "Free support for ten years"}], PAGES)
    assert kept == []
    assert notes[0]["what"] == "quote not found"


def test_an_amount_that_adds_up_stays():
    fixed, notes = checks.check_amount(problem(), PAGES)
    assert fixed["amount"] == "13799.94"
    assert notes == []


def test_words_among_the_parts_of_a_sum_are_left_out():
    fixed, _ = checks.check_amount(problem(amount_parts=["$6,798.00", "7001.94", "(yearly)"]), PAGES)
    assert (fixed["amount"], fixed["amount_parts"], len(fixed["amount_working"])) == ("13799.94", ["6798.00", "7001.94"], 2)
    fixed, _ = checks.check_amount(problem(amount="6798.00", amount_parts=["$6,798.00 per year"]), PAGES)
    assert (fixed["amount"], fixed["amount_parts"], fixed["amount_working"]) == ("6798.00", [], [""])


def test_an_amount_that_does_not_add_up_is_removed():
    fixed, notes = checks.check_amount(problem(amount="14000.00"), PAGES)
    assert fixed["amount"] is None
    assert "13,799.94" in notes[0]["detail"]


def test_an_amount_that_is_not_on_the_cited_pages_is_removed():
    fixed, notes = checks.check_amount(problem(amount="500.00", amount_parts=["500.00"]), PAGES)
    assert fixed["amount"] is None
    assert "500.00" in notes[0]["detail"]


LICENSES = {"contract": {
    759: "19 users at $165.00\nSoftware Licensing Subtotal $16,065.00",
    761: "Year 2 Software Licensing $16,546.95\nYear 3 Software Licensing $17,043.36",
    762: "Another figure $20,000.00",
}}


def rise(pages=(759, 761), **changes):
    quotes = {759: "Software Licensing Subtotal $16,065.00", 761: "Year 2 Software Licensing $16,546.95",
              762: "Another figure $20,000.00"}
    sources = [{"doc": "contract", "page": page, "quote": quotes[page]} for page in pages]
    return problem(sources=sources, **{"amount": "1460.31", "amount_parts": ["481.95", "978.36"], **changes})


def test_an_amount_worked_out_from_two_printed_figures_stays_and_shows_how():
    fixed, notes = checks.check_amount(rise(), LICENSES)
    assert fixed["amount"] == "1460.31"
    assert fixed["amount_working"] == ["16546.95-16065.00", "17043.36-16065.00"]
    assert notes == []


def test_a_difference_counts_only_when_both_figures_are_on_the_cited_pages():
    fixed, notes = checks.check_amount(rise(pages=(761,)), LICENSES)
    assert fixed["amount"] is None
    assert "481.95" in notes[0]["detail"]


def test_a_difference_of_numbers_that_are_not_money_does_not_count():
    fixed, _ = checks.check_amount(rise(amount="146.00", amount_parts=["146.00"]), LICENSES)  # 165 less 19 users
    assert fixed["amount"] is None


def test_a_printed_amount_needs_no_working():
    fixed, _ = checks.check_amount(problem(), PAGES)
    assert fixed["amount_working"] == ["", ""]


def due(**changes):
    base = {"kind": "from_event", "date": None, "event": "work_start", "days": -10, "business_days": False,
            "text": "Ten days before work", "source": {
                "doc": "contract", "page": 716, "quote": "no later than ten (10) days prior to the commencement"}}
    return {**base, **changes}


def test_a_day_count_that_is_on_the_page_stays():
    assert checks.check_due(due(), PAGES) == (due(), [])


def test_a_day_count_that_is_not_on_the_page_is_removed():
    fixed, notes = checks.check_due(due(days=-45), PAGES)
    assert fixed["kind"] == "none"
    assert "45" in notes[0]["detail"]


def test_a_stated_date_must_be_written_on_the_page():
    source = {"doc": "contract", "page": 720, "quote": "finished by March 1, 2027 at the latest"}
    good = due(kind="stated", date="2027-03-01", event=None, days=None, source=source)
    assert checks.check_due(good, PAGES)[0]["kind"] == "stated"
    assert checks.check_due({**good, "date": "2027-04-01"}, PAGES)[0]["kind"] == "none"


@pytest.mark.parametrize("written", [
    "Deliver by March 1st, 2027.", "Deliver on the 1st day of March, 2027.", "Deliver on the 1 st day of March 2027.",
    "Deliver by 03/01/2027.", "Deliver by\nMarch\n1, 2027.", "DELIVER BY MARCH 1, 2027 AT THE LATEST", "due 1 March 2027",
])
def test_a_date_is_recognised_however_it_is_written(written):
    pages = {"contract": {720: written}}
    stated = due(kind="stated", date="2027-03-01", event=None, days=None,
                 source={"doc": "contract", "page": 720, "quote": "Deliver"})
    assert checks.check_due(stated, pages)[0]["kind"] == "stated"


@pytest.mark.parametrize("written", ["Deliver by March 11, 2027.", "Deliver by 13/01/2027.", "due 11 March 2027"])
def test_a_date_inside_another_date_does_not_count(written):
    stated = due(kind="stated", date="2027-03-01", event=None, days=None,
                 source={"doc": "contract", "page": 720, "quote": "Deliver"})
    assert checks.check_due(stated, {"contract": {720: written}})[0]["kind"] == "none"


@pytest.mark.parametrize("days,written", [
    (14, "two (2) weeks after kickoff"), (365, "one (1) year after final acceptance"), (90, "within 3 months of go-live"),
    (45, "forty-five (45) calendar days"), (-7, "one week before testing"), (730, "2 years"),
])
def test_weeks_months_and_years_count_as_days(days, written):
    assert checks.check_due(due(days=days), {"contract": {716: written}})[0]["days"] == days


@pytest.mark.parametrize("days,written", [(14, "2 users"), (365, "1 page a year"), (21, "two weeks"), (10, "110 days")])
def test_a_number_without_its_unit_does_not_count(days, written):
    assert checks.check_due(due(days=days), {"contract": {716: written}})[0]["kind"] == "none"


def test_totals_are_added_up_again():
    rows = checks.check_totals([
        {"label": "Year 2", "stated": "23344.95", "parts": ["16546.95", "6798.00"], "adds_up": "yes"},
        {"label": "Wrong", "stated": "100.00", "parts": ["60.00", "30.00"], "adds_up": "yes"},
        {"label": "Blank", "stated": None, "parts": [], "adds_up": "cannot_check"},
    ])
    assert [row["result"] for row in rows] == ["adds up", "off by 10.00", "not checked"]


def test_no_more_than_eight_block_the_start_and_the_biggest_money_goes_first():
    money = [problem(id=f"P{n:02}", title=f"Money {n}", amount=f"{n}00.00", amount_parts=[]) for n in range(1, 8)]
    papers = problem(id="P90", title="Copy is not signed", level_rule="start_paper_missing", amount=None)
    unpriced = [problem(id=f"P9{n}", title=f"No price {n}", level_rule="deliverable_without_price", amount=None)
                for n in range(1, 3)]
    ranked, held = checks.rank([*unpriced, papers, *money])
    top = [p["title"] for p in ranked if p["level"] == "before_work"]
    assert top == [*(f"Money {n}" for n in range(7, 0, -1)), "Copy is not signed"]
    assert [p["title"] for p in ranked if p["level"] == "before_launch"] == ["No price 1", "No price 2"]
    assert held == 0


def test_long_lists_are_cut_to_fifteen_and_the_rest_is_counted():
    many = [problem(id=f"P{n:02}", title=f"Item {n}", level="before_launch", level_rule="blocks_launch_test",
                    amount=None) for n in range(1, 21)]
    ranked, held = checks.rank(many)
    assert sum(p["level"] != "note" for p in ranked) == 15
    assert held == 5
    assert len(ranked) == 20


def test_a_level_without_a_reason_goes_down():
    ranked, _ = checks.rank([problem(level_rule="worth_knowing")])
    assert ranked[0]["level"] == "note"


def test_every_line_that_was_read_has_to_be_somewhere():
    items = [{"id": "C001"}, {"id": "C002"}, {"id": "C003"}]
    rows = [{"request_ids": [], "proposal_ids": [], "contract_ids": ["C001"]}]
    report = checks.coverage(items, rows, [{"item_id": "C002", "reason": "Court location"}])
    assert (report["read"], report["in_plan"], report["set_aside"]) == (3, 1, 1)
    assert report["missing"] == ["C003"]


def test_ids_stay_the_same_when_the_papers_are_read_again():
    def row(row_id, quote):
        return {"id": row_id, "asked": [], "promised": [], "signed": [{"doc": "contract", "page": 1, "quote": quote}]}

    old = [row("R01", "Provide four training sessions"), row("R02", "Move all existing records")]
    new = [row("R01", "Move all existing records"), row("R02", "Send monthly invoices")]
    assert checks.keep_ids(new, old, "R") == {"R01": "R02", "R02": "R03"}


def test_lines_keep_their_numbers_when_they_come_back_in_another_order():
    def line(line_id, quote):
        return {"id": line_id, "asked": [], "promised": [], "signed": [{"doc": "contract", "page": 1, "quote": quote}]}

    old = [line("R07.1", "Provide four training sessions"), line("R07.2", "Move all existing records")]
    new = [line("a", "Move all existing records"), line("b", "Provide four training sessions"), line("c", "Send invoices")]
    assert checks.keep_ids(new, old, "R07.", digits=1) == {"a": "R07.2", "b": "R07.1", "c": "R07.3"}
