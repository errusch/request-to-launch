"""Everything the approval page shows, worked out from the findings and the decisions made so far."""

from __future__ import annotations

import types
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from . import dates, plan, strips, wording
from .checks import money
from .days import Launch
from .models import (
    STAGES,
    Board,
    Deal,
    Decision,
    Decisions,
    Findings,
    Line,
    Problem,
    Progress,
    Requirement,
    Source,
    Term,
)
from .scans import Line as CopiedLine
from .scans import Scans
from .seams import Drawn, Seams
from .wording import STOPS, dollars

Record = dict[str, Any]

TRAIL_ORDER = ("contradicts", "promised_only", "asked_only", "partly", "changed", "new_in_contract", "kept")
GROUP_ORDER = ("Price and payment", "Setup", "Data", "Training", "Support", "Access and security", "Paperwork")


# Rows and problems


def _pages(sources: Iterable[Source]) -> list[int]:
    return sorted({source.page for source in sources})


def _decision(choice: Decision | None) -> Record | None:
    return choice.to_json() if choice else None


def _due(resolved: dates.Resolved, today: date, is_done: bool = False) -> Record:
    """A date with where it came from, and whether that day has passed. Nothing is late once it is done."""
    day = resolved.date
    return {"date": day.isoformat() if day else None, "words": wording.short(day) if day else None,
            "origin": resolved.origin, "reason": resolved.reason, "over": bool(day and day < today and not is_done)}


@dataclass(frozen=True)
class Room:
    """What a row needs to know about the documents of the deal, the questions and the ranking rules around it."""

    decisions: Decisions
    problems: Mapping[str, Problem]
    standing: Mapping[str, str]
    stops: tuple[str, ...]  # one for each document the deal has
    seams: Mapping[str, Seams]
    today: date
    copied: Mapping[str, tuple[CopiedLine, ...]]  # the words that were copied from pictures, by page
    names: Mapping[str, str]  # what the deal calls its background document, which nobody else has a name for
    launch: Launch | None = None  # what happened since, once the launch has a record

    def open(self, problem_ids: Iterable[str]) -> list[str]:
        """Questions nobody has closed yet. Notes do not count."""
        closed = {pid for pid, choice in self.decisions.items.items() if choice.action in plan.CLOSED}
        return [pid for pid in problem_ids if self.problems[pid].level != "note" and pid not in closed]

    def disputed(self, problem_ids: Iterable[str]) -> dict[str, set[int]]:
        """The contract pages of each question where pages disagree."""
        clashes = (self.problems[pid] for pid in problem_ids if self.problems[pid].kind == "conflict")
        return {problem.id: {s.page for s in problem.sources if s.doc == "contract"} for problem in clashes}


def _stops(record: Requirement | Line, stops: Iterable[str]) -> dict[str, list[int]]:
    return {stop: _pages(getattr(record, stop)) for stop in stops}


def result(record: Requirement | Line, room: Room) -> dict[str, str]:
    """How it came through, in a few words that fit its lines, and the part that matters most."""
    lines = plan.lines_of(record) if isinstance(record, Requirement) else (record,)
    said = wording.of_lines(lines, room.stops, disagrees=record.trail == "contradicts")
    return {"result": ", ".join(said), "brief": said[0]}


def fork(record: Requirement | Line, disputed: Mapping[str, set[int]] = types.MappingProxyType({})) -> Record | None:
    """Where pages disagree, and only the pages that do.

    ``disputed`` holds the contract pages of each question about pages that disagree. Without one that fits, it is the
    document with the most pages among the lines that disagree.
    """
    if record.trail != "contradicts":
        return None
    own = set(_pages(record.signed))
    if name := next((name for name, pages in disputed.items() if len(own & pages) > 1), None):
        return {"stop": "signed", "pages": sorted(own & disputed[name]), "question": name}
    lines = plan.lines_of(record) if isinstance(record, Requirement) else (record,)
    broken = [line for line in lines if line.trail == "contradicts"]
    pages = {stop: sorted({s.page for line in broken for s in getattr(line, stop)}) for stop in STOPS}
    stop = max(("signed", "promised", "asked"), key=lambda name: len(pages[name]))
    return {"stop": stop, "pages": pages[stop]}


