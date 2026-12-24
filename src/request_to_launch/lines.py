"""The second look at every line, with all the pages open.

Matching works on lists, so a line can claim more than its pages show or miss an earlier page. One reader for each share
of the lines corrects that. The code here puts the corrections in place and keeps every line true to the pages it cites.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from math import ceil
from typing import Any

Record = dict[str, Any]
AT_ONCE = 75  # lines one reader checks in one go
IDS = {"request": "request_ids", "proposal": "proposal_ids", "contract": "contract_ids"}
WORDS = ("text", "trail", "change", "test")
NO_WORDS = ("", "null", "none")


def shares(rows: Sequence[Record]) -> list[Sequence[Record]]:
    """Even shares, so several readers can work at the same time."""
    size = ceil(len(rows) / max(1, ceil(len(rows) / AT_ONCE))) or 1
    return [rows[start:start + size] for start in range(0, len(rows), size)]


def with_papers(items: Mapping[str, Sequence[Record]]) -> dict[str, Record]:
    """Every item by its id, together with the document it comes from."""
    return {item["id"]: {**item, "doc": role} for role, listed in items.items() for item in listed}


def sort_fixes(rows: Sequence[Record], looks: Sequence[Record],
               is_on_a_page: Callable[[Record], bool]) -> tuple[list[Record], list[Record]]:
    """The corrections that can be put in place, and a note for each one that cannot."""
    known, used, unused = {row["id"] for row in rows}, {}, []
    for fix in (fix for look in looks for fix in look["fixes"]):
        proof = [quote for quote in fix["add"] if quote["doc"] in IDS]  # a background document explains, it proves no line
        if fix["id"] not in known:
            fault = "There is no such line."
        elif fix["id"] in used:
            fault = "The line had been corrected already."
        elif fix["add"] and not any(is_on_a_page(quote) for quote in proof):
            fault = "None of its quotes is on a page of the deal's documents."
        else:
            used = {**used, fix["id"]: {**fix, "add": proof}}
            continue
        unused.append({"what": "correction not used", "detail": fault, "id": fix["id"]})
    return list(used.values()), unused


def _items(row: Record) -> set[str]:
    return {item_id for side in IDS.values() for item_id in row[side]}


def _leaving(rows: Sequence[Record], by_row: Mapping[str, Record]) -> dict[str, set[str]]:
    """The items each line gives up. What no other line would still hold stays, and no line loses its only page."""
    holders, leaving = Counter(item_id for row in rows for item_id in _items(row)), {}
    for row in (row for row in rows if row["id"] in by_row):
        fix, own = by_row[row["id"]], _items(row)
        gone = {item_id for item_id in own & set(fix["remove"]) if holders[item_id] > 1}
        gone = gone if fix["add"] or gone != own else set()
        holders.subtract(gone)
        leaving = {**leaving, row["id"]: gone}
    return leaving


def _new_due(fix: Record, due: Record) -> Record:
    if not fix["due"]:
        return due
    said = fix["due"][0]
    return {**{name: value for name, value in said.items() if name != "proof"},
            "source_item": None, "source": said["proof"][0] if said["proof"] else None}


def _fixed(row: Record, fix: Record, gone: set[str]) -> Record:
    words = {name: fix[name] for name in WORDS}
    if str(words["change"] or "").strip().lower() in NO_WORDS:
        words = {**words, "change": None}
    sides = {side: [item_id for item_id in row[side] if item_id not in gone] for side in IDS.values()}
    return {**row, **words, **sides, "added": fix["add"], "due": _new_due(fix, row["due"])}


def corrected(rows: Sequence[Record], fixes: Sequence[Record]) -> list[Record]:
    """The lines with every correction in place. The quotes it brings are checked later, like all others."""
    by_row = {fix["id"]: fix for fix in fixes}
    leaving = _leaving(rows, by_row)
    return [
        _fixed(row, by_row[row["id"]], leaving[row["id"]]) if row["id"] in by_row else {**row, "added": []} for row in rows
    ]


def report(rows: Sequence[Record], looks: Sequence[Record], used: Sequence[Record],
           unused: Sequence[Record]) -> list[Record]:
    """What the second look did, line by line, and which lines it passed over."""
    seen = {*(row_id for look in looks for row_id in look["right"]), *(fix["id"] for look in looks for fix in look["fixes"])}
    return [
        *({"what": "line corrected", "detail": fix["reason"], "id": fix["id"]} for fix in used),
        *unused,
        *({"what": "line not looked at twice", "detail": "", "id": row["id"]} for row in rows if row["id"] not in seen),
    ]


def fit(row: Record) -> Record:
    """Gives a line the trail its pages allow, and drops a difference to a document it has no page of."""
    asked, promised, signed = row["asked"], row["promised"], row["signed"]
    if row["trail"] == "contradicts" and len(asked) + len(promised) + len(signed) > 1:
        return row
    if signed and not (asked or promised):
        return {**row, "trail": "new_in_contract", "change": None}
    if signed:
        return {**row, "trail": "changed" if row["change"] else "kept"}
    if promised or asked:
        return {**row, "trail": "promised_only" if promised else "asked_only"}
    return row


def origin(row: Record, older_papers: Sequence[Record]) -> str | None:
    """The older document inside the contract that holds every page of a contract-only line."""
    if row["trail"] != "new_in_contract":
        return None
    pages = {source["page"] for source in row["signed"]}
    inside = (paper for paper in older_papers if all(paper["first_page"] <= page <= paper["last_page"] for page in pages))
    found = next(inside, None) if pages else None
    return found["what"] if found else None
