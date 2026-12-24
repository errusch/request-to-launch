import json

import pytest

from request_to_launch import models as m
from request_to_launch.store import DealFolder, StoreError
from tests.small_launch import LAUNCH

CHOICE = m.Decision(action="approve", by="Eric", at="2026-12-23T09:00:00-06:00")


def test_a_number_goes_up_with_every_save(tmp_path):
    folder = DealFolder(tmp_path)
    assert folder.saves() == 0
    assert folder.save_decisions(m.Decisions().with_item("R01", CHOICE)) == 1
    assert folder.save_decisions(folder.decisions().with_event("kickoff", "2027-02-01")) == 2
    assert folder.saves() == 2
    assert folder.decisions().items == {"R01": CHOICE}


def paper(role):
    return {"role": role, "label": role.capitalize(), "pdf": f"pdf/{role}.pdf"}


DEAL = {"id": "city", "title": "Records", "customer": "City", "vendor": "Vendor", "source_url": "https://example.gov"}


@pytest.mark.parametrize(("roles", "said"), [
    (["request", "proposal"], "deal.json: It lists no contract. The contract is the one document the tool needs"),
    (["contract", "request", "contract"], "deal.json: It lists two documents as contract. Join them into one PDF"),
])
def test_the_papers_of_a_deal_are_checked_before_anything_is_read(tmp_path, roles, said):
    (tmp_path / "deal.json").write_text(json.dumps({**DEAL, "documents": [paper(role) for role in roles]}))
    with pytest.raises(StoreError) as stopped:
        DealFolder(tmp_path).deal()
    assert str(stopped.value) == said


def test_a_contract_without_a_total_can_leave_the_value_out(tmp_path):
    (tmp_path / "deal.json").write_text(json.dumps({**DEAL, "documents": [paper("contract")]}))
    assert DealFolder(tmp_path).deal().value is None


def test_decisions_saved_before_there_was_a_number_can_still_be_read(tmp_path):
    older = {k: v for k, v in m.Decisions().with_item("R01", CHOICE).to_json().items() if k != "sent"}
    (tmp_path / "decisions.json").write_text(json.dumps(older))
    folder = DealFolder(tmp_path)
    assert (folder.saves(), folder.decisions().items) == (0, {"R01": CHOICE})
    assert folder.save_decisions(folder.decisions()) == 1


@pytest.fixture
def launched(tmp_path):
    """A deal with a launch record, and nothing decided in this folder."""
    for name, record in (("deal", LAUNCH.deal), ("findings", LAUNCH.findings), ("history", LAUNCH.history)):
        (tmp_path / f"{name}.json").write_text(json.dumps(record.to_json()))
    return DealFolder(tmp_path)


def test_until_somebody_decides_something_the_launch_record_counts(launched):
    assert (launched.saves(), launched.decisions()) == (0, LAUNCH.decisions())
    launched.save_decisions(launched.decisions().without_item("R01", by="Eric", at="2026-12-23T09:00:00-06:00"))
    assert (launched.saves(), sorted(launched.decisions().items)) == (1, ["P01", "P02", "R02", "R03"])


def test_what_went_to_jira_is_kept_beside_the_launch_record(launched):
    sent = {"R01": m.Sent("LAUNCH-2", "2025-09-02T09:00:00-05:00")}
    launched.save_sent(m.replace(LAUNCH.decisions(), sent=sent))
    assert launched.decisions() == m.replace(LAUNCH.decisions(), sent=sent)
