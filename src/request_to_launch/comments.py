"""The comments this tool leaves on a task when a decision changes what the task is for."""

from __future__ import annotations

from .jira import bold, document, paragraph
from .models import Decision
from .plan import LEFT, PlanItem

BACK = "Back in the approved plan."
GONE = "No longer in the approved plan."
ANSWERED = "Answered on the approval page."
REOPENED = "Open again on the approval page. It still needs an answer."
HAPPENED = {
    "settled": "It was settled on the approval page.",
    "not_a_problem": "It was marked as not a problem on the approval page.",
    "leave_out": "It was left out on the approval page.",
}
WAITS = "There is no decision on it on the approval page."
NOT_LISTED = "It is no longer in the list that was read from the documents."
AMENDMENT = "The answer changes the contract, so the work that depends on it waits for a signed amendment."
NEW_TEST = ("The requirement or its launch test changed after this task was closed. "
            "Open it again and close it when the new test passes.")
OPEN_IT = {
    "question": "This task is closed. Open it again.",
    "requirement": "This task is closed. Open it again if the work is still to be done.",
}


def _free(closed: bool) -> str:
    """Only people close a task, so this says when they can."""
    return "It no longer blocks anything." + ("" if closed else " You can close it.")


def _answered(item: PlanItem, closed: bool) -> str:
    if item.stand() == "answered":
        return f"{ANSWERED} {_free(closed)}"
    return f"{ANSWERED} {AMENDMENT}" + ("" if closed else " You can close this question.")


def in_plan(item: PlanItem, *, stood: str, closed: bool, is_new_test: bool = False) -> dict:
    """News about an item in the plan. ``stood`` is where it stood when it was last sent. Empty when there is none."""
    said = [BACK] if stood == LEFT else []
    if item.state == "answered" and item.stand() != stood:
        return document(map(paragraph, [*said, _answered(item, closed)]))
    if item.state == "open" and stood in ("answered", "unsigned"):
        said = [REOPENED]
    if closed and is_new_test:
        said = [*said, NEW_TEST]
    elif said and closed:
        said = [*said, OPEN_IT[item.kind]]
    return document(map(paragraph, said)) if said else {}


def left_plan(choice: Decision | None, *, closed: bool) -> dict:
    """What happened to an item that left the plan, and why. One without a decision is not finished."""
    if choice is None:
        return document([paragraph(f"{GONE} {WAITS}")])
    happened = HAPPENED.get(choice.action, NOT_LISTED)
    reason = choice.note if choice.action in HAPPENED else ""
    return document([
        paragraph(f"{GONE} {happened}"), paragraph(bold("Reason: "), reason) if reason else {},
        paragraph(_free(closed))])
