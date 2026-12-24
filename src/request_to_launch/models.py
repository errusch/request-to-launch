"""The shapes everything else passes around. All of them are read-only."""

from __future__ import annotations

import types
import typing
from collections.abc import Mapping
from dataclasses import MISSING, dataclass, field, fields, replace
from datetime import datetime

__all__ = ["replace"]

DOCS = ("request", "proposal", "contract", "background")  # background documents bind nobody, but can answer a question
GROUPS = ("Setup", "Data", "Training", "Support", "Price and payment", "Access and security", "Paperwork")
TRAILS = ("kept", "changed", "contradicts", "promised_only", "asked_only", "new_in_contract")
REQUIREMENT_TRAILS = (*TRAILS, "partly")  # partly: some of its lines are in the contract and some are not
OWNERS = ("vendor", "customer", "both")
DUE_KINDS = ("stated", "from_event", "planned", "none")
EVENTS = ("contract_start", "kickoff", "work_start", "testing", "go_live", "final_acceptance", "other")
STAGES = ("work_start", "testing", "go_live")  # what the launch needs a requirement for
PROBLEM_KINDS = ("conflict", "price", "promised_not_signed", "no_date", "vague", "unanswered", "blank", "fact")
LEVELS = ("before_work", "before_launch", "note")
ASKS = ("customer", "vendor", "sales", "finance", "legal")
CHECKS = ("stands", "softened")
REQUIREMENT_ACTIONS = ("approve", "change", "leave_out")
PROBLEM_ACTIONS = ("ask", "answered", "settled", "not_a_problem")
ACTIONS = REQUIREMENT_ACTIONS + PROBLEM_ACTIONS


class ShapeError(ValueError):
    """Data does not have the shape the tool expects."""


def one_of(name: str, value: object, allowed: tuple[str, ...]) -> None:
    if value not in allowed:
        raise ShapeError(f"{name} is {value!r}, expected one of {', '.join(allowed)}")


def _to_json(value: object) -> object:
    if isinstance(value, Shape):
        return value.to_json()
    if isinstance(value, tuple | list):
        return [_to_json(v) for v in value]
    if isinstance(value, Mapping):
        return {k: _to_json(v) for k, v in value.items()}
    return value


def _from_json(kind: object, value: object) -> object:
    """Turn plain JSON into the declared type of a field."""
    if value is None:
        return None
    origin, args = typing.get_origin(kind), typing.get_args(kind)
    if origin in (types.UnionType, typing.Union):
        return _from_json(next(a for a in args if a is not type(None)), value)
    if isinstance(kind, type) and issubclass(kind, Shape):
        return kind.from_json(value)
    if origin is tuple:
        return tuple(_from_json(args[0], v) for v in value) if args[-1] is Ellipsis else tuple(value)
    if origin is dict:
        return {k: _from_json(args[1], v) for k, v in value.items()}
    return value


class Shape:
    """Adds JSON in and out to a frozen dataclass."""

    def to_json(self) -> dict:
        return {f.name: _to_json(getattr(self, f.name)) for f in fields(self)}

    @classmethod
    def from_json(cls, data: Mapping) -> typing.Self:
        if not isinstance(data, Mapping):
            raise ShapeError(f"{cls.__name__} needs an object, got {type(data).__name__}")
        known = {f.name: f for f in fields(cls)}
        if extra := sorted(set(data) - set(known)):
            raise ShapeError(f"{cls.__name__} does not know {', '.join(extra)}")
        needed = [n for n, f in known.items() if f.default is MISSING and f.default_factory is MISSING]
        if missing := [n for n in needed if n not in data]:
            raise ShapeError(f"{cls.__name__} is missing {', '.join(missing)}")
        hints = typing.get_type_hints(cls)
        return cls(**{name: _from_json(hints[name], value) for name, value in data.items()})


