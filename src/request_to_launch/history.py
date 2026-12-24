"""What happened in a launch, day by day, next to what was planned.

Every report is worked out from it, so a number is the same on each page. People are written down as roles, never by name.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from .checks import money
from .groundwork import Cutover, Design, Process, Start
from .models import Shape, ShapeError, one_of

FILE = "history.json"
SIDES = ("customer", "vendor")
STEPS = ("kickoff", "work_start", "testing", "go_live", "closed")
ASIDE = ("not_needed", "later")  # why a requirement could be signed off without one of its checks
WEIGHTS = ("high", "medium", "low")
CHOICES = ("approved", "after_launch")
STATES = ("on_plan", "at_risk", "late", "live", "closed")


def amounts(*values: str | None) -> None:
    """An amount that can't be read would only show up as a wrong sum much later."""
    for value in values:
        if value is not None and money(value) is None:
            raise ShapeError(f"{value!r} is not an amount like 1234.56")


@dataclass(frozen=True)
class Role(Shape):
    """Somebody with a part in the launch."""

    id: str
    side: str
    name: str
    duty: str
    said: str | None = None  # the role in the middle of a sentence, like "the city project manager"

    def __post_init__(self) -> None:
        one_of("side", self.side, SIDES)


@dataclass(frozen=True)
class Move(Shape):
    """A date that was changed: the day somebody decided it, the new date and why."""

    on: str
    to: str
    reason: str


@dataclass(frozen=True)
class Step(Shape):
    """One of the big dates, as first planned, as moved, and as it turned out."""

    id: str
    planned: str
    done: str | None = None
    moves: tuple[Move, ...] = ()

    def __post_init__(self) -> None:
        one_of("step", self.id, STEPS)


@dataclass(frozen=True)
class Reply(Shape):
    """What came back on one question, and what it changed."""

    id: str
    asked: str
    answered: str
    by: str
    text: str
    effect: str = ""


@dataclass(frozen=True)
class Run(Shape):
    """A day on which checks of a requirement were run. Without a list it was every one of them."""

    on: str
    by: str
    checks: tuple[str, ...] = ()
    failed: tuple[str, ...] = ()


@dataclass(frozen=True)
class Job(Shape):
    """The work on one requirement: who owned it, when it was due and each time it was tested."""

    id: str
    owner: str
    accepts: str
    start: str
    due: str
    began: str
    runs: tuple[Run, ...]
    moves: tuple[Move, ...] = ()
    note: str | None = None  # what a reader needs to know about the signature


@dataclass(frozen=True)
class Aside(Shape):
    """A check that did not hold up its requirement: nobody needed it, or it can only be run later."""

    check: str
    kind: str
    reason: str
    passed: str | None = None  # the day a later check was run and passed

    def __post_init__(self) -> None:
        one_of("reason to set a check aside", self.kind, ASIDE)


@dataclass(frozen=True)
class Defect(Shape):
    """Why a check failed and what fixed it. The days come from the test runs."""

    id: str
    check: str
    weight: str
    seen: str
    cause: str
    fix: str
    owner: str
    again: str = ""  # why a second test failed too

    def __post_init__(self) -> None:
        one_of("weight", self.weight, WEIGHTS)


@dataclass(frozen=True)
class Change(Shape):
    """A request made after the contract was signed."""

    id: str
    asked: str
    by: str
    text: str
    choice: str
    decided: str
    decided_by: str
    reason: str
    amount: str | None = None  # what the signed amendment adds to the price
    signed_in: str = ""

    def __post_init__(self) -> None:
        one_of("choice", self.choice, CHOICES)
        amounts(self.amount)


@dataclass(frozen=True)
class Charge(Shape):
    what: str
    count: str
    price: str
    unit: str = ""  # what is counted, like hours. Empty for something with one price

    def __post_init__(self) -> None:
        amounts(self.count, self.price)

    @property
    def total(self) -> Decimal:
        return money(self.count) * money(self.price)


@dataclass(frozen=True)
class Invoice(Shape):
    on: str
    paid: str
    charges: tuple[Charge, ...]

    @property
    def total(self) -> Decimal:
        return sum((charge.total for charge in self.charges), Decimal(0))


@dataclass(frozen=True)
class Load(Shape):
    """The records of one department: how many there were and how many arrived in each load."""

    department: str
    files: int
    gigabytes: int
    older: int  # files that had already been moved once before
    first: int
    second: int
    sample: int
    wrong_first: int
    wrong_second: int


@dataclass(frozen=True)
class Field(Shape):
    """One detail that is kept about each record, and where it came from in the old system."""

    name: str
    source: str
    rule: str


@dataclass(frozen=True)
class Stage(Shape):
    """One part of the data move, from its first day to its last."""

    start: str
    end: str
    what: str
    result: str


@dataclass(frozen=True)
class Way(Shape):
    """One way to go on after the first check has failed, and what it would mean."""

    what: str
    means: str
    taken: bool = False


