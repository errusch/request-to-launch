"""The cutover plan: the switch to the new system step by step, the last files, the way back, training and messages."""

from __future__ import annotations

from ..dates import parse, words
from ..days import Launch
from ..groundwork import Cutover, Slot
from . import names
from .markdown import FIRM, day, paper, table


def _source(launch: Launch) -> str:
    return launch.history.data_move.source if launch.history.data_move else "the old system"


def last_files(plan: Cutover) -> tuple[int, int]:
    """How many files were added after the count for the big move, and how many of them arrived."""
    return sum(one.files for one in plan.late), sum(one.arrived for one in plan.late)


def _when(slot: Slot) -> str:
    return f"{parse(slot.on):%a},{FIRM}{day(slot.on)}, {slot.at}"


def _steps(launch: Launch, plan: Cutover) -> str:
    rows = [(_when(slot), launch.who(slot.who), slot.text, slot.result) for slot in plan.slots]
    return "## Step by step\n\n" + table(("When", "Who", "Step", "How it went"), rows)


def _late(launch: Launch, plan: Cutover) -> str:
    if not plan.late:
        return ""
    there, arrived = last_files(plan)
    wrong = f"{plan.wrong or 'none'} {'were' if plan.wrong > 1 else 'was'} wrong"
    lead = (f"The big load took the files that were there on {words(parse(plan.counted))}. People kept filing in "
            f"{_source(launch)} until {words(parse(plan.frozen))}, and these files followed. {plan.sample} of them were "
            f"opened and compared, and {wrong}.")
    rows = [*((one.department, f"{one.files:,}", f"{one.arrived:,}") for one in plan.late),
            ("All", f"{there:,}", f"{arrived:,}")]
    return f"## The last files\n\n{lead}\n\n{table(('Department', 'New files', 'Arrived'), rows, right=(1, 2))}"


def _way_back(launch: Launch, plan: Cutover) -> str:
    rows = [(one.until, one.sign, one.then) for one in plan.way_back]
    lead = f"{names.opening(launch.the(plan.decides))} decides whether to go back."
    return f"## The way back\n\n{lead}\n\n{table(('Until', 'If this happens', 'Then'), rows)}"


def _training(plan: Cutover) -> str:
    rows = [(day(one.on), one.group, f"{one.came}{FIRM}of{FIRM}{one.invited}", one.topic) for one in plan.sessions]
    return "## Training\n\n" + table(("Day", "For", "Came", "Topic"), rows) if rows else ""


def _news(launch: Launch, plan: Cutover) -> str:
    rows = [(day(one.on), one.to, launch.who(one.by), one.text) for one in plan.news]
    return "## Who was told what\n\n" + table(("Day", "To", "From", "Message"), rows) if rows else ""


def _help(launch: Launch, plan: Cutover) -> str:
    """Who answers questions once the system is live, and how many there were in each week."""
    weeks = [week for week in launch.history.weeks if week.calls is not None]
    if not plan.help or not weeks:
        return ""
    asked = table(("Week ending", *(day(week.ends) for week in weeks)), [("Questions", *(week.calls for week in weeks))],
                  right=range(1, len(weeks) + 1))
    return f"## Help after the go-live\n\n{plan.help}\n\n{asked}"


def outcome(launch: Launch) -> str:
    plan = launch.history.cutover
    if plan is None:
        return ""
    late = f", the last {last_files(plan)[0]:,} files" if plan.late else ""
    return f"The switch from {_source(launch)} hour by hour{late}, and until when it was possible to go back."


def write(launch: Launch) -> str:
    plan = launch.history.cutover
    if plan is None:
        return ""
    return paper("Cutover plan", names.header(launch), plan.lead,
                 f"The switch covers these requirements: {names.test_links(launch, plan.rows)}.", _steps(launch, plan),
                 _late(launch, plan), _way_back(launch, plan), _training(plan), _news(launch, plan),
                 _help(launch, plan))
