"""What is left of the problems once the second reader has tried to prove each one wrong."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from . import checks

Record = dict[str, Any]
NO_CHANGE = (None, "", "unchanged")


def _new_words(verdict: Record) -> Record:
    names = ("title", "detail", "question", "level", "level_rule")
    return {name: verdict[f"new_{name}"] for name in names if verdict[f"new_{name}"] not in NO_CHANGE}


def _problem(raw: Record, verdict: Record | None) -> Record:
    """One problem with its pages, in the words the skeptic left it in. New words bring their own pages."""
    softened = verdict is not None and verdict["verdict"] == "soften"
    sources = checks.once([*raw["quotes"], *(verdict["answered_by"] if softened else [])])
    base = {k: v for k, v in raw.items() if k != "quotes"}
    changes = _new_words(verdict) if softened else {}
    reason = verdict["reason"] if verdict else "Not checked by the second reader."
    return {**base, **changes, "sources": sources, "check": "softened" if softened else "stands", "check_reason": reason}


def _page_that_answers(verdict: Record | None, pages: checks.Pages) -> Record | None:
    """The page the skeptic found that already answers a problem, if it is real."""
    if not verdict or verdict["verdict"] != "drop":
        return None
    proof, _ = checks.check_sources(verdict["answered_by"], pages)
    return proof[0] if proof else None


def _named_twin(problem_id: str, verdicts: Mapping[str, Record], known: Collection[str]) -> str | None:
    """The other problem that the second reader calls this one a repeat of."""
    verdict = verdicts.get(problem_id) or {}
    twin = verdict.get("duplicate_of") if verdict.get("verdict") == "drop" else None
    return twin if twin in known and twin != problem_id else None


def _repeats(listed: Sequence[Record], verdicts: Mapping[str, Record]) -> dict[str, str]:
    """Which problem each repeat stands for. Two that point at each other never both go."""
    targets: dict[str, str] = {}

    def last(problem_id: str) -> str:
        return last(targets[problem_id]) if problem_id in targets else problem_id

    known = {problem["id"] for problem in listed}
    for problem_id in (problem["id"] for problem in listed):
        if twin := _named_twin(problem_id, verdicts, known):
            targets = {**targets, problem_id: last(twin)} if last(twin) != problem_id else targets
    return {problem_id: last(problem_id) for problem_id in targets}


def _settled(listed: Sequence[Record], verdicts: Mapping[str, Record],
             pages: checks.Pages) -> tuple[list[Record], list[Record]]:
    """Takes out what a page answers and what repeats another problem. The one that stays takes over those lines."""
    known, titles = {problem["id"] for problem in listed}, {problem["id"]: problem["title"] for problem in listed}
    repeats = _repeats(listed, verdicts)
    answers = {name: page for name in known if not _named_twin(name, verdicts, known)
               and (page := _page_that_answers(verdicts.get(name), pages))}

    def waiting(problem: Record) -> list[str]:
        same = (other["requirement_ids"] for other in listed if repeats.get(other["id"]) == problem["id"])
        return list(dict.fromkeys([*problem["requirement_ids"], *(row for rows in same for row in rows)]))

    answered = [{"problem": p, "reason": verdicts[p["id"]]["reason"], "source": answers[p["id"]]}
                for p in listed if p["id"] in answers]
    same = [{"problem": p, "source": answers.get(repeats[p["id"]]),
             "reason": f"Same as: {titles[repeats[p['id']]]}. {verdicts[p['id']]['reason']}"}
            for p in listed if p["id"] in repeats]
    kept = [{**p, "requirement_ids": waiting(p)} for p in listed if p["id"] not in {**answers, **repeats}]
    return kept, [*answered, *same]


def sort_out(found: Sequence[Record], verdicts: Sequence[Record],
             pages: checks.Pages) -> tuple[list[Record], list[Record], list[Record]]:
    """Splits the problems into kept and dropped, and says what the checks changed."""
    said_of = {verdict["problem_id"]: verdict for verdict in verdicts}
    listed: list[Record] = []
    unproven: list[Record] = []
    notes: list[Record] = []
    for raw in found:
        problem = _problem(raw, said_of.get(raw["id"]))
        problem["sources"], said = checks.check_sources(problem["sources"], pages)
        problem, more = checks.check_amount(problem, pages)
        notes = [*notes, *({**n, "id": problem["id"]} for n in said), *more]
        if problem["sources"]:
            listed.append(problem)
        else:
            unproven.append({"problem": problem, "reason": "No quote for it could be found on a page.", "source": None})
    kept, settled = _settled(listed, said_of, pages)
    return kept, [*unproven, *settled], notes
