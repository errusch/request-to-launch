import pytest

from request_to_launch import grouping

NO_TIMING = {"kind": "none", "date": None, "event": None, "days": None, "business_days": False, "text": "No date given",
             "source": None}


def source(page, doc="contract"):
    return {"doc": doc, "page": page, "quote": f"words on page {page}"}


def timing(days):
    return {**NO_TIMING, "kind": "from_event", "event": "work_start", "days": days, "text": "Before", "source": source(716)}


def line(row_id, trail="kept", **changes):
    base = {
        "id": row_id, "text": f"Line {row_id}", "group": "Setup", "trail": trail, "change": None,
        "test": f"Passes when {row_id} works", "accepted_by": None, "evidence": "Report", "owner": "vendor",
        "owner_role": None, "needs": None, "depends_on": [], "asked": [source(900, "request")], "promised": [],
        "signed": [source(712)], "problems": [], "covers": [f"C{row_id}"], "due": NO_TIMING, "origin": None,
    }
    return {**base, **changes}


def entry(entry_id, *row_ids, **changes):
    base = {
        "id": entry_id, "text": f"Requirement {entry_id}", "group": "Setup", "row_ids": list(row_ids),
        "test": "Passes when a person sees it work", "evidence": "Signed list", "owner": "vendor", "owner_role": None,
        "accepted_by": None, "needs": None, "due_row": None, "depends_on": [], "ready_by": "testing",
    }
    return {**base, **changes}


def standing(*row_ids):
    return {"row_ids": list(row_ids), "text": "Ending the contract", "reason": "Applies only if something goes wrong"}


def grouped(rows, requirements=(), terms=(), serious=()):
    return grouping.group(rows, {"requirements": list(requirements), "standing": list(terms)}, serious=set(serious))


def test_lines_become_a_checklist_under_one_requirement():
    result = grouped([line("R01"), line("R02", signed=[source(713)])], [entry("G01", "R01", "R02")])
    requirement = result.requirements[0]
    assert requirement["text"] == "Requirement G01"
    assert [x["id"] for x in requirement["lines"]] == ["R01", "R02"]
    assert [s["page"] for s in requirement["signed"]] == [712, 713]
    assert [s["page"] for s in requirement["asked"]] == [900]
    assert requirement["covers"] == ["CR01", "CR02"]


def test_a_line_nobody_placed_becomes_its_own_requirement():
    result = grouped([line("R01"), line("R02")], [entry("G01", "R01")])
    assert [r["text"] for r in result.requirements] == ["Requirement G01", "Line R02"]
    assert result.notes == [{"id": "R02", "note": "Not placed by the grouping step, kept as its own requirement"}]


def test_each_requirement_says_which_stage_needs_it():
    result = grouped([line("R01"), line("R02")], [entry("G01", "R01", ready_by="work_start")])
    assert [r["ready_by"] for r in result.requirements] == ["work_start", "go_live"]


def test_titles_have_no_full_stop():
    result = grouped([line("R01")], [entry("G01", "R01", text="Set up scanning.")])
    assert result.requirements[0]["text"] == "Set up scanning"


def test_a_line_used_twice_counts_once():
    result = grouped([line("R01"), line("R02")], [entry("G01", "R01"), entry("G02", "R01", "R02")])
    assert [[x["id"] for x in r["lines"]] for r in result.requirements] == [["R01"], ["R02"]]


def test_made_up_lines_are_ignored():
    result = grouped([line("R01")], [entry("G01", "R01", "R77"), entry("G02", "R78")])
    assert len(result.requirements) == 1


def test_standing_terms_are_kept_apart_with_their_reason():
    result = grouped([line("R01"), line("R02")], [entry("G01", "R01")], [standing("R02")])
    assert len(result.requirements) == 1
    assert result.terms[0]["text"] == "Ending the contract"
    assert [x["id"] for x in result.terms[0]["lines"]] == ["R02"]


def test_a_standing_term_with_an_open_question_comes_back_as_a_requirement():
    rows = [line("R01"), line("R02", problems=["P01"]), line("R03", problems=["P02"])]
    result = grouped(rows, [entry("G01", "R01")], [standing("R02", "R03")], serious=["P01"])
    assert [r["text"] for r in result.requirements] == ["Requirement G01", "Line R02"]
    assert [x["id"] for x in result.terms[0]["lines"]] == ["R03"]


