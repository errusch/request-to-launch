"""Turns a due rule into a calendar date and says where that date came from."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache

from .models import Due

EVENT_WORDS = {
    "contract_start": "the contract starts",
    "kickoff": "kickoff",
    "work_start": "work starts",
    "testing": "testing starts",
    "go_live": "go-live",
    "final_acceptance": "final acceptance",
    "other": "an event the contract names",
}
PLAN_ORDER = ("kickoff", "work_start", "testing", "go_live")  # set by the reviewer, not by the contract
PLAN_NAMES = {"kickoff": "Kickoff", "work_start": "Work starts", "testing": "Testing starts", "go_live": "Go-live"}
DOC_WORDS = {"request": "customer's request", "proposal": "vendor's proposal", "contract": "contract",
             "background": "background document"}
NO_DATE = "The documents give no date"
MONDAY, THURSDAY, SATURDAY, SUNDAY = 0, 3, 5, 6


class DateError(ValueError):
    """A date is not written as YYYY-MM-DD."""


@dataclass(frozen=True)
class Resolved:
    date: date | None
    origin: str  # stated, calculated, planned, waiting (the event has no date yet) or none
    reason: str


def parse(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError) as error:
        raise DateError(f"{text!r} is not a date like 2027-01-31") from error


def words(day: date) -> str:
    """A date as people write it, like January 15, 2027."""
    return f"{day:%B} {day.day}, {day.year}"


def _weekday(year: int, month: int, weekday: int, nth: int) -> date:
    """The nth such weekday of a month. Number 0 is the last one of the month before."""
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (nth - 1))


def _observed(day: date) -> date:
    """A holiday on a Saturday is taken on Friday, one on a Sunday is taken on Monday."""
    return day + timedelta(days={SATURDAY: -1, SUNDAY: 1}.get(day.weekday(), 0))


@cache
def holidays(year: int) -> frozenset[date]:
    """The US federal holidays. The next New Year's Day is among them, because it can be taken on December 31."""
    fixed = (date(year, 1, 1), date(year, 6, 19), date(year, 7, 4), date(year, 11, 11), date(year, 12, 25),
             date(year + 1, 1, 1))
    return frozenset((
        *map(_observed, fixed),
        _weekday(year, 1, MONDAY, 3),  # Martin Luther King Jr.
        _weekday(year, 2, MONDAY, 3),  # Washington's Birthday
        _weekday(year, 6, MONDAY, 0),  # Memorial Day, the last Monday of May
        _weekday(year, 9, MONDAY, 1),  # Labor Day
        _weekday(year, 10, MONDAY, 2),  # Columbus Day
        _weekday(year, 11, THURSDAY, 4),  # Thanksgiving
    ))


def is_business_day(day: date) -> bool:
    return day.weekday() < SATURDAY and day not in holidays(day.year)


def add_days(start: date, count: int, business: bool) -> date:
    if not business:
        return start + timedelta(days=count)
    step = timedelta(days=1 if count > 0 else -1)
    day, left = start, abs(count)
    while left:
        day += step
        left -= is_business_day(day)
    return day


def business_days_between(start: date, end: date) -> int:
    """Working days after `start` up to and including `end`. Negative when `end` is earlier."""
    if end < start:
        return -business_days_between(end, start)
    return sum(is_business_day(start + timedelta(days=n)) for n in range(1, (end - start).days + 1))


def _offset_words(due: Due) -> str:
    event = EVENT_WORDS[due.event or "other"]
    if not due.days:
        return f"The day of {event}" if due.event in ("kickoff", "go_live", "final_acceptance") else f"The day {event}"
    unit = "business day" if due.business_days else "day"
    count = abs(due.days)
    return f"{count} {unit}{'' if count == 1 else 's'} {'after' if due.days > 0 else 'before'} {event}"


def _from_stage(ready_by: str | None, events: Mapping[str, str], why: str) -> Resolved | None:
    """A date out of our own plan, for work the documents give no date for."""
    if not ready_by or not events.get(ready_by):
        return None
    return Resolved(parse(events[ready_by]), "planned", f"Our plan, before {EVENT_WORDS[ready_by]}. {why}")


def _from_event(due: Due, events: Mapping[str, str], ready_by: str | None) -> Resolved:
    """A date counted from an event. When the event is one of our own plan dates, so is the result.

    "Before" an event is only a limit, so an earlier stage of our plan counts first. A rule without a source was set
    on the approval page and counts as it is.
    """
    day, words = add_days(parse(events[due.event]), due.days or 0, due.business_days), _offset_words(due)
    if due.source and (due.days or 0) <= 0:
        limit = words if due.days else EVENT_WORDS[due.event]
        ours = _from_stage(ready_by, events, f"The documents allow time until {limit}")
        if ours and ours.date < day:
            return ours
    if due.event in PLAN_ORDER:
        return Resolved(day, "planned", f"{words}. Counted from our plan date")
    return Resolved(day, "calculated", words)


def resolve(due: Due, events: Mapping[str, str], ready_by: str | None = None) -> Resolved:
    if due.kind == "stated" and due.date:
        paper = DOC_WORDS[due.source.doc] if due.source else "documents"
        return Resolved(parse(due.date), "stated", f"Written in the {paper}")
    if due.kind == "planned" and due.date:
        return Resolved(parse(due.date), "planned", "Our plan date, set on the approval page")
    if due.kind == "from_event":
        if events.get(due.event or ""):
            return _from_event(due, events, ready_by)
        # a rule without a source was set on the approval page, so it waits for its own plan date
        ours = _from_stage(ready_by, events, "The documents tie it to an event with no date") if due.source else None
        return ours or Resolved(None, "waiting", f"{_offset_words(due)}. That date is not set yet")
    return _from_stage(ready_by, events, NO_DATE) or Resolved(None, "none", NO_DATE)
