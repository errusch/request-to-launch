"""The sentences the approval page builds from the findings: how a line came through, when it is due, who buys what."""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from datetime import date

from . import dates
from .checks import money
from .models import Deal, Due, Line, Requirement

STOPS = {"asked": "request", "promised": "proposal", "signed": "contract"}
OUTSIDE = {"promised_only": "promised", "asked_only": "asked"}  # lines that are not on the contract's own pages
THROUGH = "Same in all documents"
DISAGREE = "Pages disagree"
NO_PAGE = "No page found for it"
NEW = "New in the contract"
KINDS = {  # one line, then several. What needs a careful look comes first
    "changed": ("changed", "changed"),
    "outside": ("is not in the contract itself", "are not in the contract itself"),
    "new_in_contract": (f"is {NEW.lower()}", f"are {NEW.lower()}"),
    "older": ("is in a document attached to the contract", "are in a document attached to the contract"),
    "signed": ("is in the contract", "are in the contract"),
    "through": ("is the same in all documents", "are the same in all documents"),
}
NO_DATE = re.compile(r"^(no date given|not stated)[^.;]*[.;]?\s*", re.IGNORECASE)
SIGNED = {
    "signed": "Both sides have signed.",
    "unsigned": "This copy is not signed by both sides.",
    "unclear": "This copy does not show that both sides signed.",
}
LINE_NUMBERS = re.compile(r"\bR\d+\b(?:(?:,| and| to) R\d+\b)*")
PLAN_DAYS = {
    "kickoff": "kickoff", "work_start": "the start of work", "testing": "the start of testing", "go_live": "go-live"}


def dollars(amount: str) -> str:
    return f"${money(amount):,.2f}"


def listed(names: Sequence[str]) -> str:
    """One, two or more names as they read in a sentence."""
    return " and ".join(part for part in (", ".join(names[:-1]), names[-1]) if part)


def _one_by_one(numbers: str) -> list[str]:
    """Every number that is meant. "R05 to R08" also means the two in between."""
    names: list[str] = []
    for to, digits in re.findall(r"( to )?R(\d+)", numbers):
        first = int(names[-1][1:]) + 1 if to else int(digits)
        names = [*names, *(f"R{number:0{len(digits)}}" for number in range(first, int(digits) + 1))]
    return names


def with_final_numbers(text: str, places: Mapping[str, str]) -> str:
    """Claude explains with the numbers of its first list. A reader only knows where those lines ended up."""
    def final(found: re.Match[str]) -> str:
        names = _one_by_one(found[0])
        if not any(name in places for name in names):
            return found[0]
        return listed(list(dict.fromkeys(places.get(name, name) for name in names)))

    return LINE_NUMBERS.sub(final, text)


def about(deal: Deal, rules: Mapping[str, object]) -> str:
    """Who buys from whom, for how much, and who has signed. What is not known is left out."""
    price = f" for {dollars(deal.value)}" if deal.value else ""
    signed = SIGNED.get(rules.get("copy_status", {}).get("status"), "")
    return f"{deal.customer} buys from {deal.vendor}{price}. {signed}".strip()


# How a line came through


def pages_of(record: Requirement | Line) -> set[tuple[str, int]]:
    return {(source.doc, source.page) for side in STOPS for source in getattr(record, side)}


def of_line(line: Line, stops: Collection[str]) -> str:
    """Which documents hold a line, in a few words. ``stops`` has one entry for each document of the deal."""
    papers = [STOPS[stop] for stop in stops if getattr(line, stop)]
    if not papers:
        return NO_PAGE
    if line.trail == "contradicts":
        return "This page disagrees with itself" if len(pages_of(line)) == 1 else DISAGREE
    if line.trail in OUTSIDE:
        return f"In the {' and the '.join(papers)}, not in the contract itself"
    if line.trail == "changed":
        return "Terms changed"
    if line.origin:
        return "In a document attached to the contract"
    if line.trail == "new_in_contract" and list(stops) != ["signed"]:
        return NEW  # with nothing but a contract there is nothing it could be new to
    return THROUGH if len(papers) == len(stops) > 1 else f"In the {' and the '.join(papers)}"


