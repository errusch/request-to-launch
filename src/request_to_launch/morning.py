"""The morning check and the launch record. Pure: the date and the state of the work are passed in."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from . import dates
from .models import Sent
from .plan import ASK_WORDS, PlanItem
from .wording import listed

MAX_LINES = 5
MOST_KEYS = 3  # with more tasks than this, a sentence names one key less and counts the rest
START_WITHIN = 5  # business days left when work should have started
ANSWER_WITHIN = 10  # business days left when an open question becomes a risk
ROLE_LIMIT = 40  # a longer role is a list of people, which the task itself shows
LATE, BLOCKED, NOT_STARTED = "late", "blocked", "not started"
AT_RISK, PLAN_SENT, LAUNCHED = "At risk", "Plan sent", "Launched"
BOTH_SIDES = (ASK_WORDS["customer"], ASK_WORDS["vendor"])
REVIEWER = "the person who approves the plan"
UNWRITTEN = "It is done in Jira. Its answer has to be written down on the approval page."


class Progress(Protocol):
    """What Jira knows about one item. It may also carry done_by and done_at."""

    done: bool
    started: bool


@dataclass(frozen=True)
class Task:
    """A plan item together with how far it has come in Jira."""

    item_id: str
    key: str  # empty until it has been sent to Jira
    kind: str  # requirement or question
    title: str
    owner: str
    owner_role: str | None
    due: str | None
    done: bool = False
    started: bool = False
    waits_for: tuple[str, ...] = ()
    comes_after: tuple[str, ...] = ()
    needs_amendment: bool = False  # an answer changes the contract, and no signature is written down yet
    undecided: tuple[str, ...] = ()  # titles of the questions it waits for that nobody has decided yet
    unwritten: bool = False  # a question closed in Jira whose answer nobody wrote down
    outdated: bool = False  # a requirement closed in Jira before its launch test changed
    before_work: bool = False  # a question that has to be settled before work starts
    done_by: str | None = None
    done_at: str | None = None


@dataclass(frozen=True)
class Line:
    """One thing somebody has to act on."""

    item_id: str
    key: str
    when: str
    what: str
    parties: tuple[str, ...]  # everybody who has to act
    action: str
    kind: str  # late, blocked or not started
    due: str

    @property
    def who(self) -> str:
        return listed(self.parties)

    def call(self) -> str:
        """Who has to act, and why."""
        return f"{self.who[:1].upper()}{self.who[1:]} must act. {self.action}"

    def text(self) -> str:
        return f"{self.when}: {self.what} ({self.key or 'not in Jira yet'}). {self.call()}"


@dataclass(frozen=True)
class Soonest:
    """The earliest date that is late or at risk, and everybody who has work due on it."""

    due: str
    who: str


@dataclass(frozen=True)
class Morning:
    """What needs attention today."""

    today: date
    lines: tuple[Line, ...]
    more: int
    undated: str  # a sentence about open work without a date, empty when there is nothing to say
    next_date: str | None  # first open date from today on
    next_title: str | None
    next_count: int  # open items due on that date
    status: str
    soonest: Soonest | None
    missing: tuple[str, ...]  # sentences about what nobody has decided or written down yet


@dataclass(frozen=True)
class RecordEntry:
    title: str
    passed: bool
    marked_by: str | None
    marked_at: str | None

    def text(self) -> str:
        if not self.passed:
            return f"Not passed: {_sentence(self.title)}"
        by = f" by {self.marked_by}" if self.marked_by else ""
        on = f" on {dates.words(_local_day(self.marked_at))}" if self.marked_at else ""
        return f"Passed: {_sentence(self.title)} Marked done in Jira{by}{on}."


@dataclass(frozen=True)
class LaunchRecord:
    """Which launch tests passed, and what is still open."""

    entries: tuple[RecordEntry, ...]
    passed: int
    open_questions: tuple[str, ...]
    ready: bool
    missing: tuple[str, ...] = ()  # sentences about what nobody has decided or written down yet

    def text(self) -> list[str]:
        """The verdict, then what stands in the way, then what passed."""
        verdict = "Ready to launch." if self.ready else "Not ready to launch."
        return [
            f"{self.passed} of {len(self.entries)} requirements passed. {verdict}",
            *self.missing,
            *(entry.text() for entry in self.entries if not entry.passed),
            *(f"Open question: {title}" for title in self.open_questions),
            *(entry.text() for entry in self.entries if entry.passed),
        ]


def _plain(title: str) -> str:
    return title.strip().rstrip(".")


def _sentence(text: str) -> str:
    """End with a period, unless the text already ends as a question."""
    plain = _plain(text)
    return plain if plain.endswith(("?", '?"')) else f"{plain}."


def _keys(tasks: Sequence[Task], most: int | None = None) -> str:
    """The key of each task, or its title in quotes while it has none. Above ``most`` the rest is only counted."""
    names = [task.key or f'"{_plain(task.title)}"' for task in tasks]
    if most and len(names) > most:
        names = [*names[:most - 1], f"{len(names) - most + 1} more"]
    return listed(names)


def _local_day(moment: str) -> date:
    """The date on this computer at that moment. Times from Jira are in UTC."""
    return datetime.fromisoformat(moment).astimezone().date()


def counted(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def tasks_from(items: Iterable[PlanItem], sent: Mapping[str, Sent], states: Mapping[str, Progress]) -> tuple[Task, ...]:
    """Join the plan with the Jira keys and the state of each Jira item."""
    return tuple(_task(item, sent.get(item.id), states) for item in items)


def _task(item: PlanItem, sent: Sent | None, states: Mapping[str, Progress]) -> Task:
    """A question is only done once its answer is written down, and a requirement once its present test has passed."""
    state = states.get(sent.key) if sent else None
    closed = bool(state and state.done)
    passed = closed and item.kind == "requirement" and sent.holds(state)
    return Task(
        item_id=item.id, key=sent.key if sent else "", kind=item.kind, title=item.title,
        owner=item.owner, owner_role=item.owner_role,
        due=item.due, waits_for=item.waits_for, comes_after=item.comes_after,
        needs_amendment=item.unsigned, undecided=item.undecided, unwritten=closed and item.state == "open",
        outdated=closed and item.kind == "requirement" and not passed, done=item.state == "answered" or passed,
        started=bool(state and state.started), before_work=item.before_work,
        done_by=getattr(state, "done_by", None), done_at=getattr(state, "done_at", None),
    )


def _parties(task: Task) -> tuple[str, ...]:
    """Who has to act on a task: the side, with one role behind it. Never a person's name."""
    if task.owner == "both":
        return BOTH_SIDES
    role = (task.owner_role or "").strip().removeprefix("the ").removeprefix("The ")
    side = ASK_WORDS[task.owner]
    return (f"{side} ({role})" if role and len(role) <= ROLE_LIMIT else side,)


