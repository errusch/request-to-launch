"""The approval page. Runs on this computer only and saves every decision at once."""

from __future__ import annotations

import errno
import json
import logging
import re
import shlex
import sys
import threading
from collections.abc import Callable
from datetime import datetime
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import dates, pictures, reports, view
from .days import Launch
from .models import (
    DOCS,
    PROBLEM_ACTIONS,
    REQUIREMENT_ACTIONS,
    Answer,
    Decision,
    Decisions,
    Due,
    Findings,
    Requirement,
    ShapeError,
    replace,
)
from .plan import EDITABLE, edited, lines_of
from .reports import weeks
from .store import DealFolder

log = logging.getLogger("launch.page")


class PageError(Exception):
    """The approval page cannot start on this computer."""

WEB = Path(__file__).parent / "web"
HOST = "127.0.0.1"
MAX_BODY = 200_000
KINDS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".woff2": "font/woff2", ".svg": "image/svg+xml"}
PAPER = rf"({'|'.join(DOCS)})-(\d{{1,5}})"
PAGES = {"/": "index.html", "/status.html": "status.html"}
PICTURE = re.compile(rf"^/pages/{PAPER}\.webp$")
WORDS = re.compile(rf"^/words/{PAPER}$")
ASSET = re.compile(r"^/((?:fonts/)?[A-Za-z0-9_-]+\.(?:css|js|woff2|svg))$")
MOST_DAYS = 3_650  # ten years. A larger number is a date typed into the wrong box
NEVER_EMPTY = {"text": "The requirement cannot be empty", "test": "The launch test cannot be empty",
               "evidence": "Say what proof to keep"}
BEHIND = ("Something was decided in another window since this page was loaded, so nothing was saved. "
          "Load the decisions again, then try once more.")
NEEDS_REASON = ("settled", "not_a_problem", "leave_out")
RULES = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'"


class Refused(ValueError):
    """The page asked for something that cannot be saved. The text is shown to the reviewer."""


class Behind(Refused):
    """The page is older than the saved decisions."""


def _now() -> str:
    """Fine enough to tell whether an answer came before or after an approval."""
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


# Turning a request into a decision


def _check_left_out(left_out: Any, row: Requirement, note: str) -> None:
    """Single lines may be left out of a requirement, with a reason, as long as one line stays."""
    known = {line.id for line in lines_of(row)}
    if not isinstance(left_out, list):
        raise Refused("The lines to leave out must be a list")
    if unknown := sorted({str(line_id) for line_id in left_out} - known):
        raise Refused(f"There is no line {', '.join(unknown)} in {row.id}")
    if set(left_out) >= known:
        raise Refused("That is every line. Leave out the whole requirement instead")
    if left_out and not note:
        raise Refused("Add a short reason for the lines you leave out")


def _check_due(value: dict[str, Any]) -> None:
    due = Due.from_json(value)
    if due.days is not None and type(due.days) is not int:
        raise Refused("Write a whole number of days")
    if abs(due.days or 0) > MOST_DAYS:
        raise Refused(f"That is too many days. The most is {MOST_DAYS:,}")
    dates.resolve(due, {})


def _check_value(name: str, value: Any) -> None:
    """One changed value, for a new decision and for one that was saved earlier."""
    if name in NEVER_EMPTY and not str(value or "").strip():
        raise Refused(NEVER_EMPTY[name])
    if name == "due" and value:
        _check_due(value)
    if name in ("answer_by", "start") and value:
        dates.parse(value)


def _is_usable(name: str, value: Any) -> bool:
    try:
        _check_value(name, value)
    except (Refused, ShapeError, dates.DateError):
        return False
    return True


def _usable(state: Decisions) -> tuple[Decisions, dict[str, list[str]]]:
    """The decisions without saved values that would stop the page, and which values those are."""
    bad = {item_id: [name for name, value in choice.changes.items() if not _is_usable(name, value)]
           for item_id, choice in state.items.items()}
    unusable = {item_id: names for item_id, names in bad.items() if names}
    return replace(state, items={item_id: _drop(choice, bad[item_id]) for item_id, choice in state.items.items()}), unusable


