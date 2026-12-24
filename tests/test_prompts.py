"""The words sent to Claude. They have to fit every deal, and the documents always come first."""

import json
import re

import pytest

from request_to_launch import prompts
from request_to_launch.schemas import SCHEMAS

TEXTS = {"request": "--- page 1\nWe need support.", "proposal": "--- page 5\nSupport is included.",
         "contract": "--- page 9\nSupport costs money.", "background": "--- page 20\nStaff expect to pay for it."}
ITEMS = {"C001": {"id": "C001", "doc": "contract", "page": 9, "quote": "Support costs money.", "text": "Support costs."}}
ROW = {"id": "R01", "text": "Give support", "group": "Support", "request_ids": [], "proposal_ids": [],
       "contract_ids": ["C001"], "trail": "new_in_contract", "change": None, "test": "Passes when it works",
       "evidence": "Log", "owner": "vendor", "owner_role": None, "accepted_by": None, "needs": None, "depends_on": [],
       "due": {"kind": "none", "date": None, "event": "none", "days": None, "business_days": False, "text": "No date given",
               "source_item": None}}
GROUP = {"id": "G01", "text": "Give support", "group": "Support", "owner": "vendor", "test": "Passes when it works",
         "ready_by": "go_live", "depends_on": []}


def every_prompt():
    read = [prompts.read_document(role, TEXTS[role]) for role in prompts.DOCUMENT_JOBS]
    return [
        prompts.SYSTEM, prompts.ground_rules(TEXTS["contract"]), *read, prompts.compare([], [], [], {}),
        prompts.check_lines(TEXTS, {}, [ROW], ITEMS), prompts.group_rows([ROW]), prompts.find_problems(TEXTS, {}, [ROW]),
        prompts.skeptic([{"id": "P01"}], TEXTS), prompts.ask_clashes([ROW]), prompts.order_work([GROUP]),
        prompts.read_pictures([(10, 20)]), prompts.ask_facts(TEXTS, [ROW], [{"id": "P01"}]),
    ]


def test_no_prompt_names_a_deal():
    names = re.compile(r"cooper|laserfiche|global solutions|marion|lottery|provance|thoughtspan|paradigm", re.I)
    assert [names.findall(text) for text in every_prompt() if names.search(text)] == []


def test_every_word_of_the_rules_is_plain():
    assert not [text for text in every_prompt() if "ranking clause" in text]


@pytest.mark.parametrize("text", [
    prompts.check_lines(TEXTS, {}, [ROW], ITEMS), prompts.find_problems(TEXTS, {}, [ROW]), prompts.skeptic([], TEXTS),
    prompts.ask_facts(TEXTS, [ROW], [])])
def test_the_papers_come_first_and_the_contract_leads(text):
    found = [text.index(f"<{role}>") for role in prompts.PAPER_ORDER]
    assert found == sorted(found)
    assert found[0] == 0
    assert text.index("bind nobody") > found[-1]


def test_a_deal_without_background_papers_never_hears_of_them():
    short = {role: text for role, text in TEXTS.items() if role != "background"}
    assert "background tag" not in prompts.skeptic([], short)


def test_the_second_reader_sees_each_line_with_its_proof():
    text = prompts.check_lines(TEXTS, {}, [ROW], ITEMS)
    shown = json.loads(text.split("<rows>\n")[1].split("\n</rows>")[0])
    assert shown["proof"] == [{"item": "C001", "doc": "contract", "page": 9, "quote": "Support costs money."}]
    assert "source_item" not in shown["due"]


def test_every_check_is_asked_once():
    assert len(set(prompts.CHECK_IDS)) == len(prompts.CHECKS)
    assert all(f"- {check}: " in prompts.find_problems(TEXTS, {}, []) for check in prompts.CHECK_IDS)


def test_an_unknown_paper_is_refused():
    with pytest.raises(ValueError, match="Unknown document role"):
        prompts.read_document("letter", "text")


def walk(schema, path):
    if schema.get("type") == "object":
        assert set(schema["required"]) == set(schema["properties"]), path
        assert schema["additionalProperties"] is False, path
        for name, inner in schema["properties"].items():
            walk(inner, f"{path}.{name}")
    if schema.get("type") == "array":
        walk(schema["items"], f"{path}[]")
    assert not ("enum" in schema and isinstance(schema["type"], list)), f"{path}: a choice may not be empty"


@pytest.mark.parametrize("job", SCHEMAS)
def test_every_answer_shape_is_one_the_api_accepts(job):
    walk(SCHEMAS[job], job)