def _who(task: Task, waiting: tuple[Task, ...]) -> tuple[str, ...]:
    """Everybody who has to act first. A decision is up to one person, and an amendment takes both sides."""
    if task.unwritten:
        return (REVIEWER,)
    asked = [party for question in waiting for party in _parties(question)]
    decides, signs = [REVIEWER] if task.undecided else [], BOTH_SIDES if task.needs_amendment else ()
    return tuple(dict.fromkeys([*asked, *decides, *signs])) or _parties(task)


def _when(due: date, today: date) -> str:
    day = f"{due:%a %b} {due.day}"
    left = dates.business_days_between(today, due)
    if due == today:
        return f"{day}, due today"
    if due < today:
        return f"{day}, {counted(-left, 'business day')} late" if left else f"{day}, late by less than 1 business day"
    return f"{day}, {counted(left, 'business day')} left" if left else f"{day}, no business days left after today"


def _risk(task: Task, waiting: tuple[Task, ...], today: date) -> str | None:
    if not task.due:
        return None
    due = dates.parse(task.due)
    left = dates.business_days_between(today, due)
    if due < today:
        return LATE
    if (waiting or task.undecided or task.needs_amendment) and left <= ANSWER_WITHIN:
        return BLOCKED
    return NOT_STARTED if not task.started and left <= START_WITHIN else None


def _waits(task: Task, waiting: tuple[Task, ...]) -> str:
    """The answers, decisions and signatures that hold the work back. Empty when nothing does."""
    said = []
    if waiting:
        said = [f"It waits for {'an answer' if len(waiting) == 1 else 'answers'} to {_keys(waiting)}"]
    if len(task.undecided) == 1:
        said = [*said, f"It waits for a decision on: {task.undecided[0]}"]
    elif task.undecided:
        first, *others = [f'"{_plain(title)}"' for title in task.undecided]
        rest = others[0] if len(others) == 1 else f"{len(others)} more questions"
        said = [*said, f"It waits for decisions on {first} and {rest}"]
    if task.needs_amendment:
        said = [*said, "It waits for a signed amendment to the contract"]
    return " ".join(map(_sentence, said))