def _line(line: Line, left_out: Sequence[str], room: Room) -> Record:
    return {
        "id": line.id, "text": line.text, "trail": line.trail, **result(line, room), "change": line.change,
        "origin": line.origin,
        "test": line.test, "stops": _stops(line, room.stops), "fork": fork(line, room.disputed(line.problems)),
        "strips": {stop: strips.cut(getattr(line, stop), room.seams, copied=room.copied) for stop in room.stops},
        "problems": list(line.problems), "open": room.open(line.problems), "left_out": line.id in left_out,
    }


def _is_clean(row: Requirement, room: Room) -> bool:
    """Nothing to look at twice: no question or note touches it, and none of its lines is new or changed."""
    same = ("kept", "new_in_contract") if room.stops == ("signed",) else ("kept",)
    return bool(wording.pages_of(row)) and not row.problems and all(x.trail in same for x in plan.lines_of(row))


def _disagrees(row: Requirement, room: Room) -> bool:
    """Its pages disagree, and nobody has closed a question about that yet."""
    clashes = [p for p in row.problems if room.problems[p].kind == "conflict"]
    closed = (room.decisions.items[p].action in plan.CLOSED for p in clashes if p in room.decisions.items)
    return row.trail == "contradicts" and not any(closed)


def _since(row: Requirement, choice: Decision | None, room: Room, has_passed: bool) -> list[str]:
    """Questions that were closed after the requirement was approved, so its test may no longer fit.

    Once the test has passed, a note that was closed late changes nothing.
    """
    if choice is None or choice.action not in plan.IN_PLAN:
        return []
    items = room.decisions.items
    on_it = [p for p in row.problems if not (has_passed and room.problems[p].level == "note")]
    return [p for p in on_it if p in items and items[p].action in plan.CLOSED and items[p].at > choice.at]


def _passed(row: Requirement, choice: Decision | None, launch: Launch | None) -> date | None:
    """The day its test passed. A test from before the approval proves nothing about what was approved."""
    day = launch.passed_on(row.id) if launch else None
    if day is None or choice is None or choice.action not in plan.IN_PLAN:
        return None
    return day if datetime.fromisoformat(choice.at).date() <= day else None


def _row(row: Requirement, room: Room) -> Record:
    choice = room.decisions.items.get(row.id)
    passed = _passed(row, choice, room.launch)
    now, left_out = plan.edited(row, choice), (choice.changes.get("without") or []) if choice else []
    due, waiting = dates.resolve(now.due, room.decisions.events, now.ready_by), room.open(now.problems)
    items, shown = room.decisions.items, _due(due, room.today, is_done=passed is not None)
    start = choice.changes.get("start") if choice else None
    return {
        "id": row.id, "text": now.text, "group": row.group, "trail": now.trail, **result(now, room),
        "stops": _stops(now, room.stops), "fork": fork(now, room.disputed(now.problems)),
        "lines": [_line(line, left_out, room) for line in plan.lines_of(row)],
        "test": now.test, "evidence": now.evidence, "owner": now.owner, "owner_role": now.owner_role,
        "accepted_by": now.accepted_by, "needs": now.needs, "depends_on": list(row.depends_on),
        "ready_by": now.ready_by, "start": start,
        "starts": f"{wording.short(dates.parse(start))}." if start else None,
        "due": {**shown, "said": wording.when(now.due, due, now.ready_by, shown["over"])},
        "problems": list(now.problems), "open": waiting,
        "clean": _is_clean(now, room), "unsigned": list(plan.unsigned(now.problems, items)),
        "disagrees": _disagrees(now, room), "since": _since(now, choice, room, passed is not None),
        "passed": dates.words(passed) if passed else None,
        "decision": _decision(choice),
    }


