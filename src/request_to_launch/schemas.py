"""JSON Schemas for the reading jobs.

Plain dicts that keep to type, properties, required, items, enum, additionalProperties and description. Every property
is required. A value that may be absent is typed ``["string", "null"]``, and missing proof is an empty list. The API
refuses an enum on a nullable type, so an absent choice is the word "none" or "unchanged".
``SCHEMAS`` maps each job to its schema.
"""

from typing import Any

from request_to_launch.prompts import CHECK_IDS

Schema = dict[str, Any]

GROUPS = ("Setup", "Data", "Training", "Support", "Price and payment", "Access and security", "Paperwork")
TRAILS = ("kept", "changed", "contradicts", "promised_only", "asked_only", "new_in_contract")
PROBLEM_KINDS = ("conflict", "price", "promised_not_signed", "no_date", "vague", "unanswered", "blank")
LEVELS = ("before_work", "before_launch", "note")
BEFORE_WORK_RULES = ("money_in_dispute", "deliverable_without_price", "pages_contradict", "start_paper_missing")
LEVEL_RULE_IDS = (*BEFORE_WORK_RULES, "blocks_launch_test", "worth_knowing")
EVENTS = ("contract_start", "kickoff", "work_start", "go_live", "final_acceptance", "other")
STAGES = ("work_start", "testing", "go_live")
ASK = ("customer", "vendor", "sales", "finance", "legal")
PAPERS = ("request", "proposal", "contract", "background")
DATE_KINDS = (
    "contract_start",
    "contract_end",
    "kickoff",
    "work_start",
    "go_live",
    "final_acceptance",
    "license_start",
    "support_start",
    "warranty_start",
    "other",
)


def _described(schema: Schema, description: str) -> Schema:
    return {**schema, "description": description} if description else schema


def _text(description: str = "") -> Schema:
    return _described({"type": "string"}, description)


def _maybe_text(description: str = "") -> Schema:
    return _described({"type": ["string", "null"]}, description)


def _whole(description: str = "") -> Schema:
    return _described({"type": "integer"}, description)


def _maybe_whole(description: str = "") -> Schema:
    return _described({"type": ["integer", "null"]}, description)


def _flag(description: str = "") -> Schema:
    return _described({"type": "boolean"}, description)


def _one_of(values: tuple[str, ...], description: str = "") -> Schema:
    return _described({"type": "string", "enum": list(values)}, description)


def _list(items: Schema, description: str = "") -> Schema:
    return _described({"type": "array", "items": items}, description)


def _object(properties: dict[str, Schema]) -> Schema:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def _page_quotes(description: str = "Page and exact words. Empty if no page says it.") -> Schema:
    return _list(
        _object(
            {
                "page": _whole("Number from the '--- page N' line"),
                "quote": _text("Exact words from that page, 8 to 40 words"),
            }
        ),
        description,
    )


def _any_quotes(description: str) -> Schema:
    """Quotes that may come from any of the documents."""
    return _list(
        _object(
            {
                "doc": _one_of(PAPERS),
                "page": _whole("Number from the '--- page N' line"),
                "quote": _text("Exact words from that page, 8 to 40 words"),
            }
        ),
        description,
    )


