"""A copy of the approval page that opens from any web address. A visitor can try every button, and nothing is saved."""

from __future__ import annotations

import shutil
from collections.abc import Iterator, Sequence
from pathlib import Path

from . import pictures, view
from .days import Launch
from .models import Decisions, Document
from .reports import weeks
from .store import DealFolder, write_json

WEB = Path(__file__).parent / "web"
FROM_THE_RECORD = ("due", "starts", "passed", "too_early_for")  # what the page cannot work out without the program


def _pages(documents: Sequence[Document], counts: dict[str, int]) -> Iterator[tuple[str, int]]:
    for doc in documents:
        yield from ((doc.role, doc.first_page + step) for step in range(counts.get(doc.role, 0)))


def _write_data(path: Path, data: object) -> None:
    """Like every file of the page, it has to be readable for the web server, which runs as somebody else."""
    write_json(path, data)
    path.chmod(0o644)


def _made(launch: Launch) -> dict[str, object]:
    """Every decision in the launch record. The page starts from them, and a visitor can go back to the beginning."""
    decisions = launch.decisions()
    shown = view.build(launch.deal, launch.findings, decisions, launch=launch)
    rows = {row["id"]: {name: row[name] for name in FROM_THE_RECORD} for row in shown["rows"]}
    return {"decisions": decisions.to_json()["items"], "events": shown["events"], "rows": rows}


def write(folder: DealFolder, out: Path) -> int:
    """Write the copy and return how many pages of the documents are in it. No decision made on this computer is in it."""
    deal, findings, history = folder.deal(), folder.findings(), folder.history()
    launch = Launch(deal, findings, history) if history else None
    shown = view.build(deal, findings, Decisions(), None, folder.drawn(), folder.scans(), launch=launch)
    made = {"made": _made(launch)} if launch else {}
    shutil.copytree(WEB, out, dirs_exist_ok=True)
    _write_data(out / "api" / "deal", {**shown, **made, "is_copy": True, "saves": 0, "unusable": {}})
    if launch:
        _write_data(out / "api" / "launch", weeks.build(launch))
    (out / "pages").mkdir(exist_ok=True)
    pages = list(_pages(deal.documents, findings.run.get("pages", {})))
    for role, page in pages:
        (out / "pages" / f"{role}-{page}.webp").write_bytes(pictures.sheet(folder, deal, role, page))
        _write_data(out / "words" / f"{role}-{page}", {"text": pictures.words(folder, deal, role, page)})
    return len(pages)
