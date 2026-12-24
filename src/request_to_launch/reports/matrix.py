"""The requirements traceability matrix: every requirement from the page it came from to the day it passed."""

from __future__ import annotations

from ..dates import parse
from ..days import Launch
from ..plan import lines_of
from ..wording import STOPS
from . import names, pages
from .markdown import day, paper, table

HEAD = ("", "Requirement", "Asked", "Promised", "Contract", "Points", "Owner", "Due", "Passed")
HOW_TO_READ = (
    "Every page number opens the PDF at that page. Due is the date in the first plan, and a number like D15 is a defect "
    "that had to be fixed first.")


def _passed(launch: Launch, row: str) -> str:
    """The day it passed, and the defects that had to be fixed before it could."""
    found = [names.defect_link(defect.id) for defect in launch.history.defects if defect.check in launch.checks(row)]
    return ", ".join((day(launch.passed_on(row)), *found))


def _row(launch: Launch, name: str) -> tuple[str, ...]:
    row, job = launch.rows[name], launch.jobs[name]
    records = (row, *lines_of(row))
    return (
        names.test_link(launch, name), row.text,
        *(pages.listed(doc, pages.on(records, side)) for side, doc in STOPS.items()),
        ", ".join(names.issue_link(launch, problem) for problem in row.problems) or "none",
        launch.who(job.owner), day(job.due), _passed(launch, name))


def _stage(launch: Launch, stage: str, title: str) -> str:
    rows = [name for name, row in launch.rows.items() if row.ready_by == stage]
    return f"## {title}\n\n{table(HEAD, (_row(launch, name) for name in rows))}" if rows else ""


def _traced(launch: Launch) -> list[str]:
    """The requirements that can be followed through all three documents of the deal."""
    return [name for name, row in launch.rows.items() if all(pages.on((row, *lines_of(row)), side) for side in STOPS)]


def outcome(launch: Launch) -> str:
    return (f"All {len(launch.rows)} requirements with the pages they come from, an owner and the day they passed. "
            f"{len(_traced(launch))} are in the request, the proposal and the contract.")


def _count(launch: Launch) -> str:
    checks = sum(len(launch.checks(row)) for row in launch.rows)
    late = [row for row, job in launch.jobs.items() if launch.passed_on(row) > parse(job.due)]
    return (f"The {len(launch.rows)} requirements have {checks} checks between them. {len(_traced(launch))} can be followed "
            f"through the request, the proposal and the contract. {len(launch.rows) - len(late)} passed by their first due "
            f"date and {len(late)} later.")


def write(launch: Launch) -> str:
    return paper("Requirements traceability matrix", names.header(launch), _count(launch), HOW_TO_READ,
                 *(_stage(launch, stage, title) for stage, title in names.STAGES))