def _drop(choice: Decision, names: list[str]) -> Decision:
    return replace(choice, changes={name: value for name, value in choice.changes.items() if name not in names})


def _check_changes(changes: dict[str, Any], row: Requirement | None, note: str) -> dict[str, Any]:
    allowed = (*EDITABLE, "start", "due", "without") if row else ("question", "answer_by")
    if unknown := sorted(set(changes) - set(allowed)):
        raise Refused(f"{', '.join(unknown)} cannot be changed here")
    for name, value in changes.items():
        _check_value(name, value)
    if row and "without" in changes:
        _check_left_out(changes["without"], row, note)
    return changes


def _decision(body: dict[str, Any], row: Requirement | None, reviewer: str) -> Decision:
    action = body.get("action")
    if action not in (REQUIREMENT_ACTIONS if row else PROBLEM_ACTIONS):
        raise Refused("That choice does not fit this item")
    note = str(body.get("note") or "").strip()
    if action in NEEDS_REASON and not note:
        raise Refused("Add a short reason first")
    answer = Answer.from_json(body["answer"]) if body.get("answer") else None
    if action == "answered" and not (answer and answer.text.strip()):
        raise Refused("Write down the answer first")
    for day in (answer.date, answer.signed_on) if answer else ():
        if day is not None:
            dates.parse(day)
    changes = _check_changes(body.get("changes") or {}, row, note)
    decision = Decision(action=action, by=reviewer, at=_now(), note=note, changes=changes, answer=answer)
    if row:
        edited(row, decision)  # raises when a change does not fit, before anything is saved
    return decision


def _decide(body: dict[str, Any], state: Decisions, findings: Findings, reviewer: str) -> Decisions:
    rows, problems = {r.id: r for r in findings.requirements}, {p.id for p in findings.problems}
    for item_id in body.get("ids") or [body.get("id")]:
        if item_id not in rows and item_id not in problems:
            raise Refused(f"There is no item {item_id}")
        decision = _decision(body, rows.get(item_id), reviewer)
        state = state.with_item(item_id, decision)
        if body.get("made_at"):  # a decision that is put back keeps the day it was made
            state = replace(state, items={**state.items, item_id: replace(decision, at=_moment(body["made_at"]))})
    return state


def _moment(text: str) -> str:
    try:
        return datetime.fromisoformat(text).isoformat()
    except (TypeError, ValueError) as error:
        raise Refused("The time of the earlier decision cannot be read") from error


def _undo(body: dict[str, Any], state: Decisions, _findings: Findings, reviewer: str) -> Decisions:
    for item_id in body.get("ids") or [body.get("id")]:
        if item_id not in state.items:
            raise Refused("There is nothing to undo")
        state = state.without_item(item_id, by=reviewer, at=_now())
    return state


def _event(body: dict[str, Any], state: Decisions, _findings: Findings, _reviewer: str) -> Decisions:
    if body.get("event") not in dates.PLAN_ORDER:
        raise Refused("That date cannot be set here")
    if body.get("date"):
        dates.parse(body["date"])
    return state.with_event(body["event"], body.get("date") or None)


ACTIONS: dict[str, Callable[[dict[str, Any], Decisions, Findings, str], Decisions]] = {
    "/api/decide": _decide, "/api/undo": _undo, "/api/event": _event,
}


# The server


