"""Reads one deal: the questions to Claude, then the checks in code, then findings.json."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from . import cells, checks, documents, grouping, lines, pictures, problems, prompts, scans, wording
from .engine import Engine
from .models import Deal, Findings
from .scans import Scans
from .schemas import SCHEMAS
from .store import DealFolder, StoreError, write_json

Record = dict[str, Any]
Say = Callable[[str], None]
SIDES = {"asked": "request_ids", "promised": "proposal_ids", "signed": "contract_ids"}
ROLES = ("request", "proposal", "contract")
CLASH_RULES = ("money_in_dispute", "pages_contradict")
CLASH = "A second reading of these pages found the same conflict."
NO_QUOTE = "Its quote isn't on the page it names."
FACT = {"kind": "fact", "level": "note", "level_rule": "worth_knowing", "amount": None, "amount_parts": []}
SAME_LEVEL = {"new_level": None, "new_level_rule": None}  # a missing fact stays a smaller question


@dataclass(frozen=True)
class Reader:
    """Asks a question once. The answer is saved, so running again costs nothing until the question changes."""

    engine: Engine
    work: Path
    say: Say
    calls: list[Record] = field(default_factory=list)  # filled as answers arrive, for the run record

    def ask(self, job: str, prompt: str, shown: Sequence[bytes] = (), part: str = "") -> Record:
        """``shown`` are pictures that go with the question. ``part`` names one of several questions of the same kind."""
        schema, system = SCHEMAS[job], prompts.COPY_SYSTEM if shown else prompts.SYSTEM
        name = f"{job}_{part}" if part else job
        asked = [system, prompt, schema, *(hashlib.sha256(picture).hexdigest() for picture in shown)]
        mark = hashlib.sha256(json.dumps(asked).encode()).hexdigest()[:16]
        saved = self.work / f"{name}.json"
        if saved.exists() and (kept := json.loads(saved.read_text(encoding="utf-8")))["mark"] == mark:
            self.calls.append({**kept["call"], "saved": True})
            return kept["data"]
        self.say(f"{name}: reading")
        answer = self.engine.ask(job, system, prompt, schema, shown)
        call = {"job": name, "seconds": round(answer.seconds, 1), "cost": round(answer.cost, 4),
                "tokens_in": answer.tokens_in, "tokens_out": answer.tokens_out}
        write_json(saved, {"mark": mark, "call": call, "data": answer.data})
        self.calls.append(call)
        self.say(f"{name}: done in {answer.seconds:.0f} seconds")
        return answer.data


# The questions


def _second_look(reader: Reader, texts: Mapping[str, str], ground: Record, rows: Sequence[Record],
                 items: Mapping[str, Sequence[Record]]) -> list[Record]:
    """Every line once more, this time with all the pages open."""
    shares, index = lines.shares(rows), lines.with_papers(items)
    with ThreadPoolExecutor(max_workers=len(shares) or 1) as pool:
        looks = [
            pool.submit(reader.ask, "check_lines", prompts.check_lines(texts, ground, share, index), part=str(number))
            for number, share in enumerate(shares, 1)
        ]
        return [look.result() for look in looks]


def _read_all(reader: Reader, texts: Mapping[str, str], pages: checks.Pages) -> Record:
    with ThreadPoolExecutor(max_workers=4) as pool:
        rules = pool.submit(reader.ask, "ground_rules", prompts.ground_rules(texts["contract"]))
        reads = {
            role: pool.submit(reader.ask, f"read_{role}", prompts.read_document(role, texts[role]))
            for role in ROLES if role in texts
        }
        items = {role: reads[role].result()["items"] if role in reads else [] for role in ROLES}
        ground = rules.result()
    plan = reader.ask("compare", prompts.compare(items["request"], items["proposal"], items["contract"], ground))
    looks = _second_look(reader, texts, ground, plan["rows"], items)
    used, unused = lines.sort_fixes(plan["rows"], looks, lambda quote: bool(checks.check_sources([quote], pages)[0]))
    rows = lines.corrected(plan["rows"], used)
    with ThreadPoolExecutor(max_workers=2) as pool:
        groups = pool.submit(reader.ask, "group_rows", prompts.group_rows(rows))
        found = reader.ask("find_problems", prompts.find_problems(texts, ground, rows))
        grouped = groups.result()
    with ThreadPoolExecutor(max_workers=2) as pool:
        ordered = pool.submit(reader.ask, "order_work", prompts.order_work(grouped["requirements"]))
        doubts = pool.submit(reader.ask, "skeptic", prompts.skeptic(found["problems"], texts))
        facts, on_facts = _facts(reader, texts, rows, found["problems"])
        order, verdicts = ordered.result()["order"], doubts.result()["verdicts"]
    more = _about_clashes(reader, _not_asked(rows, items, pages, problems.sort_out(found["problems"], verdicts, pages)[0]))
    kept = ({"problem_id": one["id"], "verdict": "keep", "reason": CLASH} for one in more)
    return {"ground": ground, "items": items, "plan": plan, "rows": rows, "groups": grouped, "order": order,
            "found": {**found, "problems": [*found["problems"], *more, *facts]}, "verdicts": [*verdicts, *kept, *on_facts],
            "second_look": lines.report(rows, looks, used, unused)}


def _facts(reader: Reader, texts: Mapping[str, str], rows: Sequence[Record],
           asked: Sequence[Record]) -> tuple[list[Record], list[Record]]:
    """What the people who do the work have to know and no page gives, and what the second reader says about it."""
    listed = reader.ask("ask_facts", prompts.ask_facts(texts, rows, asked))["facts"]
    facts = [{**fact, **FACT, "id": f"F{number:02d}"} for number, fact in enumerate(listed, 1)]
    if not facts:
        return [], []
    verdicts = reader.ask("skeptic", prompts.skeptic(facts, texts), part="facts")["verdicts"]
    return facts, [{**verdict, **SAME_LEVEL} for verdict in verdicts]


def _not_asked(rows: Sequence[Record], items: Mapping[str, Sequence[Record]], pages: checks.Pages,
               kept: Sequence[Record]) -> list[Record]:
    """The lines whose pages disagree while no question is about them, each with the words of its pages."""
    index, asked = _index(items), {row_id for problem in kept for row_id in problem["requirement_ids"]}
    return [{**{name: row[name] for name in ("id", "text", "change", "test")},
             "quotes": [quote for side in _sides(row, index, pages)[0].values() for quote in side]}
            for row in rows if row["trail"] == "contradicts" and row["id"] not in asked]


def _about_clashes(reader: Reader, rows: Sequence[Record]) -> list[Record]:
    """A question for each of them. Without such a line nothing is asked."""
    asked = reader.ask("ask_clashes", prompts.ask_clashes(rows))["problems"] if rows else []
    return [{**problem, "id": f"C{number:02d}"} for number, problem in enumerate(asked, 1)]


# From answers to rows


def _source(role: str, item: Record) -> Record:
    return {"doc": role, "page": item["page"], "quote": item["quote"]}


def _index(items: Mapping[str, Sequence[Record]]) -> dict[str, Record]:
    return {item["id"]: _source(role, item) for role, listed in items.items() for item in listed}


def _due(raw: Record, index: Mapping[str, Record], pages: checks.Pages) -> Record:
    """When something is due, with the page that says so."""
    plain = {key: value for key, value in raw.items() if key not in ("source_item", "source")}
    event = None if raw["event"] == "none" else raw["event"]
    source = raw.get("source") or index.get(raw["source_item"] or "")
    found, _ = checks.check_sources([source] if source else [], pages)
    return {**plain, "event": event, "source": found[0] if found else None}


def _sides(row: Record, index: Mapping[str, Record], pages: checks.Pages) -> tuple[Record, list[Record]]:
    """The proof of a row by document, each quote only once and only if it is really on its page."""
    sides, notes = {}, []
    for role, (side, ids) in zip(ROLES, SIDES.items(), strict=True):
        cited = [*(index[i] for i in row[ids] if i in index), *(quote for quote in row["added"] if quote["doc"] == role)]
        kept, said = checks.check_sources(cited, pages)
        sides, notes = {**sides, side: checks.once(kept)}, [*notes, *said]
    return sides, notes


def _rows(raw: Record, pages: checks.Pages) -> tuple[list[Record], list[Record]]:
    """The lines with their proof. One without a quote that is really on its page is left out."""
    index, older = _index(raw["items"]), raw["ground"].get("carried_in", [])
    rows, notes = [], []
    for row in raw["rows"]:
        sides, said = _sides(row, index, pages)
        due, more = checks.check_due(_due(row["due"], index, pages), pages)
        notes = [*notes, *({**n, "id": row["id"]} for n in (*said, *more))]
        covers = [item_id for ids in SIDES.values() for item_id in row[ids]]
        plain = {k: v for k, v in row.items() if k not in (*SIDES.values(), "due", "added")}
        fitted = lines.fit({**plain, **sides, "due": due, "covers": covers})
        if any(sides.values()):
            rows.append({**fitted, "origin": lines.origin(fitted, older)})
    return rows, notes


def _only(raw: Record, rows: Sequence[Record]) -> Record:
    """Claude's answers without the lines that lost every quote. Their passages are listed as set aside."""
    kept = {row["id"] for row in rows}
    lost = [item_id for row in raw["rows"] if row["id"] not in kept for ids in SIDES.values() for item_id in row[ids]]
    plan = {**raw["plan"], "not_used": [*raw["plan"]["not_used"], *({"item_id": i, "reason": NO_QUOTE} for i in lost)]}
    return {**raw, "rows": [row for row in raw["rows"] if row["id"] in kept], "plan": plan}


