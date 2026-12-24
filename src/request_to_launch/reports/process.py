"""The process analysis: one process before and after, what the interviews showed and where people disagreed."""

from __future__ import annotations

from collections.abc import Sequence

from ..days import Launch
from ..groundwork import Act, Process
from . import flow, names
from .markdown import day, folded, paper, table


def _steps(title: str, acts: Sequence[Act]) -> str:
    rows = [(number, act.who, act.text, act.days or "same day") for number, act in enumerate(acts, 1)]
    return f"### {title}\n\n{table(('', 'Who', 'Step', 'Business days'), rows, right=(3,))}"


def _settled(launch: Launch, process: Process) -> str:
    """The points on which people wanted different things, with the decision and who made it."""
    if not process.settled:
        return ""
    rows = [(one.point, one.wanted, f"{one.decided} ({launch.who(one.by)}, {day(one.on)})") for one in process.settled]
    return f"## Where people disagreed\n\n{table(('', 'What they wanted', 'Decision'), rows)}"


def outcome(launch: Launch) -> str:
    process = launch.history.process
    if process is None:
        return ""
    before, after = flow.days(process.before), flow.days(process.after)
    more = "what the interviews showed and where people disagreed" if process.settled else "and what the interviews showed"
    return f"{process.name} before and after, {more}. {after} business days instead of {before}."


def write(launch: Launch) -> str:
    process = launch.history.process
    if process is None:
        return ""
    found = table(("What people said", "Requirement", "How the system answers it"),
                  [(one.heard, names.test_links(launch, one.rows), one.built) for one in process.follows])
    steps = "\n\n".join(_steps(title, acts) for title, acts, _ in flow.sides(process))
    return paper(f"Process analysis: {process.name[0].lower()}{process.name[1:]}", names.header(launch), process.lead,
                 flow.shown(process), folded("Open the steps as tables", steps), f"## What the interviews showed\n\n{found}",
                 _settled(launch, process), f"## After the go-live\n\n{process.result}")
