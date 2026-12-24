"""The parts of a launch record that no single requirement holds.

Why the project began, how the work is done before and after, how the system is set up, and the switch to the new system.

A record may leave out any of them. The document that would show it is then left out as well.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .models import Shape


@dataclass(frozen=True)
class Goal(Shape):
    """A goal of the project, how it is measured and the result."""

    text: str
    measure: str
    result: str


@dataclass(frozen=True)
class Routine(Shape):
    """A message about the project that goes out at a set time, once or regularly."""

    when: str
    to: str
    what: str


@dataclass(frozen=True)
class Start(Shape):
    """Why the customer needs the project, and what belongs to it."""

    why: tuple[str, ...]
    goals: tuple[Goal, ...]
    inside: tuple[str, ...]
    outside: tuple[str, ...]
    news: tuple[Routine, ...] = ()


@dataclass(frozen=True)
class Act(Shape):
    """One step of a process. The days count the waiting too, and none means the same day."""

    who: str
    text: str
    days: int = 0


@dataclass(frozen=True)
class Follow(Shape):
    """What the interviews showed, the requirements it leads to, and how the system answers it."""

    heard: str
    rows: tuple[str, ...]
    built: str


@dataclass(frozen=True)
class Settled(Shape):
    """A point on which people wanted different things, and who decided it."""

    point: str
    wanted: str
    decided: str
    by: str
    on: str


@dataclass(frozen=True)
class Process(Shape):
    """One process of the customer, as it was and as it is with the new system."""

    name: str
    lead: str  # why this one, and how the days were counted
    before: tuple[Act, ...]
    after: tuple[Act, ...]
    follows: tuple[Follow, ...]
    result: str  # what was measured once the system was live
    settled: tuple[Settled, ...] = ()


@dataclass(frozen=True)
class Kind(Shape):
    """A type of document: who files it, the details it needs, and how long it is kept."""

    name: str
    department: str
    details: str
    kept: str


@dataclass(frozen=True)
class Right(Shape):
    """What one group of users may do. ``may`` follows the order of the columns in the design."""

    group: str
    people: str
    may: tuple[str, ...]


@dataclass(frozen=True)
class Flow(Shape):
    """A workflow of the new system, from what starts it to where it ends."""

    name: str
    starts: str
    route: str
    ends: str


@dataclass(frozen=True)
class Setting(Shape):
    """How the system is set up for one topic, like backups, and the requirements that ask for it."""

    topic: str
    text: str
    rows: tuple[str, ...]


@dataclass(frozen=True)
class Design(Shape):
    """How the system is set up: folders, document types, rights and workflows."""

    lead: str
    rows: tuple[str, ...]  # the requirements it answers
    folders: tuple[str, ...]
    kinds: tuple[Kind, ...]
    kinds_lead: str
    areas: tuple[str, ...]  # the columns of the table of rights
    rights: tuple[Right, ...]
    flows: tuple[Flow, ...]
    forms: tuple[str, ...] = ()
    safety: tuple[Setting, ...] = ()  # sign-in, connections, storage and backups


@dataclass(frozen=True)
class Slot(Shape):
    """One step of the switch, with the day and time it was planned for and how it went."""

    on: str
    at: str
    who: str
    text: str
    result: str


@dataclass(frozen=True)
class Late(Shape):
    """Files of one department that were filed in the old system after the count for the big move."""

    department: str
    files: int
    arrived: int


@dataclass(frozen=True)
class WayBack(Shape):
    """A reason to return to the old system, and until when that is possible."""

    until: str
    sign: str
    then: str


@dataclass(frozen=True)
class Session(Shape):
    """One training session: who it was for and how many of them came."""

    on: str
    group: str
    invited: int
    came: int
    topic: str


@dataclass(frozen=True)
class News(Shape):
    """What people were told, and when."""

    on: str
    to: str
    by: str
    text: str


@dataclass(frozen=True)
class Cutover(Shape):
    """The switch from the old system to the new one."""

    lead: str
    rows: tuple[str, ...]  # the requirements it answers
    counted: str  # the day the files for the big move were counted
    frozen: str  # the day the old system stopped taking files
    late: tuple[Late, ...]
    sample: int  # how many of the late files were opened and compared
    wrong: int
    slots: tuple[Slot, ...]
    way_back: tuple[WayBack, ...]
    decides: str
    sessions: tuple[Session, ...] = ()
    news: tuple[News, ...] = ()
    help: str = ""  # who answers questions once the system is live

    def names(self) -> Iterable[str]:
        """Every role that has a part in the switch."""
        yield from (slot.who for slot in self.slots)
        yield from (news.by for news in self.news)
        yield self.decides