def _contract_places(sources: Sequence[Record]) -> set[tuple[int, str]]:
    return {(s["page"], s["quote"]) for s in sources if s["doc"] == "contract"}


def _is_clash(problem: Record) -> bool:
    """True when two contract pages disagree with each other."""
    disagrees = problem["kind"] == "conflict" and problem["level_rule"] in CLASH_RULES
    return disagrees and len(_contract_places(problem["sources"])) > 1


def _shows(row: Record, clash: Record) -> bool:
    """A row shows the clash when at least two of the pages that disagree are its own."""
    own, disputed = ({page for page, _ in _contract_places(sources)} for sources in (row["signed"], clash["sources"]))
    return len(own & disputed) > 1


def _with_clash(row: Record, problems: Sequence[Record]) -> Record:
    """Mark a row whose own pages show a clash between two contract pages."""
    clashes = any(_is_clash(p) and _shows(row, p) for p in problems if p["id"] in row["problems"])
    return {**row, "trail": "contradicts"} if clashes else row


def _link(rows: Sequence[Record], problems: Sequence[Record]) -> list[Record]:
    """Put each problem on the rows that wait for it."""
    linked = [{**row, "problems": [p["id"] for p in problems if row["id"] in p["requirement_ids"]]} for row in rows]
    return [_with_clash(row, problems) for row in linked]


