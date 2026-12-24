"""The project plan: the first dates and the real ones, who does what, and the risks."""

from __future__ import annotations

from datetime import date

from ..dates import business_days_between, parse
from ..days import Launch
from ..morning import counted
from . import names, timeline
from .markdown import day, folded, paper, table


def later(first: date, last: date) -> str:
    """How far a date moved."""
    moved = business_days_between(first, last)
    return "on time" if not moved else f"{counted(abs(moved), 'business day')} {'later' if moved > 0 else 'earlier'}"


def _start(launch: Launch) -> tuple[str, ...]:
    """Why the project began, what it has to achieve and what belongs to it."""
    start = launch.history.start
    if start is None:
        return ()
    goals = table(("Goal", "How it is measured"), [(goal.text, goal.measure) for goal in start.goals])
    parts = [f"{title}\n\n" + "\n".join(f"- {one}" for one in items)
             for title, items in (("Part of the project:", start.inside), ("Not part of it:", start.outside)) if items]
    return ("## Why the project began", *start.why, f"## Goals\n\n{goals}", "## Scope", *parts)


def _dates(launch: Launch) -> str:
    rows = [(names.STEP_WORDS[step.id], day(step.planned), day(launch.when(step.id)),
             later(parse(step.planned), launch.when(step.id)), " ".join(move.reason for move in step.moves))
            for step in launch.history.steps]
    return "## Dates\n\n" + table(("", "Planned", "Actual", "Difference", "Why it moved"), rows)


def _roles(launch: Launch) -> str:
    jobs = launch.history.jobs
    rows = [(role.name, names.SIDE_WORDS[role.side], role.duty, sum(job.owner == role.id for job in jobs) or "",
             sum(job.accepts == role.id for job in jobs) or "") for role in launch.history.roles]
    lead = "Each requirement has one owner and one person who signs it off."
    people = table(("", "Side", "Part in the project", "Owns", "Signs off"), rows, right=(3, 4))
    return f"## Who does what\n\n{lead}\n\n{people}"


def _routines(launch: Launch) -> str:
    rows = [(one.when, one.to, one.what) for one in (launch.history.start.news if launch.history.start else ())]
    return "## Who hears from the project\n\n" + table(("When", "Who", "What"), rows) if rows else ""


def _risks(launch: Launch) -> str:
    rows = [(risk.text, risk.plan, launch.who(risk.owner), risk.outcome) for risk in launch.history.risks]
    return "## Risks\n\n" + table(("Risk", "Mitigation", "Owner", "What happened"), rows) if rows else ""


def _every_date(launch: Launch) -> str:
    rows = [(names.test_link(launch, job.id), launch.rows[job.id].text, launch.who(job.owner), day(job.start), day(job.due),
             day(job.began), day(launch.passed_on(job.id)))
            for job in sorted(launch.history.jobs, key=lambda job: (job.start, job.due, job.id))]
    head = ("", "Requirement", "Owner", "Planned start", "Due", "Started", "Passed")
    title = f"Open the {len(rows)} requirements in the order they were planned"
    return "## Every date in the chart\n\n" + folded(title, table(head, rows))


def outcome(launch: Launch) -> str:
    live = launch.steps["go_live"]
    parts = "The goals, the scope, the dates" if launch.history.start else "The dates"
    return (f"{parts}, who does what and the risks. The go-live was planned for {day(live.planned)} and took place on "
            f"{day(launch.when('go_live'))}.")


def write(launch: Launch) -> str:
    return paper("Project plan", names.header(launch), *_start(launch), _dates(launch),
                 timeline.shown(launch), _roles(launch), _routines(launch), _risks(launch), _every_date(launch))