@dataclass(frozen=True)
class Source(Shape):
    """Words copied from one page. Boxes say where they sit, as shares of the page. Rows hold the cells of a table."""

    doc: str
    page: int
    quote: str
    boxes: tuple[tuple[float, float, float, float], ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()

    def __post_init__(self) -> None:
        one_of("doc", self.doc, DOCS)


@dataclass(frozen=True)
class Due(Shape):
    """When something is due and where that date comes from."""

    kind: str
    date: str | None = None
    event: str | None = None
    days: int | None = None
    business_days: bool = False
    text: str | None = None
    source: Source | None = None

    def __post_init__(self) -> None:
        one_of("due kind", self.kind, DUE_KINDS)
        if self.event is not None:
            one_of("event", self.event, EVENTS)


@dataclass(frozen=True)
class Problem(Shape):
    id: str
    title: str
    detail: str
    kind: str
    level: str
    sources: tuple[Source, ...]
    ask: str
    question: str
    amount: str | None = None
    amount_parts: tuple[str, ...] = ()
    amount_working: tuple[str, ...] = ()  # "16546.95-16065.00" for a part no page prints, else ""
    amount_places: tuple[Source, ...] = ()  # where the cited pages print the parts of the sum
    check: str = "stands"
    check_reason: str = ""

    def __post_init__(self) -> None:
        one_of("problem kind", self.kind, PROBLEM_KINDS)
        one_of("level", self.level, LEVELS)
        one_of("ask", self.ask, ASKS)
        one_of("check", self.check, CHECKS)


@dataclass(frozen=True)
class Line(Shape):
    """One small thing that can pass or fail by itself. It keeps its own test and its own pages."""

    id: str
    text: str
    trail: str
    test: str
    asked: tuple[Source, ...] = ()
    promised: tuple[Source, ...] = ()
    signed: tuple[Source, ...] = ()
    change: str | None = None
    problems: tuple[str, ...] = ()
    origin: str | None = None  # the older document inside the contract that a contract-only line comes from

    def __post_init__(self) -> None:
        one_of("trail", self.trail, TRAILS)

    @property
    def sources(self) -> tuple[Source, ...]:
        return (*self.signed, *self.promised, *self.asked)


@dataclass(frozen=True)
class Requirement(Shape):
    """What a person approves. Its lines are the checklist behind it."""

    id: str
    text: str
    group: str
    asked: tuple[Source, ...]
    promised: tuple[Source, ...]
    signed: tuple[Source, ...]
    trail: str
    test: str
    evidence: str
    owner: str
    due: Due
    accepted_by: str | None = None  # the role that signs off, None when the documents name nobody
    change: str | None = None
    owner_role: str | None = None
    needs: str | None = None  # what the customer has to supply first
    depends_on: tuple[str, ...] = ()
    problems: tuple[str, ...] = ()
    covers: tuple[str, ...] = ()  # ids of what was read in the documents
    lines: tuple[Line, ...] = ()
    ready_by: str = "go_live"

    def __post_init__(self) -> None:
        one_of("group", self.group, GROUPS)
        one_of("trail", self.trail, REQUIREMENT_TRAILS)
        one_of("owner", self.owner, OWNERS)
        one_of("ready_by", self.ready_by, STAGES)


@dataclass(frozen=True)
class Term(Shape):
    """A rule that stays in force and asks nobody to do anything before launch."""

    text: str
    reason: str
    lines: tuple[Line, ...] = ()


@dataclass(frozen=True)
class Dropped(Shape):
    """A problem the skeptic proved wrong, kept so the reader can see why."""

    problem: Problem
    reason: str
    source: Source | None = None


@dataclass(frozen=True)
class Findings(Shape):
    deal: str
    run: dict[str, object]
    ground_rules: dict[str, object]
    requirements: tuple[Requirement, ...]
    problems: tuple[Problem, ...]
    dropped: tuple[Dropped, ...] = ()
    terms: tuple[Term, ...] = ()
    checks: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Document(Shape):
    role: str
    label: str
    pdf: str
    first_page: int = 1
    url: str | None = None  # where this document can be opened, when it is not part of the deal's one file

    def __post_init__(self) -> None:
        one_of("document role", self.role, DOCS)


@dataclass(frozen=True)
class Deal(Shape):
    id: str
    title: str
    customer: str
    vendor: str
    source_url: str
    documents: tuple[Document, ...]
    value: str | None = None  # the total the contract prints, like 87955.25. Open contracts print none
    salesforce_id: str | None = None
    not_read: str | None = None  # one sentence on published pages that were left out

    def document(self, role: str) -> Document:
        for doc in self.documents:
            if doc.role == role:
                return doc
        raise ShapeError(f"{self.id} has no {role}")

    def has(self, role: str) -> bool:
        return any(doc.role == role for doc in self.documents)


@dataclass(frozen=True)
class Answer(Shape):
    """What came back after a question was asked."""

    text: str
    by_role: str
    date: str
    where: str
    changes_contract: bool = False
    signed_on: str | None = None  # the day the amendment for it was signed


@dataclass(frozen=True)
class Decision(Shape):
    action: str
    by: str
    at: str
    note: str = ""
    changes: dict[str, object] = field(default_factory=dict)
    answer: Answer | None = None

    def __post_init__(self) -> None:
        one_of("action", self.action, ACTIONS)


@dataclass(frozen=True)
class Sent(Shape):
    key: str
    at: str
    id: str = ""  # Jira's own number, needed to find an item right after it was made
    mark: str = ""  # fingerprint of what was sent, so only real changes are sent again
    proof: str = ""  # fingerprint of the requirement and its launch test, as they were sent
    changed: str = ""  # when those two last changed after the task was there
    after: tuple[str, ...] = ()  # the tasks this one was linked to because they come first

    def is_new(self, proof: str) -> bool:
        """Whether what has to be proven is different from what was sent before."""
        return bool(self.proof) and self.proof != proof

    def holds(self, seen: Progress) -> bool:
        """Whether a task that is done in Jira was closed after its launch test last changed."""
        if not (seen.done and self.changed):
            return seen.done
        return bool(seen.done_at) and datetime.fromisoformat(seen.done_at) > datetime.fromisoformat(self.changed)


@dataclass(frozen=True)
class LogLine(Shape):
    """One line of the decision record. Lines are only ever added."""

    at: str
    by: str
    item: str
    action: str
    note: str = ""
    changes: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Decisions(Shape):
    """What the person decided, the dates they set, and what has gone to Jira."""

    events: dict[str, str] = field(default_factory=dict)
    items: dict[str, Decision] = field(default_factory=dict)
    sent: dict[str, Sent] = field(default_factory=dict)
    log: tuple[LogLine, ...] = ()

    def with_item(self, item_id: str, decision: Decision) -> Decisions:
        line = LogLine(decision.at, decision.by, item_id, decision.action, decision.note, decision.changes)
        return replace(self, items={**self.items, item_id: decision}, log=(*self.log, line))

    def without_item(self, item_id: str, by: str, at: str) -> Decisions:
        kept = {k: v for k, v in self.items.items() if k != item_id}
        return replace(self, items=kept, log=(*self.log, LogLine(at, by, item_id, "undo")))

    def with_event(self, event: str, date: str | None) -> Decisions:
        one_of("event", event, EVENTS)
        kept = {k: v for k, v in self.events.items() if k != event}
        return replace(self, events={**kept, event: date} if date else kept)

    def with_sent(self, item_id: str, sent: Sent) -> Decisions:
        return replace(self, sent={**self.sent, item_id: sent})


@dataclass(frozen=True)
class Progress(Shape):
    """How far one item has come in Jira."""

    done: bool = False
    started: bool = False
    done_by: str | None = None
    done_at: str | None = None


@dataclass(frozen=True)
class Board(Shape):
    """What Jira said the last time the tool looked, by item id."""

    at: str = ""
    site: str = ""
    items: dict[str, Progress] = field(default_factory=dict)