def _kind(line: Line, name: str) -> str:
    if line.origin:
        return "older"
    if line.trail == "new_in_contract" and name != NEW:
        return "signed"
    return "outside" if line.trail in OUTSIDE else "through" if name == THROUGH else line.trail


def _count(kind: str, count: int, total: int) -> str:
    if kind == "outside" and count == total:
        return f"None of the {total} lines is in the contract itself"
    return f"{count} of {total} lines {KINDS[kind][count > 1]}"


def of_lines(lines: Sequence[Line], stops: Collection[str], disagrees: bool = False) -> list[str]:
    """How a requirement came through: what its lines say, one part for each kind, what needs a look first."""
    names, total = [of_line(line, stops) for line in lines], len(lines)
    broken = sum(line.trail == "contradicts" for line in lines)
    if disagrees and broken != total:
        return [f"{DISAGREE} on {broken} of {total} lines" if broken else DISAGREE]
    if len(set(names)) == 1:
        return [names[0]]
    kinds = [_kind(line, name) for line, name in zip(lines, names, strict=True)]
    counts = {kind: kinds.count(kind) for kind in KINDS}
    if counts["through"] * 2 <= total:
        counts = {kind: count for kind, count in counts.items() if kind != "through"}
    found = [(kind, count) for kind, count in counts.items() if count]
    if not found:
        return ["In the contract, nothing changed"]
    (first, some), *rest = found
    return [_count(first, some, total), *(f"{count} {KINDS[kind][count > 1]}" for kind, count in rest)]


# When it is due


def short(day: date) -> str:
    return f"{day:%b} {day.day}, {day.year}"


def _plain(text: str) -> str:
    return re.sub(r"\W+", " ", text).strip().lower()


def _timing(due: Due) -> str:
    """What is known about the timing. "The documents say" stands only before words that are really on a page."""
    text = NO_DATE.sub("", (due.text or "").strip()).rstrip(". ")
    text = text[:1].upper() + text[1:]
    if not text or due.source is None:
        return text
    is_quote = _plain(text) in _plain(due.source.quote)
    return f"{f'The documents say: "{text}"' if is_quote else text}. See {due.source.doc} page {due.source.page}"


def when(due: Due, resolved: dates.Resolved, ready_by: str, is_over: bool) -> str:
    """The due row: the stage, the date, and once where it comes from."""
    stage = f"Before {dates.EVENT_WORDS[ready_by]}"
    timing = _timing(due).removeprefix(f"{stage}. ")
    ours = resolved.reason.startswith("Our plan, before")
    reason = resolved.reason.split(". ", 1)[1] if ours else resolved.reason
    if due.kind == "none" and resolved.origin != "stated":
        said = [reason, timing]
    elif timing:
        said = [timing, "Counted from our plan date" if due.event in dates.PLAN_ORDER and resolved.date and not ours else ""]
    else:
        said = [reason]
    day = f", {short(resolved.date)}{' in our plan' if ours else ''}" if resolved.date else ""
    parts = [f"{stage}{day}", *said, "That day has passed" if is_over else ""]
    return f"{'. '.join(part for part in parts if part)}."


def backwards(events: Mapping[str, str]) -> str | None:
    """Says which two plan dates run backwards. The years are named when they differ, because one may be a slip."""
    given = [(name, dates.parse(events[name])) for name in dates.PLAN_ORDER if events.get(name)]
    for (early, first), (late, second) in zip(given, given[1:], strict=False):
        if second < first:
            on = dates.words if first.year != second.year else (lambda day: f"{day:%B} {day.day}")
            said = f"{dates.EVENT_WORDS[late]}{' is' if late == 'go_live' else ''} on {on(second)}"
            return f"{said[0].upper()}{said[1:]}, before {dates.EVENT_WORDS[early]} on {on(first)}."
    return None


def days_over(events: Mapping[str, str], today: date) -> list[str]:
    """One sentence for each plan date that has passed."""
    given = [(PLAN_DAYS[name], dates.parse(events[name])) for name in dates.PLAN_ORDER if events.get(name)]
    return [f"The date for {name}, {dates.words(day)}, has passed." for name, day in given if day < today]
