"""The weekly status: a note for each Friday, with the numbers of that day."""

from __future__ import annotations

from ..checks import show
from ..dates import parse, words
from ..days import Launch
from ..history import Week
from ..morning import counted
from . import names
from .markdown import day, paper, table

HEAD = ("Friday", "State", "Passed", "Planned", "Open questions", "Open defects", "Go-live")


def _numbers(launch: Launch, week: Week) -> tuple[object, ...]:
    on = parse(week.ends)
    money = [f"${show(launch.invoiced(on))}"] if launch.history.invoices else []
    return (day(on), names.STATE_WORDS[week.state], len(launch.passed(on)), len(launch.planned(on)),
            len(launch.open_points(on)), len(launch.open_defects(on)), day(launch.when("go_live", on)), *money)


def _note(launch: Launch, week: Week) -> str:
    needs = [f"- {launch.who(need.who)}, by {words(parse(need.by))}: {need.text}" for need in week.needs]
    calls = f"Support got {counted(week.calls, 'question')} this week." if week.calls is not None else ""
    return "\n\n".join(part for part in (
        f"### {words(parse(week.ends))}: {names.STATE_WORDS[week.state].lower()}",
        week.headline, week.detail, calls, "\n".join(("Decisions needed:\n", *needs)) if needs else "") if part)


def outcome(launch: Launch) -> str:
    return f"{len(launch.history.weeks)} weekly notes on how the plan stood, what went wrong and who had to decide."


def write(launch: Launch) -> str:
    weeks = launch.history.weeks
    lead = "Passed counts the requirements signed off by that Friday, and Planned is what the first plan expected."
    head = (*HEAD, "Invoiced") if launch.history.invoices else HEAD
    numbers = table(head, (_numbers(launch, week) for week in weeks), right=(2, 3, 4, 5, 7))
    return paper("Weekly status", names.header(launch), f"## The numbers\n\n{lead}\n\n{numbers}", "## The notes",
                 *(_note(launch, week) for week in weeks))