def _with_order(rows: Sequence[Record]) -> list[Record]:
    """Points at work that is due before something it comes after. What was left out is no work any more."""
    planned = [row for row in rows if not row["decision"] or row["decision"]["action"] in plan.IN_PLAN]
    days = {row["id"]: row["due"]["date"] for row in planned}
    before = {row["id"]: row["depends_on"] for row in rows}

    def later(row: Record) -> list[str]:
        day = row["due"]["date"]
        first = plan.comes_first(row["depends_on"], before, days)
        return [name for name in first if day and days[name] and days[name] > day]

    return [{**row, "too_early_for": later(row)} for row in rows]


def _sum(problem: Problem) -> Record | None:
    if problem.amount is None:
        return None
    pairs = zip(problem.amount_parts, problem.amount_working, strict=False)
    worked_out = [(part, how.split("-")) for part, how in pairs if how]
    return {
        "parts": [dollars(part) for part in problem.amount_parts], "total": dollars(problem.amount),
        "working": [f"{dollars(part)} is {dollars(more)} less {dollars(less)}" for part, (more, less) in worked_out],
    }


def _problem(problem: Problem, findings: Findings, room: Room) -> Record:
    decisions, choice = room.decisions, room.decisions.items.get(problem.id)
    return {
        "id": problem.id, "title": problem.title, "detail": problem.detail, "kind": problem.kind, "level": problem.level,
        "ask": problem.ask, "question": (choice.changes.get("question") if choice else None) or problem.question,
        "see": plan.where(problem, room.names), "sum": _sum(problem),
        "strips": strips.cut(problem.sources, room.seams, problem.amount_places, room.copied),
        "check": problem.check,
        "check_reason": problem.check_reason,
        "rows": [r.id for r in plan.touched(problem, findings.requirements, decisions)],
        "answer_by": _due(plan.answer_by(problem, findings.requirements, decisions), room.today),
        "decision": _decision(choice), "unsigned": bool(plan.unsigned([problem.id], decisions.items)),
    }


def _row_order(row: Record) -> tuple[int, int, int, str]:
    """Rows sit in the stage that needs them, then by topic, the broken ones first."""
    return STAGES.index(row["ready_by"]), GROUP_ORDER.index(row["group"]), TRAIL_ORDER.index(row["trail"]), row["id"]


def _set_aside(checks: Mapping[str, Any]) -> list[Record]:
    """Lines that were read but are not requirements, each with the reason given."""
    lines, reasons = checks.get("lines", {}), checks.get("coverage", {}).get("reasons", {})
    return [{**{k: lines[i][k] for k in ("doc", "page", "text")}, "reason": why} for i, why in reasons.items() if i in lines]


def _term(term: Term) -> Record:
    """A rule that stays in force, with the pages it is on."""
    def places(line: Line) -> list[Record]:
        return [{"doc": doc, "page": page} for doc, page in dict.fromkeys((s.doc, s.page) for s in line.sources)]

    lines = [{"text": line.text, "places": places(line)} for line in term.lines]
    return {"text": term.text, "reason": term.reason, "lines": lines}


def _standing(ground_rules: Mapping[str, Any]) -> Record:
    """Whether words found only in the request or the proposal still count once the contract is signed."""
    request = {d["part_of_contract"] for d in ground_rules.get("documents", []) if d["role"] == "request"}
    proposal = ground_rules.get("proposal_standing", {})
    asked = next((answer for answer in ("yes", "unclear", "no") if answer in request), "unclear")
    return {"asked": asked, "promised": proposal.get("counts", "unclear"), "text": proposal.get("text", "")}


def _counts(findings: Findings, decisions: Decisions) -> Record:
    to_settle = [p for p in findings.problems if p.level != "note"]
    return {
        "requirements": len(findings.requirements),
        "requirements_decided": sum(r.id in decisions.items for r in findings.requirements),
        "to_settle": len(to_settle), "to_settle_decided": sum(p.id in decisions.items for p in to_settle),
        "before_work": sum(p.level == "before_work" for p in to_settle),
        "notes": len(findings.problems) - len(to_settle),
    }


