"""The closeout: the go-live decision, the final dates and costs, the open items and what to do differently."""

from __future__ import annotations

from datetime import date

from ..checks import show
from ..dates import parse, words
from ..days import Launch
from ..history import Charge
from ..wording import dollars
from . import names
from .markdown import full_day, paper, table
from .schedule import later


def _go(launch: Launch) -> str:
    go = launch.history.go
    lead = (f"{names.opening(launch.the(go.by))} decided on {words(parse(go.on))} to go live. These conditions were met "
            "that day.")
    conditions = table(("Condition", "Proof"), [(one.text, one.proof) for one in go.conditions])
    return f"## Go-live decision\n\n{lead}\n\n{conditions}"


def _goals(launch: Launch) -> str:
    start = launch.history.start
    if start is None:
        return ""
    return "## Goals and results\n\n" + table(("Goal", "Result"), [(goal.text, goal.result) for goal in start.goals])


def _dates(launch: Launch) -> str:
    rows = [(names.STEP_WORDS[step.id], full_day(step.planned), full_day(step.done),
             later(parse(step.planned), parse(step.done))) for step in launch.history.steps if step.done]
    return "## Final dates\n\n" + table(("", "Planned", "Actual", "Difference"), rows)


def _cost(launch: Launch) -> str:
    """What the first year was expected to cost, what was agreed and what was paid."""
    history = launch.history
    if history.price is None:
        return ""
    planned = [(f"Planned in {history.budget_from}", dollars(history.budget))] if history.budget else []
    extra = [(f"{change.signed_in}: {change.text}", dollars(change.amount)) for change in history.changes if change.amount]
    paid = [("Invoiced and paid", f"${show(launch.invoiced(date.max))}")] if history.invoices else []
    rows = [*planned, ("Agreed in the contract, with the options that were bought", dollars(history.price)), *extra,
            ("Agreed in the end", f"${show(launch.agreed(date.max))}"), *paid]
    return "## First-year cost\n\n" + table(("", "Amount"), rows, right=(1,))


def _charge(charge: Charge) -> str:
    """Like "Setup, 26 hours at $165.00". Something with one price goes without."""
    return f"{charge.what}, {charge.count} {charge.unit} at {dollars(charge.price)}" if charge.unit else charge.what


def _invoices(launch: Launch) -> str:
    rows = [(full_day(bill.on), "<br>".join(map(_charge, bill.charges)), f"${show(bill.total)}", full_day(bill.paid))
            for bill in launch.history.invoices]
    return "## Invoices\n\n" + table(("Sent", "For", "Total", "Paid"), rows, right=(2,)) if rows else ""


def _carry_on(launch: Launch) -> str:
    rows = [(item.text, launch.who(item.owner), full_day(item.due))
            for item in sorted(launch.history.carry_on, key=lambda item: item.due)]
    return "## Open items after closeout\n\n" + table(("", "Owner", "Due"), rows) if rows else ""


def _lessons(launch: Launch) -> str:
    rows = [(lesson.happened, lesson.next_time) for lesson in launch.history.lessons]
    return "## Lessons learned\n\n" + table(("What happened", "Next time"), rows) if rows else ""


def outcome(launch: Launch) -> str:
    paid = f" The first year cost ${show(launch.invoiced(date.max))}." if launch.history.invoices else ""
    return f"The go-live decision, the final dates and cost, the open items and the lessons.{paid}"


def write(launch: Launch) -> str:
    last = max(launch.jobs, key=launch.passed_on)
    signer = names.opening(launch.the(launch.jobs[last].accepts))
    passed = (f"All {len(launch.passed(date.max))} requirements passed. {signer} signed off the last one, "
              f"{names.test_link(launch, last)}, on {words(launch.passed_on(last))}.")
    closed = f"The project was closed on {words(launch.when('closed'))}. {passed}"
    return paper("Closeout", names.header(launch), closed, _goals(launch), _go(launch), _dates(launch), _cost(launch),
                 _invoices(launch), _carry_on(launch), _lessons(launch))
