import json

import pytest

from request_to_launch import models as m
from request_to_launch import store

SUPPORT = m.Source("contract", 761, "Support and Maintenance $6,798.00", ((0.1, 0.2, 0.4, 0.3),))


def requirement(**changes):
    base = m.Requirement(
        id="R01", text="Support for three years", group="Support", asked=(), promised=(), signed=(SUPPORT,),
        trail="changed", change="Charged on one page, included on another", test="Passes when the invoice matches",
        accepted_by="Customer finance", evidence="First invoice", owner="vendor", owner_role=None,
        due=m.Due(kind="none"), problems=("P01",),
    )
    return m.replace(base, **changes)


def test_a_requirement_survives_a_round_trip():
    row = requirement()
    assert m.Requirement.from_json(json.loads(json.dumps(row.to_json()))) == row


def test_objects_cannot_be_changed_in_place():
    with pytest.raises(AttributeError):
        requirement().text = "something else"


@pytest.mark.parametrize(
    ("field", "value"), [("trail", "lost"), ("owner", "nobody"), ("group", "Misc")]
)
def test_unknown_values_are_refused(field, value):
    with pytest.raises(m.ShapeError, match=value):
        requirement(**{field: value})


def test_unknown_fields_are_refused():
    with pytest.raises(m.ShapeError, match="color"):
        m.Source.from_json({"doc": "contract", "page": 1, "quote": "x", "color": "red"})


def test_missing_fields_are_named():
    with pytest.raises(m.ShapeError, match="quote"):
        m.Source.from_json({"doc": "contract", "page": 1})


def deal(tmp_path, value="87955.25"):
    (tmp_path / "deal.json").write_text(json.dumps({
        "id": "cooper-city", "title": "Document system", "customer": "City", "vendor": "Vendor", "value": value,
        "source_url": "https://example.gov/packet.pdf",
        "documents": [{"role": "contract", "label": "Contract", "pdf": "pdf/contract.pdf", "first_page": 712}],
    }))
    return store.DealFolder(tmp_path)


def test_a_deal_loads_with_empty_decisions(tmp_path):
    folder = deal(tmp_path)
    assert folder.deal().document("contract").first_page == 712
    assert folder.decisions() == m.Decisions()


def test_a_contract_that_prints_no_total_loads_too(tmp_path):
    assert deal(tmp_path, value=None).deal().value is None


def test_a_decision_is_saved_and_read_back(tmp_path):
    folder = deal(tmp_path)
    choice = m.Decision(action="approve", by="Eric", at="2026-12-22T20:00:00-06:00")
    folder.save_decisions(folder.decisions().with_item("R01", choice))
    assert folder.decisions().items["R01"] == choice
    assert not list(tmp_path.glob("*.tmp"))


def test_what_went_to_jira_is_kept_apart_from_the_decisions(tmp_path):
    folder = deal(tmp_path)
    choice = m.Decision(action="approve", by="Eric", at="t")
    before = folder.decisions()
    folder.save_decisions(before.with_item("R01", choice))
    folder.save_sent(before.with_sent("R01", m.Sent("LAUNCH-2", "t")))  # started from an older copy
    assert folder.decisions().items == {"R01": choice}
    assert folder.decisions().sent == {"R01": m.Sent("LAUNCH-2", "t")}


def test_the_salesforce_id_stays_out_of_the_deal_that_others_read(tmp_path):
    folder = deal(tmp_path)
    before = (tmp_path / "deal.json").read_text()
    folder.save_salesforce_id("006A")
    assert folder.deal().salesforce_id == "006A"
    assert (tmp_path / "deal.json").read_text() == before


def test_a_salesforce_id_written_by_hand_counts_first(tmp_path):
    folder = deal(tmp_path)
    folder.save_salesforce_id("006A")
    by_hand = {**json.loads((tmp_path / "deal.json").read_text()), "salesforce_id": "006B"}
    (tmp_path / "deal.json").write_text(json.dumps(by_hand))
    assert folder.deal().salesforce_id == "006B"


def test_progress_is_saved_and_read_back(tmp_path):
    folder = deal(tmp_path)
    assert folder.board() == m.Board()
    board = m.Board("2027-01-05T08:00:00", "example.atlassian.net", {"R01": m.Progress(True, True, "Eric", "2027-01-04")})
    folder.save_board(board)
    assert folder.board() == board


def test_an_unknown_action_is_refused():
    with pytest.raises(m.ShapeError, match="maybe"):
        m.Decision(action="maybe", by="Eric", at="now")


def test_a_broken_file_is_a_clear_error(tmp_path):
    folder = deal(tmp_path)
    (tmp_path / "decisions.json").write_text("{oops")
    with pytest.raises(store.StoreError, match="decisions.json"):
        folder.decisions()


def test_a_missing_deal_is_a_clear_error(tmp_path):
    with pytest.raises(store.StoreError, match="deal.json"):
        store.DealFolder(tmp_path).deal()


def test_every_decision_and_undo_stays_in_the_record():
    choice = m.Decision(action="leave_out", by="Eric", at="2026-12-22T20:00:00-06:00", note="Not part of launch")
    state = m.Decisions().with_item("R01", choice).without_item("R01", by="Eric", at="2026-12-22T20:01:00-06:00")
    assert state.items == {}
    assert [(line.item, line.action) for line in state.log] == [("R01", "leave_out"), ("R01", "undo")]


def test_an_answer_is_kept_with_the_problem():
    answer = m.Answer("Support is included.", "City finance", "2027-01-05", "email", changes_contract=True)
    choice = m.Decision(action="answered", by="Eric", at="2027-01-05T09:00:00-06:00", answer=answer)
    assert m.Decision.from_json(json.loads(json.dumps(choice.to_json()))) == choice
