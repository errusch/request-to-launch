from request_to_launch import lines


def source(page, doc="contract"):
    return {"doc": doc, "page": page, "quote": f"words on page {page}"}


def row(row_id="R01", **changes):
    base = {"id": row_id, "text": "Give support", "trail": "kept", "change": None, "test": "Passes when it works",
            "request_ids": [], "proposal_ids": ["S001"], "contract_ids": ["C001"], "due": {"kind": "none"}}
    return {**base, **changes}


def fix(row_id="R01", **changes):
    base = {"id": row_id, "reason": "Page 12 says so", "text": "Give support by phone", "trail": "changed",
            "change": "The proposal says all day, the contract office hours.", "test": "Passes when a call is answered",
            "add": [], "remove": [], "due": []}
    return {**base, **changes}


def test_a_long_list_is_shared_evenly():
    parts = lines.shares([row(f"R{n}") for n in range(292)])
    assert [len(part) for part in parts] == [73, 73, 73, 73]
    assert [len(part) for part in lines.shares([row()] * 80)] == [40, 40]
    assert lines.shares([]) == []


def test_corrections_replace_the_words_of_their_line_only():
    first, second = lines.corrected([row("R01"), row("R02")], [fix("R02", change="null")])
    assert (first["text"], first["added"]) == ("Give support", [])
    assert (second["text"], second["trail"], second["change"]) == ("Give support by phone", "changed", None)


def test_an_item_leaves_a_line_only_when_another_line_holds_it():
    rows = [row("R01", contract_ids=["C001", "C002"]), row("R02", proposal_ids=[], contract_ids=["C002"])]
    corrected = lines.corrected(rows, [fix(remove=["C001", "C002"])])
    assert corrected[0]["contract_ids"] == ["C001"]


def test_the_last_line_that_holds_an_item_keeps_it():
    rows = [row("R01", contract_ids=["C001", "C002"]), row("R02", contract_ids=["C002", "C003"])]
    first, second = lines.corrected(rows, [fix("R01", remove=["C002"]), fix("R02", remove=["C002"])])
    assert (first["contract_ids"], second["contract_ids"]) == (["C001"], ["C002", "C003"])


def test_a_line_never_gives_up_its_only_page():
    rows = [row("R01", proposal_ids=[]), row("R02", proposal_ids=[])]
    bare = lines.corrected(rows, [fix("R01", remove=["C001"])])[0]
    assert bare["contract_ids"] == ["C001"]
    replaced = lines.corrected(rows, [fix("R01", remove=["C001"], add=[source(716)])])[0]
    assert (replaced["contract_ids"], replaced["added"]) == ([], [source(716)])


def on_a_page(quote):
    return quote["page"] < 800


def test_a_correction_without_a_real_quote_is_not_used():
    looks = [{"right": [], "fixes": [fix("R01", add=[source(900)]), fix("R02", add=[source(716), source(900)])]}]
    used, unused = lines.sort_fixes([row("R01"), row("R02")], looks, on_a_page)
    assert [one["id"] for one in used] == ["R02"]
    fault = "None of its quotes is on a page of the deal's documents."
    assert unused == [{"what": "correction not used", "detail": fault, "id": "R01"}]


def test_the_background_paper_proves_no_line():
    explains = source(708, "background")
    looks = [{"right": [], "fixes": [fix("R01", add=[explains]), fix("R02", add=[source(716), explains])]}]
    used, unused = lines.sort_fixes([row("R01"), row("R02")], looks, on_a_page)
    assert [(one["id"], one["add"]) for one in used] == [("R02", [source(716)])]
    assert [one["id"] for one in unused] == ["R01"]


def test_a_second_correction_of_a_line_and_one_for_no_line_are_named():
    looks = [{"right": [], "fixes": [fix("R01"), fix("R01", text="Again"), fix("R99")]}]
    used, unused = lines.sort_fixes([row("R01")], looks, on_a_page)
    assert [one["text"] for one in used] == ["Give support by phone"]
    assert [(one["id"], one["detail"]) for one in unused] == [
        ("R01", "The line had been corrected already."), ("R99", "There is no such line.")]


def test_the_report_names_what_was_done_and_what_was_passed_over():
    looks = [{"right": ["R02"], "fixes": [fix("R01"), fix("R99")]}]
    rows = [row("R01"), row("R02"), row("R03")]
    said = lines.report(rows, looks, *lines.sort_fixes(rows, looks, on_a_page))
    assert [(one["what"], one["id"]) for one in said] == [
        ("line corrected", "R01"), ("correction not used", "R99"), ("line not looked at twice", "R03")]


def test_a_corrected_date_brings_its_own_quote():
    proof = source(716)
    timing = {"kind": "from_event", "date": None, "event": "contract_start", "days": 0, "business_days": False,
              "text": "prior to the commencement of this Agreement", "proof": [proof]}
    due = lines.corrected([row()], [fix(due=[timing])])[0]["due"]
    assert (due["event"], due["source"], due["source_item"]) == ("contract_start", proof, None)
    assert lines.corrected([row()], [fix()])[0]["due"] == {"kind": "none"}


def fitted(trail="kept", change=None, asked=(), promised=(), signed=()):
    found = lines.fit({"trail": trail, "change": change, "asked": asked, "promised": promised, "signed": signed})
    return found["trail"], found["change"]


def test_the_trail_follows_the_pages():
    contract, proposal, request = [source(712)], [source(764, "proposal")], [source(900, "request")]
    assert fitted("changed", "Only here", signed=contract) == ("new_in_contract", None)
    assert fitted("promised_only", signed=contract, promised=proposal) == ("kept", None)
    assert fitted("kept", "Ten days, then five", signed=contract, asked=request) == ("changed", "Ten days, then five")
    assert fitted("kept", "Ranks fifth", promised=proposal, asked=request) == ("promised_only", "Ranks fifth")
    assert fitted("new_in_contract", asked=request) == ("asked_only", None)


def test_a_clash_needs_two_pages():
    assert fitted("contradicts", "Free, then charged", signed=[source(759), source(761)])[0] == "contradicts"
    assert fitted("contradicts", signed=[source(759)])[0] == "new_in_contract"


def test_a_line_without_any_page_is_left_alone():
    assert fitted("kept") == ("kept", None)


OLDER = [{"what": "The customer's question list", "written_by": "both", "first_page": 728, "last_page": 755}]


def test_a_contract_line_from_an_older_paper_names_it():
    inside = {"trail": "new_in_contract", "signed": [source(728), source(755)]}
    assert lines.origin(inside, OLDER) == "The customer's question list"
    assert lines.origin({**inside, "signed": [source(728), source(757)]}, OLDER) is None
    assert lines.origin({**inside, "trail": "kept"}, OLDER) is None
    assert lines.origin({**inside, "signed": []}, OLDER) is None
