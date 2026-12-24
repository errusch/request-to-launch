"""Checks the reading in code. Nothing Claude wrote reaches the page without passing through here.

Everything works on plain dicts and returns new ones, together with notes about what was changed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from decimal import Decimal, InvalidOperation
from itertools import permutations
from typing import Any

from .documents import has_quote, squash

Record = dict[str, Any]
Pages = Mapping[str, Mapping[int, str]]

SHORTEST_CUT = 5  # words a shortened quote must still have
MAX_BEFORE_WORK = 8
MAX_TO_SETTLE = 15
BEFORE_WORK_ORDER = {
    "money_in_dispute": 0, "pages_contradict": 0, "start_paper_missing": 1, "deliverable_without_price": 2,
}
BEFORE_LAUNCH_RULES = {*BEFORE_WORK_ORDER, "blocks_launch_test"}
SAME_ROW = 0.5  # share of quotes two rows must have in common to be the same row
NUMBER_WORDS = (
    *("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"),
    *("thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"),
)
PRINTED_MONEY = re.compile(r"\$\s*\d[\d,]*(?:\.\d+)?|\d[\d,]*\.\d{2}(?!\d)")
TENS = {30: "thirty", 40: "forty", 45: "forty-five", 60: "sixty", 90: "ninety"}
MONTH = 365 / 12  # days


def note(what: str, detail: str, **where: Any) -> Record:
    return {"what": what, "detail": detail, **where}


def money(text: object) -> Decimal | None:
    try:
        return Decimal(re.sub(r"[$,\s]", "", str(text)))
    except InvalidOperation:
        return None


def show(amount: Decimal) -> str:
    return f"{amount:,.2f}"


# Quotes


def _cut(page_text: str, quote: str) -> str | None:
    """The longest opening part of the quote that really is on the page."""
    words = quote.split()
    for count in range(len(words) - 1, SHORTEST_CUT - 1, -1):
        part = " ".join(words[:count])
        if has_quote(page_text, part):
            return part.rstrip(" ,;:")
    return None


def _check_source(source: Record, pages: Pages) -> tuple[Record | None, Record | None]:
    doc, page, quote = source["doc"], source["page"], source["quote"]
    texts = pages.get(doc, {})
    if has_quote(texts.get(page, ""), quote):
        return source, None
    elsewhere = [number for number, text in texts.items() if has_quote(text, quote)]
    if elsewhere:
        nearest = min(elsewhere, key=lambda number: abs(number - page))
        moved = note("page corrected", f"{doc} page {page} is really {nearest}", quote=quote)
        return {**source, "page": nearest}, moved
    if part := _cut(texts.get(page, ""), quote):
        return {**source, "quote": part}, note("quote shortened", f"{doc} page {page}", quote=quote)
    return None, note("quote not found", f"{doc} page {page}", quote=quote)


def once(sources: Iterable[Record]) -> list[Record]:
    """Each quote only once, in the order they came."""
    return list({(s["doc"], s["page"], s["quote"]): s for s in sources}.values())


def check_sources(sources: Iterable[Record], pages: Pages) -> tuple[list[Record], list[Record]]:
    """Keep only quotes that are word for word on a page of the document they cite."""
    results = [_check_source(source, pages) for source in sources]
    return [kept for kept, _ in results if kept], [said for _, said in results if said]


# Money


def _cited_text(pages: Pages, sources: Iterable[Record]) -> str:
    return " ".join(pages.get(doc, {}).get(page, "") for doc, page in sorted({(s["doc"], s["page"]) for s in sources}))


def _amounts(found: Iterable[str]) -> set[Decimal]:
    return {value for text in found if (value := money(text)) is not None}


def _working(part: Decimal, text: str) -> str | None:
    """How a part is known: "" when a page prints it, "a-b" when it is one printed amount less another."""
    if part in _amounts(re.findall(r"\d[\d,]*(?:\.\d+)?", text)):
        return ""
    printed = sorted(_amounts(PRINTED_MONEY.findall(text)), reverse=True)
    pair = next(((a, b) for a, b in permutations(printed, 2) if a - b == part), None)
    return f"{pair[0]:.2f}-{pair[1]:.2f}" if pair else None


def check_amount(problem: Record, pages: Pages) -> tuple[Record, list[Record]]:
    """An amount stays only if its parts come from the cited pages and add up to it."""
    stated = money(problem.get("amount"))
    without = {**problem, "amount": None, "amount_parts": [], "amount_working": []}
    if problem.get("amount") is None or stated is None:
        return without, []
    named = [value for part in problem["amount_parts"] if (value := money(part)) is not None]  # words are left out
    parts = named or [stated]
    if sum(parts) != stated:
        fault = f"parts add up to {show(sum(parts))}, not {show(stated)}"
        return without, [note("amount removed", fault, id=problem["id"])]
    text = _cited_text(pages, problem["sources"])
    working = [_working(part, text) for part in parts]
    if unseen := [show(part) for part, how in zip(parts, working, strict=True) if how is None]:
        return without, [note("amount removed", f"{', '.join(unseen)} is not on the cited pages", id=problem["id"])]
    printed = [f"{part:.2f}" for part in named]
    return {**problem, "amount": f"{stated:.2f}", "amount_parts": printed, "amount_working": working}, []


def _total_result(total: Record) -> str:
    stated = money(total["stated"]) if total["stated"] else None
    parts = [money(part) for part in total["parts"]]
    if stated is None or not parts or None in parts:
        return "not checked"
    gap = abs(stated - sum(parts))
    return "adds up" if gap == 0 else f"off by {show(gap)}"


def check_totals(totals: Iterable[Record]) -> list[Record]:
    return [{**total, "result": _total_result(total)} for total in totals]


# Dates


def _plain_date(text: str) -> str:
    """Dates are compared without commas, and with 1st read as 1."""
    return re.sub(r"[.,]", " ", re.sub(r"(?<=\d)\s?(?:st|nd|rd|th)\b", "", text.lower()))


def _prints_date(text: str, day: date) -> bool:
    """Whether a page gives this date in any of the ways people write one."""
    month, two = f"{day:%B}".lower(), f"{day.year % 100:02}"
    spellings = (
        f"{month} {day.day} {day.year}", f"{month[:3]} {day.day} {day.year}", f"{day.day} {month} {day.year}",
        f"{day.day} day of {month} {day.year}", f"{day.month}/{day.day}/{day.year}", f"{day:%m/%d/%Y}",
        f"{day.month}/{day.day}/{two}", f"{day:%m/%d}/{two}", day.isoformat(),
    )
    patterns = (r"\s*".join(re.escape(sign) for sign in spelling.replace(" ", "")) for spelling in spellings)
    return any(re.search(rf"(?<![\d/]){pattern}(?![\d/])", _plain_date(text)) for pattern in patterns)


def _spelled(count: int) -> list[str]:
    word = NUMBER_WORDS[count] if count < len(NUMBER_WORDS) else TENS.get(count)
    return [str(count), *([word] if word else [])]


def _longer_units(days: int) -> list[tuple[int, str]]:
    """The same time in weeks, months or years, where it comes out even."""
    months = round(days / MONTH)
    return [
        *([(days // 7, "week")] if days % 7 == 0 else []),
        *([(days // 365, "year")] if days % 365 == 0 else []),
        *([(months, "month")] if months and abs(days - months * MONTH) <= months else []),
    ]


def _count_on_page(days: int, text: str) -> bool:
    """Whether a page gives this number of days, or the same time in a longer unit, such as two (2) weeks."""
    if any(re.search(rf"\b{re.escape(number)}\b", text, re.I) for number in _spelled(days)):
        return True
    return any(re.search(rf"\b(?:{'|'.join(_spelled(count))})\b[\s()\d]*{unit}s?\b", text, re.I)
               for count, unit in _longer_units(days))


def _due_fault(due: Record, text: str) -> str | None:
    if due["kind"] == "stated":
        try:
            day = date.fromisoformat(due["date"] or "")
        except ValueError:
            return f"{due['date']!r} is not a date"
        return None if _prints_date(text, day) else f"{due['date']} is not on the cited page"
    if due["kind"] == "from_event" and due["days"] and not _count_on_page(abs(due["days"]), text):
        return f"{abs(due['days'])} days is not on the cited page"
    return None


def check_due(due: Record, pages: Pages) -> tuple[Record, list[Record]]:
    """A date stays only if the page it cites really gives it."""
    if due["kind"] == "none":
        return due, []
    source = due["source"]
    text = pages.get(source["doc"], {}).get(source["page"], "") if source else ""
    fault = _due_fault(due, text) if source else "no page is cited for it"
    if fault is None:
        return due, []
    without = {**due, "kind": "none", "date": None, "event": None, "days": None, "business_days": False}
    return without, [note("date removed", fault)]


# Order and length of the list


def _weight(problem: Record) -> tuple[int, Decimal]:
    return BEFORE_WORK_ORDER.get(problem["level_rule"], 3), -(money(problem.get("amount")) or Decimal(0))


def _allowed_level(problem: Record) -> str:
    level, rule = problem["level"], problem["level_rule"]
    if level == "before_work" and rule not in BEFORE_WORK_ORDER:
        level = "before_launch"
    return "note" if level == "before_launch" and rule not in BEFORE_LAUNCH_RULES else level


def rank(problems: Sequence[Record]) -> tuple[list[Record], int]:
    """Order by what blocks the most, then cut the list. Returns it and how many were held back."""
    levelled = [{**p, "level": _allowed_level(p)} for p in problems]
    first = sorted((p for p in levelled if p["level"] == "before_work"), key=_weight)
    second = [{**p, "level": "before_launch"} for p in first[MAX_BEFORE_WORK:]]
    second = [*second, *(p for p in levelled if p["level"] == "before_launch")]
    room = MAX_TO_SETTLE - len(first[:MAX_BEFORE_WORK])
    held = [{**p, "level": "note", "held_back": True} for p in second[room:]]
    notes = [p for p in levelled if p["level"] == "note"]
    return [*first[:MAX_BEFORE_WORK], *second[:room], *held, *notes], len(held)


# Nothing may disappear


def _row_items(row: Record) -> list[str]:
    return [*row["request_ids"], *row["proposal_ids"], *row["contract_ids"]]


def coverage(items: Sequence[Record], rows: Sequence[Record], not_used: Sequence[Record]) -> Record:
    """Which of the lines that were read ended up in the plan, set aside with a reason, or nowhere."""
    known = [item["id"] for item in items]
    placed = {item_id for row in rows for item_id in _row_items(row)}
    aside = {entry["item_id"]: entry["reason"] for entry in not_used if entry["item_id"] not in placed}
    return {
        "read": len(known),
        "in_plan": sum(item_id in placed for item_id in known),
        "set_aside": sum(item_id in aside for item_id in known),
        "reasons": {item_id: aside[item_id] for item_id in known if item_id in aside},
        "missing": [item_id for item_id in known if item_id not in placed and item_id not in aside],
    }


# Ids that survive a second reading


def _proof(record: Record) -> set[str]:
    sides = (record.get(side, []) for side in ("asked", "promised", "signed"))
    sources = record.get("sources") or [source for side in sides for source in side]
    return {f"{s['doc']}:{squash(s['quote'])}" for s in sources}


def _likeness(one: set[str], other: set[str]) -> float:
    return len(one & other) / len(one | other) if one | other else 0.0


def keep_ids(new: Sequence[Record], old: Sequence[Record], prefix: str, digits: int = 2) -> dict[str, str]:
    """Give a row its earlier id when it rests on the same words. New rows get the numbers after the last one."""
    pairs = sorted(
        ((_likeness(_proof(n), _proof(o)), n.get("text") == o.get("text"), n["id"], o["id"]) for n in new for o in old),
        key=lambda pair: (-pair[0], not pair[1]),
    )
    matched: dict[str, str] = {}
    for score, _, new_id, old_id in pairs:
        if score >= SAME_ROW and new_id not in matched and old_id not in matched.values():
            matched = {**matched, new_id: old_id}
    highest = max((int(re.search(r"\d+$", o["id"])[0]) for o in old), default=0)
    fresh = [n["id"] for n in new if n["id"] not in matched]
    return {**matched, **{row_id: f"{prefix}{highest + i:0{digits}}" for i, row_id in enumerate(fresh, 1)}}
