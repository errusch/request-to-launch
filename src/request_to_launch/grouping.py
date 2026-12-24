"""Turns many small lines into the requirements a person approves. No line may get lost on the way."""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .models import STAGES

Record = dict[str, Any]
SIDES = ("asked", "promised", "signed")
IN_CONTRACT = ("changed", "kept", "new_in_contract")
LINE_FIELDS = ("id", "text", "trail", "change", "test", *SIDES, "problems", "origin")
FROM_ANSWER = ("id", "text", "group", "test", "evidence", "owner", "owner_role", "accepted_by", "needs")
LAST_STAGE = "go_live"
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
SAFE_TEST = "Passes when each line below passes its own test."
NOT_PLACED = "Not placed by the grouping step, kept as its own requirement"
NO_DATE = {"kind": "none", "date": None, "event": None, "days": None, "business_days": False, "text": None, "source": None}


@dataclass(frozen=True)
class Grouped:
    requirements: list[Record]
    terms: list[Record]
    notes: list[Record]


def trail_of(trails: Iterable[str]) -> str:
    """The trail of a requirement, from the trails of its lines."""
    present = set(trails)
    if "contradicts" in present:
        return "contradicts"
    if not present & set(IN_CONTRACT):
        return "promised_only" if "promised_only" in present else "asked_only"
    if present - set(IN_CONTRACT):
        return "partly"
    return next(trail for trail in IN_CONTRACT if trail in present)


def _unique(records: Iterable[Record]) -> list[Record]:
    return list({(r["doc"], r["page"], r["quote"]): r for r in records}.values())


def _line(row: Record) -> Record:
    return {name: row[name] for name in LINE_FIELDS}


def _from_lines(lines: Sequence[Record]) -> Record:
    """Everything a requirement takes straight from its lines."""
    return {
        **{side: _unique(source for row in lines for source in row[side]) for side in SIDES},
        "trail": trail_of(row["trail"] for row in lines),
        "change": lines[0]["change"] if len(lines) == 1 else None,
        "problems": list(dict.fromkeys(p for row in lines for p in row["problems"])),
        "covers": list(dict.fromkeys(item for row in lines for item in row["covers"])),
        "lines": [_line(row) for row in lines],
    }


def _due(entry: Record, lines: Sequence[Record]) -> Record:
    """The timing of the named line, or else of the first line that has any."""
    timed = [row for row in lines if row["due"]["kind"] != "none"]
    named = [row for row in timed if row["id"] == entry["due_row"]]
    if named or timed:
        return (named or timed)[0]["due"]
    return lines[0]["due"] if len(lines) == 1 else NO_DATE


def _title(text: str) -> str:
    return text.strip().rstrip(".")


def _digits(text: str) -> set[str]:
    return {found.replace(",", "") for found in NUMBER.findall(text)}


def _words(entry: Record, lines: Sequence[Record]) -> tuple[Record, list[Record]]:
    """The answer's own words, unless its test uses a number that none of its lines has."""
    said = {**{name: entry[name] for name in FROM_ANSWER}, "text": _title(entry["text"])}
    known = _digits(" ".join(
        f"{row['text']} {row['test']} {row['change'] or ''} {' '.join(s['quote'] for side in SIDES for s in row[side])}"
        for row in lines))
    if not (extra := _digits(f"{entry['text']} {entry['test']}") - known):
        return said, []
    why = f"Test rewritten: {', '.join(sorted(extra))} is in no line"
    return {**said, "test": SAFE_TEST}, [{"id": entry["id"], "note": why}]


def _merged(entry: Record, lines: Sequence[Record], known: Collection[str]) -> Record:
    return {
        **_words(entry, lines)[0], **_from_lines(lines), "due": _due(entry, lines), "ready_by": entry["ready_by"],
        "depends_on": [d for d in entry["depends_on"] if d in known and d != entry["id"]],
    }


def _alone(row: Record) -> Record:
    said = {**{name: row[name] for name in FROM_ANSWER}, "text": _title(row["text"])}
    return {**said, **_from_lines([row]), "due": row["due"], "depends_on": [], "ready_by": LAST_STAGE}


def _place(entries: Sequence[Record], free: Mapping[str, Record]) -> list[tuple[Record, list[Record]]]:
    """Give each entry its rows. A row goes to the first entry that names it."""
    placed: list[tuple[Record, list[Record]]] = []
    taken: frozenset[str] = frozenset()
    for entry in entries:
        ids = [i for i in dict.fromkeys(entry["row_ids"]) if i in free and i not in taken]
        taken = taken | set(ids)
        if ids:
            placed.append((entry, [free[i] for i in ids]))
    return placed


def _waits(before: Mapping[str, Sequence[str]], name: str, other: str) -> bool:
    """Whether one requirement waits for the other, directly or through the work in between."""
    seen, ahead = set(), {name}
    while ahead:
        ahead = {first for one in ahead for first in before.get(one, ())} - seen
        seen = seen | ahead
    return other in seen


def in_order(rows: Sequence[Record], order: Sequence[Record]) -> list[Record]:
    """Put the closest work that has to come first on each requirement.

    What is not on the list, is needed at a later stage or would close a circle is left out."""
    stage = {row["id"]: STAGES.index(row["ready_by"]) for row in rows}
    before: dict[str, tuple[str, ...]] = {}
    for name, first in ((entry["id"], first) for entry in order for first in dict.fromkeys(entry["after"])):
        fits = name in stage and first in stage and first != name and stage[first] <= stage[name]
        if fits and not _waits(before, first, name):
            before = {**before, name: (*before.get(name, ()), first)}

    def closest(firsts: Sequence[str]) -> list[str]:
        return [one for one in firsts if not any(_waits(before, other, one) for other in firsts)]

    return [{**row, "depends_on": closest(before.get(row["id"], ()))} for row in rows]


def group(rows: Sequence[Record], answer: Record, serious: Collection[str]) -> Grouped:
    """Build the requirements. ``serious`` holds the problems a person has to settle.

    A standing rule comes back as a requirement when a serious problem would otherwise have none.
    """
    everything = {row["id"]: row for row in rows}
    placed = _place(answer["requirements"], everything)
    used = {row["id"] for _, lines in placed for row in lines}
    carried = {p for _, lines in placed for row in lines for p in row["problems"]}
    waiting = {row["id"] for row in rows if set(row["problems"]) & (set(serious) - carried)}
    free = {i: row for i, row in everything.items() if i not in used and i not in waiting}
    terms = _place(answer["standing"], free)
    used = used | {row["id"] for _, lines in terms for row in lines}
    left = [row for row in rows if row["id"] not in used]
    known = {entry["id"] for entry, _ in placed}
    return Grouped(
        requirements=[*(_merged(entry, lines, known) for entry, lines in placed), *(_alone(row) for row in left)],
        terms=[{"text": e["text"], "reason": e["reason"], "lines": [_line(row) for row in lines]} for e, lines in terms],
        notes=[*(note for entry, lines in placed for note in _words(entry, lines)[1]),
               *({"id": row["id"], "note": NOT_PLACED} for row in left)],
    )
