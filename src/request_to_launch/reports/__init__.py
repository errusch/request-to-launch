"""The documents of a launch, all written from one history, so a number is the same on every page."""

from __future__ import annotations

from pathlib import Path

from ..contradictions import contradictions
from ..days import Launch
from ..history import FILE as HISTORY
from ..store import DealFolder
from . import (
    closeout,
    cutover,
    data,
    design,
    flow,
    index,
    issues,
    matrix,
    names,
    pages,
    process,
    results,
    schedule,
    status,
    timeline,
)

DOCUMENTS = {names.PLAN: schedule, names.MATRIX: matrix, names.ISSUES: issues, names.PROCESS: process, names.DESIGN: design,
             names.DATA: data, names.TESTS: results, names.CUTOVER: cutover, names.STATUS: status, names.CLOSEOUT: closeout}
FRONT = "README.md"


class ReportError(Exception):
    """The history of the launch is missing or cannot be true, so nothing was written."""


def launch_of(folder: DealFolder) -> Launch:
    """The deal with everything that happened since. Stops when nobody has kept a history."""
    deal, findings, history = folder.deal(), folder.findings(), folder.history()
    if history is None:
        raise ReportError(f"{HISTORY} is missing in {folder.path}. It holds the owners, dates, answers and test results")
    return Launch(deal, findings, history)


def check(launch: Launch) -> None:
    """Stops when the history contradicts itself, and says every place where it does."""
    if wrong := contradictions(launch):
        raise ReportError("The history of the launch cannot be true:\n" + "\n".join(f"  {said}" for said in wrong))


def _title(text: str) -> str:
    return text.partition("\n")[0].removeprefix("# ")


def files(launch: Launch) -> dict[str, str]:
    """Every file of the launch folder and the text in it. A document without anything to say is left out."""
    papers = {name: text for name, document in DOCUMENTS.items() if (text := document.write(launch))}
    said = {name: (_title(text), DOCUMENTS[name].outcome(launch)) for name, text in papers.items()}
    whole = {FRONT: index.write(launch, said), **papers}
    drawn = timeline.files(launch) | flow.files(launch)
    return {name: pages.with_addresses(launch.deal, text) for name, text in whole.items()} | drawn


def write(launch: Launch, out: Path) -> tuple[str, ...]:
    """Write the documents and return their names. Nothing is written while the history contradicts itself."""
    check(launch)
    out.mkdir(parents=True, exist_ok=True)
    texts = files(launch)
    for name, text in texts.items():
        (out / name).write_text(text, encoding="utf-8")
    return tuple(texts)
