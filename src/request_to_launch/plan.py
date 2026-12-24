"""Turns the approved list into plan items. Pure: same findings and decisions, same plan."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from types import MappingProxyType

from . import dates
from .dates import DOC_WORDS as DOC_WORDS  # send.py takes them from here
from .grouping import SIDES, trail_of
from .models import Answer, Decision, Decisions, Due, Findings, Line, Problem, Requirement, Shape, Source, replace
from .wording import listed

IN_PLAN = ("approve", "change")
SENT_QUESTIONS = ("ask", "answered")
CLOSED = ("answered", "settled", "not_a_problem")
LEFT = "left"  # starts the mark of an item that is out of the plan
LEAD_TIME = 10  # business days between an answer and the start of the work that waits for it
OPENS = {"work_start": "kickoff", "testing": "work_start", "go_live": "testing"}  # from this day a stage can be worked on
EDITABLE = ("text", "test", "owner", "owner_role", "accepted_by", "needs", "evidence", "ready_by")
BLOCKS_NOTHING = "It blocks nothing in the plan"
MESSAGE_WORDS = {"background": "background document"}
NO_NAMES: Mapping[str, str] = MappingProxyType({})
ASK_WORDS = {"customer": "the customer", "vendor": "the vendor", "sales": "sales", "finance": "finance", "legal": "legal"}


def fingerprint(data: object) -> str:
    """A short code that changes when the data does."""
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Amendment(Shape):
    """An answer that changes the contract, and the day the amendment for it was signed."""

    question: str
    signed_on: str | None = None


@dataclass(frozen=True)
class PlanItem(Shape):
    """One task in the launch plan: a requirement to deliver, or a question to get answered."""

    id: str
    kind: str  # requirement or question
    title: str
    state: str  # ready, waiting, open or answered
    owner: str
    owner_role: str | None
    due: str | None
    due_origin: str  # stated, calculated, planned, waiting or none
    due_reason: str
    sources: tuple[Source, ...]
    test: str | None = None
    evidence: str | None = None
    accepted_by: str | None = None
    needs: str | None = None
    question: str | None = None
    answer: str | None = None
    answered_by: str | None = None  # who answered, on what day, and where it is written down
    waits_for: tuple[str, ...] = ()
    comes_after: tuple[str, ...] = ()
    group: str = ""
    lines: tuple[Line, ...] = ()
    undecided: tuple[str, ...] = ()  # titles of the questions it waits for that nobody has decided yet
    amendments: tuple[Amendment, ...] = ()
    before_work: bool = False  # a question that has to be settled before work starts

    @property
    def unsigned(self) -> bool:
        """An answer behind it changes the contract, and nobody has written down that the amendment is signed."""
        return _unsigned(self.amendments)

    def stand(self) -> str:
        """The state in one word. An answer that is not signed stands apart, because work still waits for it."""
        return "unsigned" if self.state == "answered" and self.unsigned else self.state

    def proof(self) -> str:
        """Changes when what has to be proven at launch does. A new date or owner does not count, and a question has none."""
        return fingerprint([self.title, self.test]) if self.kind == "requirement" else ""

    def mark(self) -> str:
        """Changes when anything in the item does. Its first word is where the item stands, for the next send to read."""
        return f"{self.stand()}-{fingerprint(self.to_json())}"


def left_mark(choice: Decision | None) -> str:
    """The mark of an item that is out of the plan. It changes with the decision on it and the reason."""
    return f"{LEFT}-{fingerprint([choice.action, choice.note] if choice else None)}"


def label(deal_id: str, item_id: str) -> str:
    """The Jira label an item is found by. Lowercase letters, digits and hyphens only."""
    clean = re.sub(r"[^a-z0-9]+", "-", f"{deal_id}-{item_id}".lower()).strip("-")
    return f"rtl-{clean}"


def lines_of(row: Requirement) -> tuple[Line, ...]:
    """The checklist of a requirement. One that was never split is its own single line."""
    if row.lines:
        return row.lines
    trail = "changed" if row.trail == "partly" else row.trail
    return (Line(row.id, row.text, trail, row.test, row.asked, row.promised, row.signed, row.change, row.problems),)


def _without(row: Requirement, left_out: Iterable[str]) -> dict[str, object]:
    """What stays once some lines are taken out: their pages and questions go with them."""
    lines = tuple(line for line in row.lines if line.id not in set(left_out))
    sides = {side: tuple(dict.fromkeys(s for line in lines for s in getattr(line, side))) for side in SIDES}
    problems = tuple(dict.fromkeys(p for line in lines for p in line.problems))
    return {**sides, "lines": lines, "problems": problems, "trail": trail_of(line.trail for line in lines)}


def edited(row: Requirement, decision: Decision | None) -> Requirement:
    """The requirement as the reviewer left it."""
    if decision is None or not decision.changes:
        return row
    changes = {name: decision.changes[name] for name in EDITABLE if name in decision.changes}
    if decision.changes.get("without"):
        changes = {**changes, **_without(row, decision.changes["without"])}
    if "due" in decision.changes:
        changes["due"] = Due.from_json(decision.changes["due"])
    return replace(row, **changes)


def _amendments(problems: Iterable[str], items: Mapping[str, Decision]) -> tuple[Amendment, ...]:
    """The answers to these questions that change the contract."""
    answers = {p: items[p].answer for p in problems if p in items}
    return tuple(Amendment(p, a.signed_on or None) for p, a in answers.items() if a and a.changes_contract)


def _unsigned(amendments: Iterable[Amendment]) -> bool:
    return any(amendment.signed_on is None for amendment in amendments)


def unsigned(problems: Iterable[str], items: Mapping[str, Decision]) -> tuple[str, ...]:
    """The questions whose answer changes the contract and still waits for a signed amendment."""
    return tuple(a.question for a in _amendments(problems, items) if a.signed_on is None)


def _waits_for(row: Requirement, items: Mapping[str, Decision], serious: Collection[str]) -> tuple[str, ...]:
    """The questions on a requirement that nobody has decided, or that were asked and are not answered yet."""
    return tuple(p for p in row.problems if p in serious and (p not in items or items[p].action == "ask"))


def comes_first(names: Iterable[str], before: Mapping[str, Sequence[str]], planned: Collection[str],
                passed: frozenset[str] = frozenset()) -> tuple[str, ...]:
    """The work in the plan that has to be finished first. What was left out hands on what it was waiting for itself."""
    found = ((name,) if name in planned else comes_first(before.get(name, ()), before, planned, passed | {name})
             for name in names if name not in passed)
    return tuple(dict.fromkeys(name for some in found for name in some))


def _requirement(row: Requirement, decisions: Decisions, serious: Mapping[str, str], first: tuple[str, ...]) -> PlanItem:
    """A requirement waits for answers and for signatures.

    ``serious`` holds the title of every question that can hold work back, by its id.
    """
    row = edited(row, decisions.items[row.id])
    due = dates.resolve(row.due, decisions.events, row.ready_by)
    waits_for, amendments = _waits_for(row, decisions.items, serious), _amendments(row.problems, decisions.items)
    return PlanItem(
        id=row.id, kind="requirement", title=row.text, owner=row.owner, owner_role=row.owner_role,
        state="waiting" if waits_for or _unsigned(amendments) else "ready", amendments=amendments,
        due=due.date.isoformat() if due.date else None, due_origin=due.origin, due_reason=due.reason,
        sources=(*row.signed, *row.promised, *row.asked), test=row.test, evidence=row.evidence,
        accepted_by=row.accepted_by, needs=row.needs, waits_for=waits_for, group=row.group, lines=row.lines,
        comes_after=first,
        undecided=tuple(serious[name] for name in waits_for if name not in decisions.items),
    )


def starts(row: Requirement, decisions: Decisions) -> date | None:
    """The day work on it starts. Unless one was set that is as soon as its stage opens, and never after it is due."""
    choice, opens = decisions.items.get(row.id), decisions.events.get(OPENS[row.ready_by])
    first = (choice.changes.get("start") if choice else None) or opens
    due = dates.resolve(row.due, decisions.events, row.ready_by).date
    return min((day for day in (dates.parse(first) if first else None, due) if day), default=None)


def touched(problem: Problem, rows: Iterable[Requirement], decisions: Decisions) -> tuple[Requirement, ...]:
    """The requirements a question is about, as the reviewer left them. What was left out no longer counts."""
    choices = decisions.items
    kept = (edited(r, choices.get(r.id)) for r in rows if r.id not in choices or choices[r.id].action in IN_PLAN)
    return tuple(r for r in kept if problem.id in r.problems)


def answer_by(problem: Problem, rows: Iterable[Requirement], decisions: Decisions) -> dates.Resolved:
    """When a question needs its answer. A date set during review wins."""
    choice = decisions.items.get(problem.id)
    if choice and choice.changes.get("answer_by"):
        return dates.Resolved(dates.parse(str(choice.changes["answer_by"])), "planned", "Set during review")
    if problem.level == "note":
        return dates.Resolved(None, "none", BLOCKS_NOTHING)
    kickoff = dates.parse(decisions.events["kickoff"]) if decisions.events.get("kickoff") else None
    by_kickoff = dates.Resolved(kickoff, "planned", "Needed by kickoff")
    if problem.level == "before_work" and kickoff:
        return by_kickoff
    blocked = touched(problem, rows, decisions)
    if not blocked:
        return dates.Resolved(None, "none", BLOCKS_NOTHING)
    first = min((day for row in blocked if (day := starts(row, decisions))), default=None)
    if first is None:
        return dates.Resolved(None, "none", "Nothing it blocks has a date yet")
    day = dates.add_days(first, -LEAD_TIME, business=True)
    if kickoff and day < kickoff <= first:
        return by_kickoff  # what can wait is never due before the questions that cannot
    return dates.Resolved(day, "planned", f"{LEAD_TIME} business days before the work it blocks starts")


def _answered_by(answer: Answer) -> str:
    where = answer.where.strip().rstrip(".")
    return f"{answer.by_role} on {dates.words(dates.parse(answer.date))}. Written down here: {where}."


def _question(problem: Problem, rows: Iterable[Requirement], decisions: Decisions) -> PlanItem:
    choice = decisions.items[problem.id]
    due = answer_by(problem, rows, decisions)
    return PlanItem(
        id=problem.id, kind="question", title=problem.title, state="open" if choice.action == "ask" else "answered",
        owner=problem.ask, owner_role=None, due=due.date.isoformat() if due.date else None, due_origin=due.origin,
        due_reason=due.reason, sources=problem.sources, question=str(choice.changes.get("question") or problem.question),
        answer=choice.answer.text if choice.answer else None,
        answered_by=_answered_by(choice.answer) if choice.answer else None,
        amendments=_amendments([problem.id], decisions.items), before_work=problem.level == "before_work",
    )


def build(findings: Findings, decisions: Decisions) -> tuple[PlanItem, ...]:
    chosen = decisions.items
    rows = [r for r in findings.requirements if r.id in chosen and chosen[r.id].action in IN_PLAN]
    asked = [p for p in findings.problems if p.id in chosen and chosen[p.id].action in SENT_QUESTIONS]
    serious, planned = {p.id: p.title for p in findings.problems if p.level != "note"}, {row.id for row in rows}
    before = {row.id: row.depends_on for row in findings.requirements}
    return (
        *(_requirement(row, decisions, serious, comes_first(row.depends_on, before, planned)) for row in rows),
        *(_question(p, findings.requirements, decisions) for p in asked),
    )


def outdated(old: Findings, new: Findings, decisions: Decisions) -> tuple[str, ...]:
    """Decided items whose words are different in a new reading. A decision only stands for the words it was made on."""
    def words(findings: Findings) -> dict[str, tuple[str | None, ...]]:
        return {**{row.id: (row.text, row.test) for row in findings.requirements},
                **{problem.id: (problem.title, problem.question) for problem in findings.problems}}

    before, after = words(old), words(new)
    return tuple(name for name in decisions.items if name in before and before[name] != after.get(name, before[name]))


def to_settle(findings: Findings, decisions: Decisions) -> tuple[Problem, ...]:
    """Questions that still need an answer, asked or not. Small notes do not count."""
    closed = {name for name, choice in decisions.items.items() if choice.action in CLOSED}
    return tuple(p for p in findings.problems if p.level != "note" and p.id not in closed)


def _runs(pages: Iterable[int]) -> list[str]:
    """Page numbers in order. Three or more in a row are written as a span, like 766 to 768."""
    runs: list[tuple[int, int]] = []
    for page in sorted(set(pages)):
        runs = [*runs[:-1], (runs[-1][0], page)] if runs and page == runs[-1][1] + 1 else [*runs, (page, page)]

    def span(first: int, last: int) -> list[str]:
        return [f"{first} to {last}"] if last - first > 1 else [str(page) for page in range(first, last + 1)]

    return [words for first, last in runs for words in span(first, last)]


def _pages(sources: Iterable[Source], names: Mapping[str, str]) -> str:
    """Where to look, like: proposal pages 766 to 768 and contract page 759."""
    places = dict.fromkeys((source.doc, source.page) for source in sources)
    by_doc = {doc: [page for name, page in places if name == doc] for doc, _ in places}
    named = ((names.get(doc) or MESSAGE_WORDS.get(doc, doc), pages) for doc, pages in by_doc.items())
    return listed([f"{doc} page{'s' if len(pages) > 1 else ''} {listed(_runs(pages))}" for doc, pages in named])


def where(problem: Problem, names: Mapping[str, str] = NO_NAMES) -> str | None:
    """Tells the person who answers which pages the question is about. ``names`` holds a deal's own word for a document."""
    return f"See {_pages(problem.sources, names)}." if problem.sources else None


def questions_in(words: str) -> list[str]:
    """One or two questions stay a sentence. More of them about one subject are read one by one."""
    return re.split(r"(?<=\?)\s+", words) if words.count("?") > 2 else [words]


def messages(findings: Findings, decisions: Decisions, title: str, today: date | None = None,
             names: Mapping[str, str] = NO_NAMES) -> dict[str, str]:
    """One message for each person who has to answer something, ready to paste into an email."""
    today = today or date.today()
    asked = [p for p in findings.problems if (c := decisions.items.get(p.id)) and c.action == "ask"]
    written = {}
    for who in dict.fromkeys(p.ask for p in asked):
        lines = [f"Questions for {ASK_WORDS[who]} about the {title}", ""]
        for number, problem in enumerate((p for p in asked if p.ask == who), 1):
            due = answer_by(problem, findings.requirements, decisions).date
            question = decisions.items[problem.id].changes.get("question") or problem.question
            when = f" Please answer by {dates.words(due)}." if due and due >= today else ""
            pages = [f"   {see}"] if (see := where(problem, names)) else []
            words = "\n   ".join(questions_in(question))
            lines = [*lines, f"{number}. {words}{when}", *pages, ""]
        written = {**written, who: "\n".join(lines).strip() + "\n"}
    return written