# Ids, highlights and pictures


def _numbered(lines: Sequence[Record], start: str, problem_ids: Mapping[str, str],
              old: Sequence[Record] = ()) -> list[Record]:
    """Lines count from 1 inside their requirement, so R07.3 is the third line of R07. A line read before keeps its id."""
    ids = checks.keep_ids(lines, old, f"{start}.", digits=1)
    return [{**line, "id": ids[line["id"]], "problems": [problem_ids[p] for p in line["problems"]]} for line in lines]


def _line_ids(groups: Sequence[Record]) -> list[str]:
    return [line["id"] for one in groups for line in one["lines"]]


def _rename(grouped: grouping.Grouped, problems: Sequence[Record], old: Findings | None) -> tuple[Record, dict[str, str]]:
    """Give everything its lasting id. Returns the requirements and terms, then the lasting id of each earlier one."""
    old_rows = [r.to_json() for r in old.requirements] if old else []
    old_problems = [p.to_json() for p in old.problems] if old else []
    old_lines = {row["id"]: row["lines"] for row in old_rows}
    row_ids = checks.keep_ids(grouped.requirements, old_rows, "R")
    problem_ids = checks.keep_ids(problems, old_problems, "P")
    rows = [
        {**r, "id": row_ids[r["id"]], "problems": [problem_ids[p] for p in r["problems"]],
         "depends_on": [row_ids[d] for d in r["depends_on"] if d in row_ids],
         "lines": _numbered(r["lines"], row_ids[r["id"]], problem_ids, old_lines.get(row_ids[r["id"]], ()))}
        for r in grouped.requirements
    ]
    terms = [{**term, "lines": _numbered(term["lines"], f"T{n}", problem_ids)} for n, term in enumerate(grouped.terms, 1)]
    line_ids = zip(_line_ids([*grouped.requirements, *grouped.terms]), _line_ids([*rows, *terms]), strict=True)
    return {"requirements": rows, "terms": terms}, {**row_ids, **dict(line_ids), **problem_ids}


