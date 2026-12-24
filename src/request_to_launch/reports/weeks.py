"""What the status page shows: every Friday with the numbers, dates and open points of that day."""

from __future__ import annotations

from datetime import date, timedelta

from ..checks import show
from ..dates import parse
from ..days import Launch
from ..history import Job, Need, Week
from . import names

LAST_WEEK, SOON = timedelta(days=7), timedelta(days=14)


def _row(launch: Launch, job: Job) -> dict[str, object]:
    """A requirement with its first plan and its real days. The page draws no more of it than the chosen Friday knew."""
    row = launch.rows[job.id]
    return {"id": job.id, "text": row.text, "stage": row.ready_by, "owner": launch.who(job.owner), "start": job.start,
            "due": job.due, "began": job.began, "passed": launch.passed_on(job.id).isoformat(),
            "failed": [run.on for run in job.runs if run.failed]}


def _need(launch: Launch, need: Need) -> dict[str, str]:
    return {"who": launch.who(need.who), "by": need.by, "text": need.text}


def _next(launch: Launch, on: date) -> list[dict[str, str]]:
    """What has to pass within two weeks, by the plan of that day. Anything that is late comes first."""
    dues = {row: launch.due(row, on) for row in launch.jobs if launch.stand(row, on) != "passed"}
    return [{"id": row, "due": due.isoformat()} for row, due in sorted(dues.items(), key=lambda pair: (pair[1], pair[0]))
            if due <= on + SOON]


def _questions(launch: Launch, on: date) -> list[dict[str, str]]:
    """Open questions, the most urgent first. One that nothing waits for has no date and comes last."""
    dues = {name: launch.answer_due(name) for name in launch.open_points(on)}
    return [{"id": name, "title": launch.problems[name].title, "who": launch.who(launch.replies[name].by),
             "due": due.isoformat() if due else None}
            for name, due in sorted(dues.items(), key=lambda pair: (pair[1] or date.max, pair[0]))]


def _new(launch: Launch, on: date) -> dict[str, list[str]]:
    """What happened in the seven days up to that Friday."""
    def is_new(day: str | date) -> bool:
        return on - LAST_WEEK < (day if isinstance(day, date) else parse(day)) <= on

    return {"passed": [row for row in launch.jobs if is_new(launch.passed_on(row))],
            "fixed": [defect.id for defect in launch.history.defects if is_new(launch.fixed(defect).on)],
            "answered": [reply.id for reply in launch.history.replies if is_new(reply.answered)]}


def _money(launch: Launch, on: date) -> dict[str, str | None]:
    """What had been invoiced by then, of what was agreed. Nothing when nobody kept the invoices."""
    if not launch.history.invoices:
        return {"invoiced": None, "agreed": None}
    return {"invoiced": f"${show(launch.invoiced(on))}", "agreed": f"${show(launch.agreed(on))}"}


def _week(launch: Launch, week: Week) -> dict[str, object]:
    on = parse(week.ends)
    dues = {row: launch.due(row, on).isoformat() for row in launch.jobs}
    return {
        "ends": week.ends, "state": week.state, "headline": week.headline, "detail": week.detail, "calls": week.calls,
        "needs": [_need(launch, need) for need in week.needs],
        "steps": {step: launch.when(step, on).isoformat() for step in launch.steps},
        "stand": {row: launch.stand(row, on) for row in launch.jobs},
        "moved": {row: due for row, due in dues.items() if due != launch.jobs[row].due},
        "passed": len(launch.passed(on)), "planned": len(launch.planned(on)),
        "new": _new(launch, on), "next": _next(launch, on), "questions": _questions(launch, on),
        "defects": [defect.id for defect in launch.open_defects(on)],
        **_money(launch, on),
    }


def build(launch: Launch) -> dict[str, object]:
    history = launch.history
    return {
        "title": launch.deal.title, "customer": launch.deal.customer, "label": history.label, "states": names.STATE_WORDS,
        "stages": [{"id": stage, "name": name} for stage, name in names.STAGES],
        "steps": [{"id": step.id, "name": names.STEP_NAMES[step.id], "planned": step.planned} for step in history.steps],
        "rows": [_row(launch, job) for job in sorted(history.jobs, key=lambda job: (job.due, job.start, job.id))],
        "defects": {one.id: {"seen": one.seen, "found": launch.found(one).on.isoformat()} for one in history.defects},
        "titles": {name: problem.title for name, problem in launch.problems.items()},
        "weeks": [_week(launch, week) for week in history.weeks],
    }