def _total_off(total: Mapping[str, Any]) -> str:
    parts = sum(money(part) for part in total["parts"])
    return f"{total['label']} says {dollars(total['stated'])}. Its parts add up to {dollars(str(parts))}."


def _coverage(checks: Mapping[str, Any]) -> Record:
    """What was read, what could not be read, and which printed totals do not add up."""
    counted = {k: v for k, v in checks.get("coverage", {}).items() if k != "reasons"}
    off = [_total_off(total) for total in checks.get("totals", []) if total["result"].startswith("off")]
    unread = [{"doc": doc, "pages": pages} for doc, pages in checks.get("hard_to_read", {}).items()]
    return {**counted, "hard_to_read": unread, "totals_off": off}


def _jira(decisions: Decisions, board: Board, known: Iterable[str]) -> Record:
    """Where each item stands in Jira, as of the last time the tool looked."""
    def one(name: str) -> Record:
        key, seen = decisions.sent[name].key, board.items.get(name, Progress())
        day = datetime.fromisoformat(seen.done_at).astimezone().date() if seen.done_at else None
        return {"key": key, "url": f"https://{board.site}/browse/{key}" if board.site else None,
                "done": decisions.sent[name].holds(seen), "started": seen.started, "by": seen.done_by,
                "on": dates.words(day) if day else None}

    return {"looked": board.at or None, "items": {name: one(name) for name in known if name in decisions.sent}}


def _is_over(rows: Sequence[Record]) -> bool:
    """Every requirement in the plan has passed its test."""
    planned = [row for row in rows if not row["decision"] or row["decision"]["action"] in plan.IN_PLAN]
    return bool(planned) and all(row["passed"] for row in planned)


def _record(launch: Launch | None) -> Record | None:
    """Where the launch record comes from, in its own words, and since when the system is live."""
    if launch is None:
        return None
    history, live = launch.history, launch.steps["go_live"].done
    return {"about": history.about, "label": history.label, "live": dates.words(dates.parse(live)) if live else None}


def build(deal: Deal, findings: Findings, decisions: Decisions, board: Board | None = None, drawn: Drawn | None = None,
          scans: Scans | None = None, today: date | None = None, launch: Launch | None = None) -> Record:
    standing, today = _standing(findings.ground_rules), today or date.today()
    stops = tuple(stop for stop, role in STOPS.items() if deal.has(role))
    room = Room(decisions, {p.id: p for p in findings.problems}, standing, stops, (drawn or Drawn()).pages, today,
                (scans or Scans()).pages, {d.role: d.label for d in deal.documents if d.role == "background"}, launch)
    rows = sorted(_with_order([_row(r, room) for r in findings.requirements]), key=_row_order)
    backwards = wording.backwards(decisions.events)
    warnings = [*([backwards] if backwards else []), *([] if _is_over(rows) else wording.days_over(decisions.events, today))]
    page_counts, known = findings.run.get("pages", {}), [x.id for x in (*findings.requirements, *findings.problems)]
    return {
        "deal": {**deal.to_json(), "value": dollars(deal.value) if deal.value else None,
                 "about": wording.about(deal, findings.ground_rules),
                 "documents": [{**d.to_json(), "pages": page_counts.get(d.role, 0)} for d in deal.documents]},
        "events": {name: decisions.events.get(name) for name in dates.PLAN_ORDER},
        "events_backwards": backwards, "events_warning": " ".join(warnings) or None,
        "rows": rows,
        "problems": [_problem(p, findings, room) for p in findings.problems],
        "dropped": [{"title": d.problem.title, "reason": d.reason,
                     "source": {"doc": d.source.doc, "page": d.source.page} if d.source else None}
                    for d in findings.dropped],
        "terms": [_term(term) for term in findings.terms],
        "standing": standing,
        "counts": _counts(findings, decisions),
        "coverage": _coverage(findings.checks),
        "set_aside": _set_aside(findings.checks),
        "held_back": findings.checks.get("held_back", 0),
        "jira": _jira(decisions, board or Board(), known),
        "messages": plan.messages(findings, decisions, deal.title, today, room.names),
        "record": _record(launch),
    }