def _where(names: Mapping[str, str], terms: Sequence[Record]) -> dict[str, str]:
    """Where each line ended up, for a reader: in a requirement, or in a group of standing rules."""
    groups = {f"T{n}": f'the standing rules under "{term["text"]}"' for n, term in enumerate(terms, 1)}
    return {name: groups.get(place, place) for name, now in names.items() for place in [now.split(".")[0]]}


def _in_final_numbers(raw: Record, notes: Sequence[Record], names: Mapping[str, str], terms: Sequence[Record]) -> Record:
    """What Claude said about its own work, with the numbers a reader knows. A dropped problem has none."""
    places, aside, asked = _where(names, terms), raw["plan"]["not_used"], raw["found"]["checks"]
    return {
        "not_used": [{**one, "reason": wording.with_final_numbers(one["reason"], places)} for one in aside],
        "checks": [{**one, "problem_ids": [names[i] for i in one["problem_ids"] if i in names]} for one in asked],
        "changes": [{**note, "id": names.get(note["id"], note["id"])} for note in notes],
    }


def _find_places(folder: DealFolder, deal: Deal, sources: Sequence[Record], copied: Scans) -> dict[tuple, Record]:
    """Where every quote sits on its page, and its cells when it comes from a table. Each quote is looked up once,
    first in the page's own words."""
    wanted = sorted({(s["doc"], s["page"], s["quote"]) for s in sources})

    def look(key: tuple[str, int, str]) -> Record:
        role, page, quote = key
        doc, copied_lines = deal.document(role), copied.pages.get(f"{role}-{page}", ())
        if spots := documents.quote_spots(folder.pdf(doc), page - doc.first_page, quote):
            return {"boxes": documents.line_boxes(spots), "rows": cells.rows(quote, spots)}
        return {"boxes": scans.quote_boxes(copied_lines, quote), "rows": ()}

    return {key: look(key) for key in wanted}


def _with_places_of_quotes(record: Record, places: Mapping[tuple, Record]) -> Record:
    def mark(source: Record) -> Record:
        return {**source, **places.get((source["doc"], source["page"], source["quote"]), {"boxes": (), "rows": ()})}

    marked = {key: [mark(s) for s in record[key]] for key in ("sources", *SIDES) if key in record}
    if "lines" in record:
        marked["lines"] = [_with_places_of_quotes(line, places) for line in record["lines"]]
    if record.get("due", {}).get("source"):
        marked["due"] = {**record["due"], "source": mark(record["due"]["source"])}
    return {**record, **marked}


def _all_sources(records: Sequence[Record]) -> list[Record]:
    listed = [s for r in records for key in ("sources", *SIDES) for s in r.get(key, [])]
    return [*listed, *(r["due"]["source"] for r in records if r.get("due", {}).get("source"))]


def _printed(problem: Record) -> list[str]:
    """The amounts of a sum as the pages print them. A part that was worked out is found by the figure it starts from."""
    if problem["amount"] is None:
        return []
    parts = problem["amount_parts"] or [problem["amount"]]
    pairs = zip(parts, problem["amount_working"], strict=True)
    return list(dict.fromkeys(how.split("-")[0] or f"{checks.money(part):.2f}" for part, how in pairs))


def _last_in_row(boxes: Sequence[documents.Box]) -> tuple[documents.Box, ...]:
    """A row that prints the same amount twice, as unit price and as total, is marked at the total only."""
    def same_row(one: documents.Box, other: documents.Box) -> bool:
        return min(one[3], other[3]) - max(one[1], other[1]) > (one[3] - one[1]) / 2

    return tuple(box for box in boxes if not any(same_row(box, other) and other[0] > box[0] for other in boxes))


def _with_places(folder: DealFolder, deal: Deal, problem: Record, copied: Scans) -> Record:
    """Adds where the cited pages print the amounts of the sum."""
    def find(role: str, page: int, amount: str) -> Record:
        doc, copied_lines = deal.document(role), copied.pages.get(f"{role}-{page}", ())
        printed = documents.amount_boxes(folder.pdf(doc), page - doc.first_page, amount)
        boxes = _last_in_row((*printed, *scans.amount_boxes(copied_lines, amount, printed)))
        return {"doc": role, "page": page, "quote": amount, "boxes": boxes}

    cited = dict.fromkeys((source["doc"], source["page"]) for source in problem["sources"])
    places = [find(role, page, amount) for role, page in cited for amount in _printed(problem)]
    return {**problem, "amount_places": [place for place in places if place["boxes"]]}