GROUND_RULES: Schema = _object(
    {
        "documents": _list(
            _object(
                {
                    "name": _text("Name the contract uses"),
                    "role": _one_of(("contract", "request", "proposal", "other")),
                    "part_of_contract": _one_of(("yes", "no", "unclear")),
                    "rank": _maybe_whole("1 wins over 2. Null if no rank is given"),
                    "in_this_copy": _one_of(("yes", "partly", "no")),
                    "sources": _page_quotes(),
                }
            )
        ),
        "carried_in": _list(
            _object(
                {
                    "what": _text("Such as: the customer's question list with the vendor's answers"),
                    "written_by": _one_of(("customer", "vendor", "both")),
                    "first_page": _whole("Number from the '--- page N' line"),
                    "last_page": _whole("Number from the '--- page N' line"),
                }
            ),
            "Older papers that sit inside the contract's own pages. Empty if there are none",
        ),
        "ranking": _object({"stated": _flag(), "text": _text(), "sources": _page_quotes()}),
        "proposal_standing": _object(
            {
                "counts": _one_of(("yes", "no", "unclear"), "Do promises found only in the proposal count?"),
                "text": _text("How it ranks and why"),
                "sources": _page_quotes(),
            }
        ),
        "copy_status": _object(
            {
                "status": _one_of(("signed", "unsigned", "unclear")),
                "text": _text("Why, and what is blank"),
                "sources": _page_quotes(),
            }
        ),
        "dates": _list(
            _object(
                {
                    "what": _one_of(DATE_KINDS),
                    "status": _one_of(("stated", "from_event", "blank", "missing")),
                    "date": _maybe_text("YYYY-MM-DD, only if a full date is written"),
                    "text": _text("The rule in plain words, or Not stated"),
                    "sources": _page_quotes(),
                }
            )
        ),
        "signatures": _list(
            _object(
                {
                    "party": _one_of(("customer", "vendor", "other")),
                    "status": _one_of(("signed", "blank", "unclear")),
                    "text": _text("No person's name"),
                    "sources": _page_quotes(),
                }
            )
        ),
        "price_lines": _list(
            _object(
                {
                    "section": _text("Heading of the price table"),
                    "item": _text(),
                    "status": _one_of(("priced", "included", "zero", "optional", "blank")),
                    "unit": _maybe_text("Null if the page gives no unit"),
                    "quantity": _maybe_text(),
                    "unit_price": _maybe_text("Such as 1234.56"),
                    "line_total": _maybe_text("Such as 1234.56"),
                    "period": _maybe_text("Such as Year 2, yearly or one-time, if stated"),
                    "sources": _page_quotes(),
                }
            )
        ),
        "totals": _list(
            _object(
                {
                    "label": _text(),
                    "stated": _maybe_text("Such as 1234.56. Null if blank"),
                    "parts": _list(_text(), "Numbers that should add up to it, such as 1234.56"),
                    "adds_up": _one_of(("yes", "no", "cannot_check")),
                    "covers": _text("What it includes and which listed amounts it leaves out"),
                    "sources": _page_quotes(),
                }
            )
        ),
        "payment": _list(
            _object(
                {
                    "topic": _one_of(("invoice", "payment_time", "condition", "cap", "price_change", "other")),
                    "text": _text(),
                    "sources": _page_quotes(),
                }
            )
        ),
        "acceptance": _object(
            {
                "status": _one_of(("stated", "partly", "missing")),
                "who": _text("Role, or Not stated"),
                "pass_rule": _text("Or Not stated"),
                "review_time": _text("Or Not stated"),
                "sources": _page_quotes(),
            }
        ),
        "change_rule": _object(
            {
                "status": _one_of(("stated", "partly", "missing")),
                "text": _text(),
                "unapproved_work_is_paid": _one_of(("yes", "no", "not_stated")),
                "sources": _page_quotes(),
            }
        ),
        "defined_terms": _list(_object({"term": _text(), "meaning": _text(), "sources": _page_quotes()})),
        "reference_faults": _list(_object({"text": _text(), "sources": _page_quotes()})),
    }
)

READ_DOCUMENT: Schema = _object(
    {
        "items": _list(
            _object(
                {
                    "id": _text("Letter and three digits, such as Q001, S001 or C001"),
                    "page": _whole("Number from the '--- page N' line"),
                    "quote": _text("Exact words from that page, 8 to 40 words"),
                    "text": _text("One or two short sentences"),
                    "who_acts": _one_of(("vendor", "customer", "both", "not_stated")),
                    "role": _maybe_text("Job title or team, never a person's name"),
                    "date_rule": _maybe_text("Timing, with event and number of days if given"),
                    "quantity": _maybe_text("Number and unit"),
                    "price": _maybe_text("Amount and what it is for, or included, optional or blank"),
                    "group": _one_of(GROUPS),
                }
            )
        ),
    }
)