def _action(task: Task, waiting: tuple[Task, ...], before: tuple[Task, ...], blocks: int) -> str:
    if waits := _waits(task, waiting):
        return waits
    if task.kind == "question":
        need = UNWRITTEN if task.unwritten else "An answer is needed."
        return need + (f" It blocks {counted(blocks, 'requirement')}." if blocks else "")
    if task.outdated:
        return "It was marked done before its launch test changed. The test has to pass again."
    after = f" It comes after {_keys(before)}, which {'is' if len(before) == 1 else 'are'} not finished." if before else ""
    return ("Started but not finished." if task.started else "Not started yet.") + after


def _line(task: Task, waiting: tuple[Task, ...], before: tuple[Task, ...], blocks: int, kind: str, today: date) -> Line:
    return Line(
        item_id=task.item_id, key=task.key, when=_when(dates.parse(task.due), today), what=_plain(task.title),
        parties=_who(task, waiting), action=_action(task, waiting, before, blocks), kind=kind, due=task.due)


def _at_risk(still_open: Sequence[Task], today: date) -> list[Line]:
    """A line for everything late or at risk. Late ones first and what is due today next. Then what has to be settled
    before work starts, then the most blocking, then the earliest date."""
    blocks = {task.item_id: sum(task.item_id in row.waits_for for row in still_open) for task in still_open}
    lines, day = [], today.isoformat()

    def need(task: Task) -> tuple[bool, bool, bool, int, str, str]:
        due = task.due or ""
        return due >= day, due > day, not task.before_work, -blocks[task.item_id], due, task.item_id

    for task in sorted(still_open, key=need):
        waiting = tuple(q for q in still_open if q.item_id in task.waits_for)
        before = tuple(r for r in still_open if r.item_id in task.comes_after)
        if kind := _risk(task, waiting, today):
            lines = [*lines, _line(task, waiting, before, blocks[task.item_id], kind, today)]
    return lines


def _shown(lines: Sequence[Line]) -> tuple[Line, ...]:
    """The first five. The earliest date is always one of them, because that is the one the deal shows."""
    kept, first = lines[:MAX_LINES], min(lines, key=lambda line: line.due, default=None)
    return tuple(kept if first is None or first in kept else [*kept[:-1], first])


def _soonest(lines: Sequence[Line]) -> Soonest | None:
    """One party keeps its role. Several are named without, so each stands there once."""
    if not lines:
        return None
    due = min(line.due for line in lines)
    parties = list(dict.fromkeys(party for line in lines if line.due == due for party in line.parties))
    if len(parties) > 1:
        parties = list(dict.fromkeys(party.partition(" (")[0] for party in parties))
    return Soonest(due, listed(parties))


def _missing(tasks: Sequence[Task], undecided: Iterable[str]) -> tuple[str, ...]:
    """What still has to happen on the approval page before anything can launch, in sentences."""
    page, said = "written down on the approval page.", [*undecided]
    if unwritten := [task for task in tasks if task.unwritten]:
        ending = "is done in Jira, but its answer is" if len(unwritten) == 1 else "are done in Jira, but their answers are"
        said = [*said, f"{_keys(unwritten, MOST_KEYS)} {ending} not {page}"]
    if outdated := [task for task in tasks if task.outdated]:
        ending = ("is done in Jira, but its launch test changed after that. It has" if len(outdated) == 1 else
                  "are done in Jira, but their launch tests changed after that. They have")
        said = [*said, f"{_keys(outdated, MOST_KEYS)} {ending} to pass again."]
    if unsigned := [task for task in tasks if task.kind == "question" and task.needs_amendment]:
        answer, change, day = ("answer", "changes", "date is") if len(unsigned) == 1 else ("answers", "change", "dates are")
        said = [*said, f"The {answer} to {_keys(unsigned, MOST_KEYS)} {change} the contract, but no signing {day} {page}"]
    return tuple(said)


def _undated(still_open: Sequence[Task], work_started: bool) -> str:
    """Before work starts, a missing date is only worth a word when not one open item has a date."""
    rows = [task for task in still_open if task.kind == "requirement" and not task.due]
    if rows and not any(task.due for task in still_open):
        count = len(still_open)
        said = "The only open item has no date." if count == 1 else f"None of the {count} open items has a date."
        return f"{said} Set the plan dates on the approval page."
    if rows and work_started:
        return f"{counted(len(rows), 'requirement')} {'has' if len(rows) == 1 else 'have'} no date yet."
    return ""