@dataclass(frozen=True)
class DataMove(Shape):
    began: str
    first_check: str
    second_check: str
    most_wrong: int  # how many records of the sample may be wrong
    loads: tuple[Load, ...]
    source: str = "the old system"
    earlier: str = "an older system"  # where the older files had been before that
    scope: str = ""  # what moves and what stays, in a few sentences
    paid_by: str = ""  # the change that paid for loading records again
    fields: tuple[Field, ...] = ()
    stages: tuple[Stage, ...] = ()
    left: tuple[str, ...] = ()  # what is not finished with the last check
    ways: tuple[Way, ...] = ()  # what could be done after the first check


@dataclass(frozen=True)
class Miss(Shape):
    """A function that did not work for one group of test users the first time."""

    group: str
    function: str
    defect: str


@dataclass(frozen=True)
class CaseStep(Shape):
    """One step of a test case: what the test user does, and what should happen."""

    function: str
    does: str
    expects: str


@dataclass(frozen=True)
class Case(Shape):
    """One test case of the final test in full, the way one group ran it."""

    group: str
    about: str  # the document it was run with
    steps: tuple[CaseStep, ...]


@dataclass(frozen=True)
class Acceptance(Shape):
    """The final test by the people who will use the system: every group tries every function."""

    row: str
    on: str
    again: str
    live: str  # the day each group went through all functions once more in the live system
    functions: tuple[str, ...]
    groups: tuple[str, ...]
    misses: tuple[Miss, ...] = ()
    ready: str = ""  # how the test users got ready, in one sentence
    case: Case | None = None


@dataclass(frozen=True)
class Risk(Shape):
    text: str
    plan: str  # what was done to keep it from happening
    owner: str
    outcome: str


@dataclass(frozen=True)
class Need(Shape):
    """A decision somebody has to take."""

    who: str
    text: str
    by: str


@dataclass(frozen=True)
class Week(Shape):
    """The note that went out at the end of a week."""

    ends: str
    state: str
    headline: str
    detail: str
    needs: tuple[Need, ...] = ()
    calls: int | None = None  # questions to support, once the system is live

    def __post_init__(self) -> None:
        one_of("state", self.state, STATES)


@dataclass(frozen=True)
class Condition(Shape):
    text: str
    proof: str


@dataclass(frozen=True)
class Go(Shape):
    """The decision to go live and what it rested on."""

    on: str
    by: str
    conditions: tuple[Condition, ...]
    still_open: tuple[str, ...] = ()  # requirements that can only pass in the live system


@dataclass(frozen=True)
class CarryOn(Shape):
    """Work that goes on after the project is closed."""

    text: str
    owner: str
    due: str


@dataclass(frozen=True)
class Lesson(Shape):
    """What happened, and what the next project should do about it."""

    happened: str
    next_time: str


@dataclass(frozen=True)
class Moment(Shape):
    """A day the picture of the launch points at, on the bar of one requirement."""

    on: str
    row: str
    text: str


@dataclass(frozen=True)
class History(Shape):
    about: str  # what this launch is and what it is based on, in one sentence. Every report shows it
    summary: str  # what happened, for somebody who reads nothing else
    roles: tuple[Role, ...]
    steps: tuple[Step, ...]
    replies: tuple[Reply, ...]
    jobs: tuple[Job, ...]
    weeks: tuple[Week, ...]
    go: Go
    aside: tuple[Aside, ...] = ()
    defects: tuple[Defect, ...] = ()
    changes: tuple[Change, ...] = ()
    budget: str | None = None  # what the first year was planned to cost before the contract was signed
    budget_from: str = "the budget"  # where that number stands
    price: str | None = None  # what the contract and the options that were bought cost in the first year
    invoices: tuple[Invoice, ...] = ()
    data_move: DataMove | None = None
    carry_on: tuple[CarryOn, ...] = ()
    lessons: tuple[Lesson, ...] = ()
    risks: tuple[Risk, ...] = ()
    acceptance: Acceptance | None = None
    moments: tuple[Moment, ...] = ()
    start: Start | None = None
    process: Process | None = None
    design: Design | None = None
    cutover: Cutover | None = None
    label: str | None = None  # the same in a few words, for the title line of the status page

    def __post_init__(self) -> None:
        amounts(self.budget, self.price)

    def names(self) -> Iterable[str]:
        """Every role that is mentioned anywhere."""
        yield from (name for job in self.jobs for name in (job.owner, job.accepts, *(run.by for run in job.runs)))
        yield from (reply.by for reply in self.replies)
        yield from (defect.owner for defect in self.defects)
        yield from (name for change in self.changes for name in (change.by, change.decided_by))
        yield from (need.who for week in self.weeks for need in week.needs)
        yield from (item.owner for item in (*self.carry_on, *self.risks))
        yield from (one.by for one in self.process.settled) if self.process else ()
        yield from self.cutover.names() if self.cutover else ()
        yield self.go.by
