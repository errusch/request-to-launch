"""The data migration: what moved, how the fields were matched, and what the two checks found."""

from __future__ import annotations

from ..dates import parse, words
from ..days import Launch
from ..history import Change, DataMove, Defect, Load, Stage
from ..plan import lines_of
from ..wording import STOPS, dollars
from . import cutover, names, pages
from .markdown import day, paper, table

GROUP = "Data"  # the requirements a data move comes from
SUMS = ("files", "gigabytes", "older", "first", "second", "sample", "wrong_first", "wrong_second")


def total(move: DataMove, what: str) -> int:
    return sum(getattr(load, what) for load in move.loads)


def moved(launch: Launch) -> tuple[int, int]:
    """All files there were and all that arrived, with those that were added after the count."""
    move, switch = launch.history.data_move, launch.history.cutover
    late = cutover.last_files(switch) if switch else (0, 0)
    return total(move, "files") + late[0], total(move, "second") + late[1]


def _arrived(launch: Launch) -> str:
    there, arrived = moved(launch)
    return f"{arrived:,} of {there:,} files are in the new system."


def _loads(move: DataMove) -> str:
    def numbers(load: Load) -> tuple[str, ...]:
        return (load.department, f"{load.files:,}", f"{load.gigabytes}", f"{load.older:,}", f"{load.files - load.first:,}",
                f"{load.files - load.second:,}", f"{load.sample}", f"{load.wrong_first}", f"{load.wrong_second}")

    every, first, second = Load("All", *(total(move, name) for name in SUMS)), day(move.first_check), day(move.second_check)
    head = ("Department", "Files", "GB", f"From {move.earlier}", f"Missing {first}", f"Missing {second}", "Sampled",
            f"Wrong {first}", f"Wrong {second}")
    return "## Records by department\n\n" + table(head, map(numbers, (*move.loads, every)), right=range(1, len(head)))


def _stages(move: DataMove) -> str:
    def when(stage: Stage) -> str:
        return day(stage.start) if stage.start == stage.end else f"{day(stage.start)} to {day(stage.end)}"

    rows = [(when(stage), stage.what, stage.result) for stage in move.stages]
    return "## Loads and checks\n\n" + table(("When", "What", "Result"), rows) if rows else ""


def _fields(move: DataMove) -> str:
    rows = [(field.name, field.source, field.rule) for field in move.fields]
    return "## Data mapping\n\n" + table(("New field", f"In {move.source}", "Rule"), rows) if rows else ""


def _found(launch: Launch, move: DataMove) -> list[Defect]:
    """What was wrong at the first check."""
    return [defect for defect in launch.history.defects if launch.found(defect).on == parse(move.first_check)]


def _paid(launch: Launch, move: DataMove) -> list[Change]:
    """The change that paid for loading records again."""
    return [change for change in launch.history.changes if change.id == move.paid_by]


def _ways(launch: Launch, move: DataMove) -> str:
    """What could be done after the first check. The way that was taken stands in bold."""
    if not move.ways:
        return ""
    rows = [(f"**{way.what}**" if way.taken else way.what, way.means) for way in move.ways]
    chosen = [f"The one in bold was chosen on {words(parse(change.decided))}." for change in _paid(launch, move)]
    return "\n\n".join(("## The ways to go on after the first check", *chosen, table(("Option", "What it means"), rows)))


def _problem(launch: Launch, move: DataMove) -> str:
    said = [f"{names.defect_link(defect.id)}: {defect.seen}\n\nCause: {defect.cause}\n\nFix: {defect.fix}"
            for defect in _found(launch, move)]
    paid = [f"Cost: {dollars(change.amount)}. {change.text} {change.signed_in} was approved on "
            f"{words(parse(change.decided))}." for change in _paid(launch, move)]
    return "## What went wrong\n\n" + "\n\n".join((*said, *paid)) if said else ""


def _left(move: DataMove) -> str:
    return "## What is still open\n\n" + "\n".join(f"- {one}" for one in move.left) if move.left else ""


def _scope(launch: Launch, move: DataMove) -> str:
    """What had to move, and the requirements it comes from with the pages of each one."""
    rows = [(names.test_link(launch, name), row.text, *(pages.listed(doc, pages.on((row, *lines_of(row)), side))
                                                        for side, doc in STOPS.items()))
            for name, row in launch.rows.items() if row.group == GROUP]
    basis = table(("", "Requirement", "Asked", "Promised", "Contract"), rows) if rows else ""
    said = "\n\n".join(part for part in (move.scope, basis) if part)
    return f"## Scope\n\n{said}" if said else ""


def outcome(launch: Launch) -> str:
    move = launch.history.data_move
    if move is None:
        return ""
    if not _found(launch, move):
        return _arrived(launch)
    return f"{_arrived(launch)} The first load left out {total(move, 'files') - total(move, 'first'):,}."


def write(launch: Launch) -> str:
    move = launch.history.data_move
    if move is None:
        return ""
    wrong = f"{total(move, 'wrong_second')} of {total(move, 'sample')}"
    late = cutover.last_files(launch.history.cutover)[0] if launch.history.cutover else 0
    after = (f"That includes {late:,} files that were added after the count and followed during the "
             f"[switch]({names.CUTOVER}#the-last-files).") if late else ""
    checked = f"In the second check {wrong} sampled records were wrong, and the limit is {move.most_wrong}."
    result = " ".join(part for part in (_arrived(launch), after, checked) if part)
    return paper("Data migration", names.header(launch), result, _scope(launch, move), _loads(move), _stages(move),
                 _problem(launch, move), _ways(launch, move), _fields(move), _left(move))
