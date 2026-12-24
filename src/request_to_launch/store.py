"""Reads and writes the files of one deal folder."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .days import Launch
from .history import FILE as HISTORY
from .history import History
from .models import Board, Deal, Decisions, Document, Findings, ShapeError, replace
from .scans import Scans
from .seams import Drawn

DECISIONS = "decisions.json"
SALESFORCE = "salesforce.json"  # the deal's number in your own Salesforce. deal.json goes to other people, this does not
SAVES = "saves"  # how often the decisions were saved, so an older page can tell that it is behind


class StoreError(Exception):
    """A file of the deal is missing or cannot be read."""


def _missing(path: Path) -> str:
    """Why a file of the deal is not there, in the order somebody would look for it."""
    folder, papers = path.parent, path.parent / "deal.json"
    if folder.is_file():
        return f"{folder} is a file. Give the folder it is in: {folder.parent}"
    if not folder.is_dir():
        return f"There is no folder {folder}"
    if path.name == "findings.json" and papers.exists():
        return f"This deal has not been read yet. Run: launch read {folder}"
    return f"{path.name if papers.exists() else papers.name} is missing in {folder}"


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, NotADirectoryError) as error:
        raise StoreError(_missing(path)) from error
    except json.JSONDecodeError as error:
        raise StoreError(f"{path.name} is not valid JSON: {error}") from error


def write_json(path: Path, data: object) -> None:
    """Write to a side file, then swap it in, so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    side = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=1, ensure_ascii=False)
            out.write("\n")
        side.replace(path)
    finally:
        side.unlink(missing_ok=True)


@dataclass(frozen=True)
class DealFolder:
    path: Path

    def _shape(self, kind: type, name: str, *, start_empty: bool = False) -> object:
        if start_empty and not (self.path / name).exists():
            return kind()
        try:
            return kind.from_json(_read(self.path / name))
        except ShapeError as error:
            raise StoreError(f"{name}: {error}") from error

    def deal(self) -> Deal:
        """The deal and its documents: a contract, and at most one document of each kind."""
        deal = self._shape(Deal, "deal.json")
        roles = [doc.role for doc in deal.documents]
        if "contract" not in roles:
            raise StoreError("deal.json: It lists no contract. The contract is the one document the tool needs")
        if twice := next((role for role in roles if roles.count(role) > 1), None):
            raise StoreError(f"deal.json: It lists two documents as {twice}. Join them into one PDF")
        kept = self.path / SALESFORCE
        return deal if deal.salesforce_id or not kept.exists() else replace(deal, salesforce_id=_read(kept).get("id"))

    def findings(self) -> Findings:
        return self._shape(Findings, "findings.json")

    def history(self) -> History | None:
        """Who did what and when, up to the end of the project. Nothing when nobody keeps it."""
        return self._shape(History, HISTORY) if (self.path / HISTORY).exists() else None

    def decisions(self) -> Decisions:
        """The decisions and what has gone to Jira. Two files, because the page writes one while a send writes the other."""
        return replace(self._made(), sent=self._shape(Decisions, "sent.json", start_empty=True).sent)

    def _made(self) -> Decisions:
        """What was decided in this folder. Until somebody decides something here, what the launch record says."""
        if not (self.path / DECISIONS).exists():
            history = self.history()
            return Launch(self.deal(), self.findings(), history).decisions() if history else Decisions()
        try:
            return Decisions.from_json({name: value for name, value in self._kept().items() if name != SAVES})
        except ShapeError as error:
            raise StoreError(f"{DECISIONS}: {error}") from error

    def _kept(self) -> dict:
        return _read(self.path / DECISIONS) if (self.path / DECISIONS).exists() else {}

    def saves(self) -> int:
        """How often the decisions have been saved so far."""
        return self._kept().get(SAVES, 0)

    def board(self) -> Board:
        return self._shape(Board, "board.json", start_empty=True)

    def drawn(self) -> Drawn:
        return self._shape(Drawn, "pages/seams.json", start_empty=True)

    def scans(self) -> Scans:
        return self._shape(Scans, "scans.json", start_empty=True)

    def save_findings(self, findings: Findings) -> None:
        write_json(self.path / "findings.json", findings.to_json())

    def save_decisions(self, decisions: Decisions) -> int:
        """Saves them and returns the number of this save."""
        number = self.saves() + 1
        kept = {name: value for name, value in decisions.to_json().items() if name != "sent"}
        write_json(self.path / DECISIONS, {**kept, SAVES: number})
        return number

    def save_sent(self, decisions: Decisions) -> None:
        write_json(self.path / "sent.json", {"sent": decisions.to_json()["sent"]})

    def save_board(self, board: Board) -> None:
        write_json(self.path / "board.json", board.to_json())

    def save_drawn(self, drawn: Drawn) -> None:
        write_json(self.path / "pages" / "seams.json", drawn.to_json())

    def save_scans(self, scans: Scans) -> None:
        write_json(self.path / "scans.json", scans.to_json())

    def save_salesforce_id(self, deal_id: str) -> None:
        write_json(self.path / SALESFORCE, {"id": deal_id})

    def pdf(self, document: Document) -> Path:
        return self.path / document.pdf

    def picture(self, role: str, page: int) -> Path:
        return self.path / "pages" / f"{role}-{page}.webp"