def test_a_standing_term_stays_when_a_requirement_already_carries_its_question():
    rows = [line("R01", problems=["P01"]), line("R02", problems=["P01"])]
    result = grouped(rows, [entry("G01", "R01")], [standing("R02")], serious=["P01"])
    assert len(result.requirements) == 1
    assert [x["id"] for x in result.terms[0]["lines"]] == ["R02"]


@pytest.mark.parametrize(("trails", "expected"), [
    (["kept", "kept"], "kept"),
    (["kept", "new_in_contract"], "kept"),
    (["new_in_contract"], "new_in_contract"),
    (["kept", "changed"], "changed"),
    (["kept", "promised_only"], "partly"),
    (["changed", "asked_only"], "partly"),
    (["promised_only", "asked_only"], "promised_only"),
    (["asked_only"], "asked_only"),
    (["kept", "promised_only", "contradicts"], "contradicts"),
])
def test_the_trail_of_a_requirement_comes_from_its_lines(trails, expected):
    assert grouping.trail_of(trails) == expected


def test_problems_and_dates_come_up_from_the_lines():
    rows = [line("R01", problems=["P01"]), line("R02", problems=["P01", "P02"], due=timing(-10))]
    requirement = grouped(rows, [entry("G01", "R01", "R02", due_row="R02")]).requirements[0]
    assert requirement["problems"] == ["P01", "P02"]
    assert requirement["due"]["days"] == -10


def test_a_date_row_from_another_requirement_is_not_used():
    rows = [line("R01"), line("R02", due=timing(-5))]
    result = grouped(rows, [entry("G01", "R01", due_row="R02"), entry("G02", "R02")])
    assert result.requirements[0]["due"]["kind"] == "none"


def test_the_first_timed_line_is_used_when_the_answer_names_none():
    rows = [line("R01"), line("R02", due=timing(-5)), line("R03", due=timing(-10))]
    assert grouped(rows, [entry("G01", "R01", "R02", "R03")]).requirements[0]["due"]["days"] == -5


def test_a_number_that_is_in_no_line_is_not_kept_in_the_test():
    rows = [line("R01", text="Give 8 users a license"), line("R02", signed=[{**source(761), "quote": "Total $6,798.00"}])]
    good = entry("G01", "R01", "R02", test="Passes when 8 users sign in and the bill is $6,798.00.")
    assert grouped(rows, [good]).requirements[0]["test"] == good["test"]
    result = grouped(rows, [{**good, "test": "Passes when 25 users sign in."}])
    assert result.requirements[0]["test"] == "Passes when each line below passes its own test."
    assert result.notes == [{"id": "G01", "note": "Test rewritten: 25 is in no line"}]


def test_what_has_to_come_first_points_to_requirements_that_exist():
    rows = [line("R01"), line("R02")]
    result = grouped(rows, [entry("G01", "R01"), entry("G02", "R02", depends_on=["G01", "G02", "G09"])])
    assert result.requirements[1]["depends_on"] == ["G01"]


def ordered(stages, **after):
    """What comes first for each requirement, once the answer about the order is checked against the list."""
    rows = [{"id": name, "ready_by": stage, "depends_on": ["G09"]} for name, stage in stages.items()]
    said = [{"id": name, "after": list(firsts)} for name, firsts in after.items()]
    return {row["id"]: row["depends_on"] for row in grouping.in_order(rows, said)}


def test_the_order_names_only_the_closest_work():
    stages = {"G01": "work_start", "G02": "testing", "G03": "go_live"}
    assert ordered(stages, G02=["G01"], G03=["G01", "G02"]) == {"G01": [], "G02": ["G01"], "G03": ["G02"]}


def test_the_order_leaves_out_what_cannot_be():
    stages = {"G01": "testing", "G02": "testing", "G03": "go_live"}
    said = {"G01": ["G01", "G03", "G07"], "G02": ["G01", "G01"], "G08": ["G01"]}  # itself, a later stage, unknown, twice
    assert ordered(stages, **said) == {"G01": [], "G02": ["G01"], "G03": []}


def test_the_order_never_runs_in_a_circle():
    stages = dict.fromkeys(("G01", "G02", "G03"), "testing")
    assert ordered(stages, G01=["G02"], G02=["G03"], G03=["G01"]) == {"G01": ["G02"], "G02": ["G03"], "G03": []}
