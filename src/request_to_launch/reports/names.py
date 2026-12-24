"""File names, labels and headings for the documents, and the links between them."""

from __future__ import annotations

from collections.abc import Iterable

from ..days import Launch
from .markdown import anchor

PLAN = "01-project-plan.md"
MATRIX = "02-requirements-traceability-matrix.md"
ISSUES = "03-issue-and-decision-log.md"
PROCESS = "04-process-analysis.md"
DESIGN = "05-system-design.md"
DATA = "06-data-migration.md"
TESTS = "07-test-results.md"
CUTOVER = "08-cutover-plan.md"
STATUS = "09-weekly-status.md"
CLOSEOUT = "10-closeout.md"

STAGES = (("work_start", "Getting ready to start"), ("testing", "Building the system"),
          ("go_live", "Getting ready to go live"))  # what each requirement has to be ready for
STEP_WORDS = {"kickoff": "Kickoff", "work_start": "Work starts", "testing": "Final test starts", "go_live": "Go-live",
              "closed": "Project closed"}
STEP_NAMES = {"kickoff": "Kickoff", "work_start": "Work starts", "testing": "Final test", "go_live": "Go-live",
              "closed": "Closed"}  # the same, short enough for a picture
STATE_WORDS = {"on_plan": "On plan", "at_risk": "At risk", "late": "Late", "live": "Live", "closed": "Closed"}
WEIGHT_WORDS = {"high": "High", "medium": "Medium", "low": "Low"}
CHOICE_WORDS = {"approved": "Approved", "after_launch": "Not for this launch"}
SIDE_WORDS = {"customer": "Customer", "vendor": "Vendor"}


def header(launch: Launch) -> str:
    """The line under every title: which system, for whom, in which months, and what the launch is based on."""
    deal, first, last = launch.deal, launch.when("kickoff"), launch.when("closed")
    return f"{deal.title} for {deal.customer}, {first:%B %Y} to {last:%B %Y}. {launch.history.about}"


def opening(text: str) -> str:
    """The same words at the start of a sentence."""
    return f"{text[:1].upper()}{text[1:]}"


def test_heading(launch: Launch, row: str) -> str:
    return f"{row} {launch.rows[row].text}"


def issue_heading(launch: Launch, problem: str) -> str:
    return f"{problem} {launch.problems[problem].title}"


def test_link(launch: Launch, row: str) -> str:
    return f"[{row}]({TESTS}{anchor(test_heading(launch, row))})"


def test_links(launch: Launch, rows: Iterable[str]) -> str:
    return ", ".join(test_link(launch, row) for row in rows)


def issue_link(launch: Launch, problem: str) -> str:
    """A question has a section of its own. The smaller points share one table."""
    if launch.problems[problem].level == "note":
        return f"[{problem}]({ISSUES}#smaller-points)"
    return f"[{problem}]({ISSUES}{anchor(issue_heading(launch, problem))})"


def defect_link(defect: str) -> str:
    return f"[{defect}]({TESTS}#defects)"