class Page(BaseHTTPRequestHandler):
    """Answers the page. One lock keeps two quick clicks from saving over each other."""

    lock = threading.Lock()

    def __init__(self, *args: Any, folder: DealFolder, reviewer: str, launch: str, **options: Any) -> None:
        self.folder, self.reviewer, self.launch = folder, reviewer, launch
        super().__init__(*args, **options)

    def _is_local(self) -> bool:
        name = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        return name in (HOST, "localhost")

    def _send(self, status: HTTPStatus, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", RULES)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _file(self, path: Path) -> None:
        if not path.is_file():
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        self._send(HTTPStatus.OK, path.read_bytes(), KINDS[path.suffix])

    def _picture(self, role: str, page: int) -> None:
        self._send(HTTPStatus.OK, pictures.sheet(self.folder, self.folder.deal(), role, page), "image/webp")

    def _words(self, role: str, page: int) -> None:
        self._json({"text": pictures.words(self.folder, self.folder.deal(), role, page)})

    def _view(self, decisions: Decisions, saves: int) -> dict[str, Any]:
        folder = self.folder
        deal, findings, history = folder.deal(), folder.findings(), folder.history()
        launch = Launch(deal, findings, history) if history else None
        state, unusable = _usable(decisions)
        shown = view.build(deal, findings, state, folder.board(), folder.drawn(), folder.scans(), launch=launch)
        command = f"{self.launch} send {shlex.quote(str(folder.path.absolute()))}"
        return {**shown, "send": command, "saves": saves, "unusable": unusable}

    def _save(self, action: Callable[..., Decisions], body: dict[str, Any]) -> tuple[Decisions, int]:
        """Saves one decision, unless the page has not seen the newest ones."""
        with self.lock:
            if body.get("saves", self.folder.saves()) != self.folder.saves():
                raise Behind(BEHIND)
            state = action(body, self.folder.decisions(), self.folder.findings(), self.reviewer)
            return state, self.folder.save_decisions(state)

    def _status(self) -> None:
        """The launch, week by week. A deal has none before its record is written."""
        try:
            self._json(weeks.build(reports.launch_of(self.folder)))
        except reports.ReportError as error:
            self._json({"error": str(error)}, HTTPStatus.NOT_FOUND)

    def _page_of(self, path: str) -> bool:
        """Answer with a page of the documents, as a picture or as words, if that is what the address asks for."""
        for pattern, reply in ((PICTURE, self._picture), (WORDS, self._words)):
            if found := pattern.match(path):
                try:
                    reply(found[1], int(found[2]))
                except pictures.PageMissing as error:
                    self._json({"error": str(error)}, HTTPStatus.NOT_FOUND)
                return True
        return False

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if not self._is_local():
            self._json({"error": "This page only answers on this computer"}, HTTPStatus.FORBIDDEN)
        elif name := PAGES.get(path):
            self._file(WEB / name)
        elif path == "/api/deal":
            with self.lock:
                now = self.folder.decisions(), self.folder.saves()
            self._json(self._view(*now))
        elif path == "/api/launch":
            self._status()
        elif found := ASSET.match(path):
            self._file(WEB / found[1])
        elif not self._page_of(path):
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if not self._is_local() or self.headers.get("X-Launch") != "1":
            self._json({"error": "Decisions can only be made on the approval page"}, HTTPStatus.FORBIDDEN)
            return
        action = ACTIONS.get(self.path)
        if action is None:
            self._json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), MAX_BODY)))
            saved = self._save(action, body)
        except Behind as error:
            self._json({"error": str(error), "behind": True}, HTTPStatus.CONFLICT)
            return
        except (Refused, ShapeError, dates.DateError, json.JSONDecodeError) as error:
            self._json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
            return
        self._json(self._view(*saved))

    def log_message(self, format: str, *args: Any) -> None:
        log.debug(format, *args)


class Local(ThreadingHTTPServer):
    """A browser asks for all parts of the page at once, so many of them may wait in line."""

    request_queue_size = 128

    def handle_error(self, request: Any, client_address: Any) -> None:
        """A browser that moves on before a picture has arrived is no error."""
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


def make(folder: DealFolder, reviewer: str, port: int, launch: str = "launch") -> ThreadingHTTPServer:
    """``launch`` is how this tool is started here, so the page can show the next command."""
    try:
        return Local((HOST, port), partial(Page, folder=folder, reviewer=reviewer, launch=launch))
    except (OSError, OverflowError) as error:
        if getattr(error, "errno", None) == errno.EADDRINUSE:
            other = f"Close the other page with Ctrl+C, or add --port {port + 1}"
            raise PageError(f"Port {port} is already in use. {other}") from error
        raise PageError(f"Port {port} cannot be used here. Pick one from 1024 to 65535, such as --port 8766") from error