# The whole run


def _clean(problem: Record) -> Record:
    return {k: v for k, v in problem.items() if k not in ("requirement_ids", "level_rule", "held_back")}


def earlier(folder: DealFolder) -> Findings | None:
    """What the last reading found. Nothing when the deal was never read."""
    try:
        return folder.findings()
    except StoreError:
        return None


def build(folder: DealFolder, deal: Deal, raw: Record, pages: checks.Pages) -> Record:
    """Everything between Claude's answers and findings.json. No network, so it can be run again at any time."""
    rows, row_notes = _rows(raw, pages)
    raw = _only(raw, rows)
    kept, dropped, problem_notes = problems.sort_out(raw["found"]["problems"], raw["verdicts"], pages)
    ranked, held = checks.rank(kept)
    serious = {p["id"] for p in ranked if p["level"] != "note"}
    grouped = grouping.group(_link(rows, ranked), raw["groups"], serious)
    ordered = grouping.in_order(grouped.requirements, raw["order"])
    grouped = replace(grouped, requirements=[_with_clash(row, ranked) for row in ordered])
    named, names = _rename(grouped, ranked, earlier(folder))
    ranked = [{**p, "id": names[p["id"]]} for p in ranked]
    said = _in_final_numbers(raw, [*raw["second_look"], *row_notes, *problem_notes, *grouped.notes], names, named["terms"])
    in_terms = [line for term in named["terms"] for line in term["lines"]]
    sources = _all_sources([*named["requirements"], *in_terms, *ranked])
    pictures.draw(folder, deal, ((source["doc"], source["page"]) for source in sources))
    copied = folder.scans()
    found = _find_places(folder, deal, sources, copied)
    listed = [item for items in raw["items"].values() for item in items]
    return {
        "requirements": [_with_places_of_quotes(row, found) for row in named["requirements"]],
        "terms": [_with_places_of_quotes(term, found) for term in named["terms"]],
        "problems": [_with_places_of_quotes(_with_places(folder, deal, _clean(p), copied), found) for p in ranked],
        "dropped": [{**d, "problem": _clean(d["problem"])} for d in dropped],
        "checks": {
            "coverage": checks.coverage(listed, raw["rows"], said["not_used"]),
            "totals": checks.check_totals(raw["ground"].get("totals", [])),
            "held_back": held,
            "hard_to_read": _hard_to_read(pages),
            "questions_asked": said["checks"],
            "changes": said["changes"],
            "lines": {item["id"]: {**_source(role, item), "text": item["text"]}
                      for role, items in raw["items"].items() for item in items},
        },
    }


def _hard_to_read(pages: checks.Pages) -> dict[str, list[int]]:
    """Pages where Claude could not make out some of the words in a picture."""
    found = {role: [n for n, text in texts.items() if prompts.UNREADABLE in text] for role, texts in pages.items()}
    return {role: numbers for role, numbers in found.items() if numbers}


def _with_pictures(reader: Reader, folder: DealFolder, deal: Deal) -> checks.Pages:
    """The words of every page. The ones that are only in a picture are copied from it first."""
    papers = {doc.role: (folder.pdf(doc), doc.first_page) for doc in deal.documents}
    copied = scans.read(reader.ask, papers)
    folder.save_scans(copied)
    pages = {role: scans.with_words(documents.read_pdf(*paper), role, copied) for role, paper in papers.items()}
    for role, texts in pages.items():
        if not any(text.strip() for text in texts.values()):
            raise documents.DocumentError(f"{papers[role][0].name} has no words in it.")
    return pages


def read_deal(folder: DealFolder, engine: Engine, work: Path, say: Say = print) -> Findings:
    deal, started = folder.deal(), datetime.now().astimezone()
    reader = Reader(engine, work, say)
    pages = _with_pictures(reader, folder, deal)
    copied = folder.scans()
    raw = _read_all(reader, {role: documents.join_pages(text, copied.of(role)) for role, text in pages.items()}, pages)
    run = {
        "engine": engine.name,
        "model": getattr(engine, "model", engine.name),
        "started": started.isoformat(timespec="seconds"),
        "pages": {role: len(text) for role, text in pages.items()},
        "calls": sorted(reader.calls, key=lambda call: call["job"]),
    }
    parts = build(folder, deal, raw, pages)
    return Findings.from_json({"deal": deal.id, "run": run, "ground_rules": raw["ground"], **parts})