def _status(tasks: Sequence[Task], lines: Sequence[Line], missing: tuple[str, ...]) -> str:
    if any(task.kind == "requirement" for task in tasks) and not missing and all(task.done for task in tasks):
        return LAUNCHED
    return AT_RISK if lines else PLAN_SENT


def check(tasks: Iterable[Task], today: date, *, work_started: bool, undecided: Iterable[str] = ()) -> Morning:
    """Find what is late or at risk today, the most blocking first, then the earliest date.

    ``undecided`` says in sentences what nobody has decided yet, because that is not among the tasks.
    """
    tasks = sorted(tasks, key=lambda task: task.item_id)
    missing = _missing(tasks, undecided)
    still_open = [task for task in tasks if not task.done]
    lines = _at_risk(still_open, today)
    ahead = [task for task in still_open if task.due and dates.parse(task.due) >= today]
    following = min(ahead, key=lambda task: task.due, default=None)
    return Morning(
        today=today, lines=_shown(lines), more=max(0, len(lines) - MAX_LINES),
        undated=_undated(still_open, work_started),
        next_date=following.due if following else None, next_title=_plain(following.title) if following else None,
        next_count=sum(task.due == following.due for task in ahead) if following else 0,
        status=_status(tasks, lines, missing), soonest=_soonest(lines), missing=missing,
    )


def _quiet(morning: Morning) -> str:
    """One line for a day on which nothing is late or at risk."""
    if morning.status == LAUNCHED:
        return "Every requirement in the plan passed, and no question is open."
    calm = "Nothing is late or at risk."
    if morning.next_date is None:
        return f"{calm} No open item has a date coming up."
    day, several = dates.parse(morning.next_date), morning.next_count > 1
    if day == morning.today:
        due = f"{morning.next_count} items are due today." if several else f"Due today: {_sentence(morning.next_title)}"
        return f"{calm} {due}"
    ending = f", with {morning.next_count} items due." if several else f": {_sentence(morning.next_title)}"
    return f"{calm} The next date is {day:%A}, {dates.words(day)}{ending}"


def heading(morning: Morning, deal_title: str) -> str:
    return f"Morning check for {deal_title}, {morning.today:%A}, {dates.words(morning.today)}"


def closing(morning: Morning) -> list[str]:
    """What follows the lines: a quiet day, what did not fit, and what is still missing.

    A day only counts as quiet when some open item has a date, because nothing else can be late.
    """
    is_quiet = not morning.lines and (morning.next_date or not morning.undated)
    return [*([_quiet(morning)] if is_quiet else []), *([f"and {morning.more} more"] if morning.more else []),
            *([morning.undated] if morning.undated else []), *morning.missing]


def note(morning: Morning, deal_title: str) -> list[str]:
    """The morning note, one line per entry."""
    return [heading(morning, deal_title), *(line.text() for line in morning.lines), *closing(morning)]


def out_of_order(tasks: Iterable[Task]) -> list[str]:
    """One line for each open task that is due before something it comes after."""
    dated = {task.item_id: task for task in tasks if task.due and not task.done}

    def said(task: Task) -> tuple[str, str]:
        return f'"{task.item_id} {_plain(task.title)}"', dates.words(dates.parse(task.due))

    lines = []
    for task in dated.values():
        later = [dated[name] for name in task.comes_after if name in dated and dated[name].due > task.due]
        if later:
            (name, day), (other, last) = said(task), said(max(later, key=lambda first: first.due))
            lines = [*lines, f"{name} is due {day}, but it comes after {other}, which is due {last}."]
    return lines


def launch_record(tasks: Iterable[Task], undecided: Iterable[str] = ()) -> LaunchRecord:
    """What passed, who marked it done in Jira and when, and what is still open or not decided."""
    ordered = sorted(tasks, key=lambda task: task.item_id)
    missing = _missing(ordered, undecided)
    entries = tuple(
        RecordEntry(task.title, task.done, task.done_by if task.done else None, task.done_at if task.done else None)
        for task in ordered if task.kind == "requirement")
    questions = tuple(task.title for task in ordered if task.kind == "question" and not task.done)
    passed = sum(entry.passed for entry in entries)
    return LaunchRecord(
        entries=entries, passed=passed, open_questions=questions, missing=missing,
        ready=bool(entries) and passed == len(entries) and not questions and not missing)