DUE: Schema = _object(
    {
        "kind": _one_of(("stated", "from_event", "none")),
        "date": _maybe_text("YYYY-MM-DD, only for kind stated"),
        "event": _one_of((*EVENTS, "none"), "None unless kind is from_event"),
        "days": _maybe_whole("Negative is before the event, positive is after"),
        "business_days": _flag(),
        "text": _text("The timing in words, or No date given"),
        "source_item": _maybe_text("Id of the item that holds the timing"),
    }
)

COMPARE: Schema = _object(
    {
        "rows": _list(
            _object(
                {
                    "id": _text("R01, R02 and so on"),
                    "text": _text("One short sentence that starts with a verb"),
                    "group": _one_of(GROUPS),
                    "request_ids": _list(_text(), "Q ids"),
                    "proposal_ids": _list(_text(), "S ids"),
                    "contract_ids": _list(_text(), "C ids"),
                    "trail": _one_of(TRAILS),
                    "change": _maybe_text("What differs, or null for kept"),
                    "test": _text("Starts with Passes when"),
                    "accepted_by": _maybe_text("Role the papers name to sign it off, or null"),
                    "evidence": _text("What to keep as proof"),
                    "owner": _one_of(("vendor", "customer", "both")),
                    "owner_role": _maybe_text("Job title or team named in an item"),
                    "needs": _maybe_text("What the customer has to supply first"),
                    "depends_on": _list(_text(), "R ids that must be finished first"),
                    "due": DUE,
                }
            )
        ),
        "not_used": _list(_object({"item_id": _text(), "reason": _text()}), "Every id that is in no row"),
    }
)

NEW_DUE: Schema = _object(
    {
        **{name: kind for name, kind in DUE["properties"].items() if name != "source_item"},
        "proof": _any_quotes("The one quote that holds the timing. Empty for kind none"),
    }
)

CHECK_LINES: Schema = _object(
    {
        "right": _list(_text(), "R ids of the rows that hold up as they are"),
        "fixes": _list(
            _object(
                {
                    "id": _text("R id of the row"),
                    "reason": _text("What was wrong and the page that shows it, in one sentence"),
                    "text": _text("The whole sentence, corrected or as it was"),
                    "trail": _one_of(TRAILS),
                    "change": _maybe_text("What differs, with both sides, or null"),
                    "test": _text("Starts with Passes when, corrected or as it was"),
                    "add": _any_quotes("Quotes the row still needs. Empty if none"),
                    "remove": _list(_text(), "Ids of items that are not about this row"),
                    "due": _list(NEW_DUE, "The corrected timing. Empty if the timing was right"),
                }
            ),
            "Only the rows that change",
        ),
    }
)

GROUP_ROWS: Schema = _object(
    {
        "requirements": _list(
            _object(
                {
                    "id": _text("G01, G02 and so on"),
                    "text": _text("One sentence under 14 words that starts with a verb"),
                    "group": _one_of(GROUPS),
                    "row_ids": _list(_text(), "R ids, the most important first"),
                    "test": _text("Starts with Passes when"),
                    "evidence": _text("The record to keep as proof"),
                    "owner": _one_of(("vendor", "customer", "both")),
                    "owner_role": _maybe_text("Job title or team named in a row"),
                    "accepted_by": _maybe_text("Role a row names to sign it off, or null"),
                    "needs": _maybe_text("What the customer has to supply first"),
                    "due_row": _maybe_text("R id whose timing the whole requirement must meet, or null"),
                    "depends_on": _list(_text(), "G ids that must be finished first"),
                    "ready_by": _one_of(STAGES),
                }
            )
        ),
        "standing": _list(
            _object(
                {
                    "text": _text("The topic in a few words"),
                    "row_ids": _list(_text(), "R ids"),
                    "reason": _text("Why nobody has to do anything before launch"),
                }
            )
        ),
    }
)

ORDER_WORK: Schema = _object(
    {
        "order": _list(
            _object({"id": _text("The requirement"), "after": _list(_text(), "Ids that must be finished first")}),
            "Every requirement exactly once",
        ),
    }
)

FIND_PROBLEMS: Schema = _object(
    {
        "checks": _list(
            _object(
                {
                    "check": _one_of(CHECK_IDS),
                    "result": _one_of(("found", "nothing_found", "cannot_tell")),
                    "note": _text("What was compared, in one sentence"),
                    "pages": _list(_whole(), "Pages relied on"),
                    "problem_ids": _list(_text()),
                }
            ),
            "Every check exactly once",
        ),
        "problems": _list(
            _object(
                {
                    "id": _text("P01, P02 and so on"),
                    "title": _text("Under 12 words"),
                    "detail": _text("Two to four short sentences"),
                    "kind": _one_of(PROBLEM_KINDS),
                    "level": _one_of(LEVELS),
                    "level_rule": _one_of(LEVEL_RULE_IDS, "The rule that puts it at this level"),
                    "quotes": _any_quotes("The proof, the strongest first. Every fact in detail has its page here"),
                    "requirement_ids": _list(_text(), "R ids that wait for the answer"),
                    "amount": _maybe_text("Money at stake, such as 1234.56"),
                    "amount_parts": _list(_text(), "Numbers that add up to amount"),
                    "ask": _one_of(ASK),
                    "question": _text("Can be sent as written"),
                }
            )
        ),
    }
)

ASK_FACTS: Schema = _object(
    {
        "facts": _list(
            _object(
                {
                    "id": _text("F01, F02 and so on"),
                    "title": _text("Under 12 words"),
                    "detail": _text("Two or three short sentences"),
                    "quotes": _any_quotes("The place that makes the fact necessary, and any page that gives a part of it"),
                    "requirement_ids": _list(_text(), "R ids that need the fact"),
                    "ask": _one_of(ASK),
                    "question": _text("Up to six short questions about one subject"),
                }
            )
        )
    }
)

SKEPTIC: Schema = _object(
    {
        "verdicts": _list(
            _object(
                {
                    "problem_id": _text(),
                    "verdict": _one_of(("keep", "soften", "drop")),
                    "reason": _text("What was found and where"),
                    "answered_by": _any_quotes("The pages relied on. Empty only for keep or a repeat"),
                    "duplicate_of": _maybe_text("Id of the problem it repeats"),
                    "new_title": _maybe_text(),
                    "new_detail": _maybe_text(),
                    "new_question": _maybe_text(),
                    "new_level": _one_of((*LEVELS, "unchanged")),
                    "new_level_rule": _one_of((*LEVEL_RULE_IDS, "unchanged")),
                }
            ),
            "One verdict for every problem",
        ),
    }
)

_CELL = _object({"text": _text("The words as printed"), "left": _whole(), "right": _whole()})
_COPIED_LINE = _object({"top": _whole(), "bottom": _whole(), "cells": _list(_CELL)})
READ_PICTURES: Schema = _object(
    {"pictures": _list(_object({"picture": _whole("The number of the picture"), "lines": _list(_COPIED_LINE)}))}
)

SCHEMAS: dict[str, Schema] = {
    "read_pictures": READ_PICTURES,
    "ground_rules": GROUND_RULES,
    "read_request": READ_DOCUMENT,
    "read_proposal": READ_DOCUMENT,
    "read_contract": READ_DOCUMENT,
    "compare": COMPARE,
    "check_lines": CHECK_LINES,
    "group_rows": GROUP_ROWS,
    "order_work": ORDER_WORK,
    "find_problems": FIND_PROBLEMS,
    "ask_clashes": _object({"problems": FIND_PROBLEMS["properties"]["problems"]}),
    "ask_facts": ASK_FACTS,
    "skeptic": SKEPTIC,
}
