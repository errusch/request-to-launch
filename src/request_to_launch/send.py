"""Puts the approved plan into Jira. Running it again only sends what changed."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import batched

from . import comments, dates
from .jira import BATCH, Issue, Jira, JiraError, bold, bullets, document, link, paragraph, quote
from .models import Deal, Decisions, Line, Sent, Source, replace
from .morning import counted
from .plan import ASK_WORDS, DOC_WORDS, Amendment, PlanItem, fingerprint, label, left_mark, questions_in

log = logging.getLogger("launch")

SPACE_KEY = "LAUNCH"
SPACE_NAME = "Launch plans"
EPIC = "EPIC"
NEW = "NEW-"  # starts the name of a task Jira has made but that is not matched to its plan item yet
SUMMARY_LIMIT = 254
LOOK_PAUSES = (0, 5, 15)  # seconds before each look for items Jira has just made
EPIC_FIELDS = ("summary", "description", "labels")
TASK_FIELDS = (*EPIC_FIELDS, "duedate", "parent")
FIXED_FIELDS = ("project", "issuetype", "parent")  # set once, never changed by an update
PLAN_ID = re.compile(r"[RP]\d+")
OWN_LABEL = re.compile(r"rtl-.*|owner-.*|requirement|question|date-planned|waiting|needs-amendment")
NOT_SEEN = "Jira does not show it yet. Wait a few minutes, then send the plan again."
PARTLY = "It is in Jira, but"  # starts the reason when the task is there and only a link or a comment is missing


@dataclass(frozen=True)
class SendReport:
    """What one send did, by item id. Each failure is an item id and the reason."""

    created: tuple[str, ...] = ()
    updated: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()
    taken_out: tuple[str, ...] = ()
    failed: tuple[tuple[str, str], ...] = ()
    epic_url: str = ""


def page_url(deal: Deal, source: Source) -> str:
    """The document, opened at the page of the quote. One with an address of its own is counted from its first page."""
    own = next((doc for doc in deal.documents if doc.role == source.doc and doc.url), None)
    return f"{own.url}#page={source.page - own.first_page + 1}" if own else f"{deal.source_url}#page={source.page}"


def _paper(deal: Deal, role: str) -> str:
    """What this deal calls the document, like "City staff report"."""
    if deal.has(role):
        return deal.document(role).label
    return f"{DOC_WORDS[role][0].upper()}{DOC_WORDS[role][1:]}"


def _short(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= SUMMARY_LIMIT else f"{line[:SUMMARY_LIMIT - 3].rstrip()}..."


def _labels(item: PlanItem, deal: Deal) -> list[str]:
    extra = {"date-planned": item.due_origin == "planned", "waiting": item.state == "waiting",
             "needs-amendment": item.unsigned}
    return [label(deal.id, item.id), item.kind, f"owner-{item.owner}", *(name for name, on in extra.items() if on)]


def _line(name: str, text: str | None) -> dict:
    return paragraph(bold(f"{name}: "), text) if text else {}


def _due_words(item: PlanItem) -> str:
    if not item.due:
        return f"No date yet. {item.due_reason}."
    return f"{dates.words(dates.parse(item.due))}. {item.due_reason}."


def _owner_words(item: PlanItem) -> str:
    words = f"{ASK_WORDS['customer']} and {ASK_WORDS['vendor']}" if item.owner == "both" else ASK_WORDS[item.owner]
    return f"{words[0].upper()}{words[1:]}"


def _evidence(item: PlanItem, deal: Deal) -> list[dict]:
    """The exact words, each followed by a link to its page. Table rows keep their cells apart."""
    seen = {(s.doc, s.page, s.quote): s for s in item.sources}
    blocks = []
    for source in seen.values():
        name = f"{_paper(deal, source.doc)}, page {source.page}"
        words = [" | ".join(row) for row in source.rows] or [source.quote]
        blocks = [*blocks, quote(*words), paragraph(link(name, page_url(deal, source)))]
    return blocks


def _checklist_line(line: Line, deal: Deal) -> list[str | dict]:
    """One line of a requirement, with a link to every page it rests on."""
    places = {(s.doc, s.page): s for s in line.sources}
    links = [link(f"{_paper(deal, doc)} page {page}", page_url(deal, source)) for (doc, page), source in places.items()]
    parts = [part for number, one in enumerate(links) for part in ([", ", one] if number else [one])]
    return [bold(f"{line.id} "), f"{line.text} (", *parts, ")"]


def _proof(item: PlanItem, deal: Deal) -> list[dict]:
    """One line shows its exact words. Several lines become a list, because the quotes would fill the task."""
    if len(item.lines) < 2:
        return _evidence(item, deal)
    return [paragraph(bold("What it covers")), bullets(_checklist_line(line, deal) for line in item.lines)]


def _amendment(item: PlanItem, amendment: Amendment) -> dict:
    """Which answer changes the contract, and whether the amendment for it is signed."""
    own = item.kind == "question"
    changes = f"{'This answer' if own else f'The answer to {amendment.question}'} changes the contract."
    if amendment.signed_on:
        return paragraph(f"{changes} The amendment was signed on {dates.words(dates.parse(amendment.signed_on))}.")
    return paragraph(f"{changes} It needs a signed amendment." if own else f"It waits for a signed amendment. {changes}")


def _question(words: str) -> dict:
    """The words to answer. Several questions about one subject become a list."""
    each = questions_in(words)
    return paragraph(words) if len(each) == 1 else bullets([part] for part in each)


def _description(item: PlanItem, deal: Deal) -> dict:
    amendments = [_amendment(item, amendment) for amendment in item.amendments]
    if item.kind == "question":
        return document([
            _question(item.question or ""),
            _line("Answer", item.answer), _line("Answered by", item.answered_by), *amendments,
            *([] if item.answer else [_line("Who answers", _owner_words(item))]),
            _line("Answer needed by", _due_words(item)), *_evidence(item, deal)])
    test = re.sub(r"^passes when:?\s+", "", item.test or "", flags=re.IGNORECASE)
    return document([
        *(_line("It waits for a decision on", title) for title in item.undecided), *amendments,
        _line("Owner", _owner_words(item)), _line("Role", item.owner_role),
        _line("Passes when", test), _line("Keep", item.evidence),
        _line("Signed off by", item.accepted_by or "Not named in the documents"), _line("Customer supplies", item.needs),
        _line("Due", _due_words(item)), *_proof(item, deal)])


def fields_for(item: PlanItem, deal: Deal, epic_key: str, type_id: str, space_key: str = SPACE_KEY) -> dict:
    """The Jira fields of one task."""
    return {
        "project": {"key": space_key}, "issuetype": {"id": type_id}, "parent": {"key": epic_key},
        "summary": _short(f"{item.id} {item.title}"), "labels": _labels(item, deal),
        "description": _description(item, deal), **({"duedate": item.due} if item.due else {}),
    }


def _epic_fields(deal: Deal, events: Mapping[str, str], deal_url: str, type_id: str, space_key: str) -> dict:
    planned = [_line(name, dates.words(dates.parse(events[event])))
               for event, name in dates.PLAN_NAMES.items() if event in events]
    ours = [paragraph("Our plan dates, set on the approval page.")] if planned else []
    return {
        "project": {"key": space_key}, "issuetype": {"id": type_id}, "summary": _short(f"{deal.title}: launch plan"),
        "labels": [label(deal.id, EPIC)],
        "description": document([
            _line("Customer", deal.customer), _line("Vendor", deal.vendor), *ours, *planned,
            paragraph(link("Deal in Salesforce", deal_url)) if deal_url else {},
            paragraph("Built from the ", link("documents of this deal", deal.source_url), ".")]),
    }


@dataclass(frozen=True)
class _Run:
    """Where one send stands. Every step returns a new one."""

    jira: Jira
    deal: Deal
    save: Callable[[Decisions], object]
    now: str
    space_key: str
    decisions: Decisions
    deal_url: str = ""
    epic_key: str = ""
    task_type: str = ""
    found: Mapping[str, Issue] = field(default_factory=dict)  # by item id
    report: SendReport = SendReport()

    def noted(self, **more: Iterable) -> _Run:
        lists = {name: (*getattr(self.report, name), *rows) for name, rows in more.items()}
        return replace(self, report=replace(self.report, **lists))

    def stored(self, sent: Mapping[str, Sent]) -> _Run:
        """Remember keys and write them to disk at once. A new task loses its NEW- entry once it is matched."""
        every = {**self.decisions.sent, **sent}
        matched = {entry.id for name, entry in every.items() if not name.startswith(NEW)}
        kept = {name: entry for name, entry in every.items() if not (name.startswith(NEW) and entry.id in matched)}
        decisions = replace(self.decisions, sent=kept)
        self.save(decisions)
        return replace(self, decisions=decisions)

    def look(self, item_ids: Iterable[str], known_ids: Iterable[str]) -> dict[str, Issue]:
        by_label = {label(self.deal.id, item_id): item_id for item_id in item_ids}
        found = self.jira.find(self.space_key, by_label, known_ids)
        return {by_label[name]: issue for name, issue in found.items()}

    def look_again(self, item_ids: Sequence[str], known_ids: Sequence[str], expected: int) -> dict[str, Issue]:
        """Look a few times, because Jira can take a moment to show new items."""
        found: dict[str, Issue] = {}
        for pause in LOOK_PAUSES:
            if pause:
                self.jira.sleep(pause)
            found = self.look(item_ids, known_ids)
            if len(found) >= expected:
                break
        return found

    def fields(self, item: PlanItem) -> dict:
        return fields_for(item, self.deal, self.epic_key, self.task_type, self.space_key)

    def record(self, item: PlanItem, key: str, issue_id: str, saved: Sent) -> Sent:
        """The mark stays empty until the links are in place, so a crash in between is repaired next time."""
        linked = bool(_before(item) or saved.after)
        return Sent(key=key, at=self.now, id=issue_id, mark="" if linked else item.mark(), proof=item.proof(),
                    changed=self.now if saved.is_new(item.proof()) else saved.changed, after=saved.after)


def _check_fields(jira: Jira, space_key: str, name: str, type_id: str, needed: tuple[str, ...]) -> None:
    missing, extra = jira.missing_fields(space_key, type_id, needed)
    where = f"In Jira open the {space_key} space, then Space settings, Work types, {name}"
    if "duedate" in missing:
        raise JiraError(f"{name} has no Due date field. {where}. Drag in Due date, choose Save changes, then send again.")
    if missing:
        raise JiraError(f"{name} has no field for {', '.join(missing)}. {where}. Add it, save, then send again.")
    if extra:
        raise JiraError(f"{name} insists on fields this tool does not fill in: {', '.join(extra)}. {where}. "
                        "Make them optional, save, then send again.")


def check_space(jira: Jira, space_key: str) -> dict[str, str]:
    """Stop before anything is sent when the space cannot hold the plan."""
    if jira.space(space_key) is None:
        jira.me()  # an expired token can also look like a missing space, and this call says so
        raise JiraError(f"There is no {space_key} space that this account can see. To make it, run: "
                        f"launch connect jira --make-space. Or in Jira choose Spaces, Create space, Kanban, "
                        f"Team-managed, name it {SPACE_NAME} with the key {space_key}, then send again.")
    types = jira.work_types(space_key)
    if absent := [name for name in ("Epic", "Task") if name not in types]:
        raise JiraError(f"The {space_key} space has no work type {' or '.join(absent)}. In Jira open Space settings, "
                        "Work types, add it, then send again.")
    _check_fields(jira, space_key, "Epic", types["Epic"], EPIC_FIELDS)
    _check_fields(jira, space_key, "Task", types["Task"], TASK_FIELDS)
    return types


def _make_epic(run: _Run, fields: dict) -> tuple[str, str]:
    try:
        made = run.jira.create(fields)
        return made.key, made.id
    except JiraError as error:
        if not error.unsure:
            raise
        found = run.look_again([EPIC], [], 1).get(EPIC)
        if found is None:
            raise
        return found.key, found.id


def _with_epic(run: _Run, type_id: str) -> _Run:
    """Make the epic, or bring its dates and its link to the deal up to date."""
    fields = _epic_fields(run.deal, run.decisions.events, run.deal_url, type_id, run.space_key)
    mark, saved, there = fingerprint(fields), run.decisions.sent.get(EPIC), run.found.get(EPIC)
    key, issue_id = (there.key, there.id) if there else _make_epic(run, fields)
    if there and (saved is None or saved.mark != mark):
        run.jira.update(key, {name: fields[name] for name in ("summary", "description")})
    if saved is None or (saved.key, saved.mark) != (key, mark):
        run = run.stored({EPIC: Sent(key=key, at=run.now, id=issue_id, mark=mark)})
    return replace(run, epic_key=key, report=replace(run.report, epic_url=run.jira.browse(key)))


def _remember(run: _Run, item: PlanItem, there: Issue, saved: Sent | None, done: str) -> _Run:
    """Say on the task what its new text alone does not, then save it as sent. A comment that failed is tried again."""
    saved = saved or Sent(there.key, "")
    stood, is_new_test = saved.mark.partition("-")[0], saved.is_new(item.proof())
    news = comments.in_plan(item, stood=stood, closed=there.done, is_new_test=is_new_test)
    try:
        if news:
            run.jira.comment(there.key, news)
    except JiraError as error:
        return run.noted(failed=[(item.id, f"{PARTLY} the comment about what changed is missing. {error}")])
    return run.stored({item.id: run.record(item, there.key, there.id, saved)}).noted(**{done: [item.id]})


def _create_batch(run: _Run, items: Sequence[PlanItem]) -> _Run:
    try:
        made, errors = run.jira.create_many([run.fields(item) for item in items])
        expected = len(made)
    except JiraError as error:
        if not error.unsure:
            return run.noted(failed=[(item.id, str(error)) for item in items])
        made, errors, expected = [], [], len(items)
    if made:
        run = run.stored({f"{NEW}{new.id}": Sent(key=new.key, at=run.now, id=new.id) for new in made})
    found = run.look_again([item.id for item in items], [new.id for new in made], expected) if expected else {}
    missing = [item.id for item in items if item.id not in found]
    reasons = errors if len(errors) == len(missing) else ["; ".join([*errors, NOT_SEEN])] * len(missing)
    run = run.noted(failed=zip(missing, reasons, strict=True))
    for item in items:
        if item.id in found:
            run = _remember(run, item, found[item.id], None, "created")
    return run


def _update(run: _Run, item: PlanItem) -> _Run:
    there = run.found[item.id]
    fields = {name: value for name, value in run.fields(item).items() if name not in FIXED_FIELDS}
    by_hand = [name for name in there.labels if not OWN_LABEL.fullmatch(name)]
    try:
        run.jira.update(there.key, {"duedate": None, **fields, "labels": [*fields["labels"], *by_hand]})
    except JiraError as error:
        return run.noted(failed=[(item.id, str(error))])
    return _remember(run, item, there, run.decisions.sent.get(item.id), "updated")


def _before(item: PlanItem) -> tuple[str, ...]:
    """The questions and requirements that hold this one back."""
    return *item.waits_for, *item.comes_after


def _first(run: _Run, item: PlanItem) -> tuple[str, ...]:
    """The tasks in Jira that have to be finished before this one."""
    return tuple(run.decisions.sent[name].key for name in item.comes_after if name in run.decisions.sent)


def _link(run: _Run, item: PlanItem, names: Iterable[str]) -> _Run:
    """Tie a requirement to what blocks it, then mark it as fully sent. What is not in Jira yet is linked later.
    When the order has changed, the old links go. Links that people made stay."""
    sent, first = run.decisions.sent, _first(run, item)
    try:
        for name in names:
            if name in sent:
                run.jira.link_blocks(sent[name].key, sent[item.id].key)
        if old := set(sent[item.id].after) - set(first):
            run.jira.unlink(sent[item.id].key, old)
    except JiraError as error:
        reason = f"{PARTLY} not linked to what blocks it. {error}"
        return run.stored({item.id: replace(sent[item.id], mark="")}).noted(failed=[(item.id, reason)])
    return run.stored({item.id: replace(sent[item.id], mark=item.mark(), after=first)})


def _link_all(run: _Run, items: Iterable[PlanItem], same: Iterable[PlanItem]) -> _Run:
    """Link what was just sent. Work that did not change is linked too when something that blocks it was sent."""
    touched = {*run.report.created, *run.report.updated}
    there = {*touched, *(item.id for item in same)}
    held_back = [(item, names) for item in items if item.id in there
                 and ((names := [name for name in _before(item) if touched & {item.id, name}])
                      or set(run.decisions.sent[item.id].after) - set(_first(run, item)))]
    if held_back:
        them = "it" if len(held_back) == 1 else "them"
        log.info("Linking %s to what blocks %s.", counted(len(held_back), "task"), them)
    for item, names in held_back:
        run = _link(run, item, names)
    return run


def _take_out(run: _Run, item_id: str) -> _Run:
    """Say on the task that it left the plan, and why. The task itself stays."""
    saved, choice = run.decisions.sent[item_id], run.decisions.items.get(item_id)
    try:
        if there := run.found.get(item_id):
            run.jira.comment(there.key, comments.left_plan(choice, closed=there.done))
    except JiraError as error:
        return run.noted(failed=[(item_id, f"{PARTLY} the comment that it left the plan is missing. {error}")])
    return run.stored({item_id: replace(saved, at=run.now, mark=left_mark(choice))}).noted(taken_out=[item_id])


def _from_elsewhere(run: _Run, in_plan: Collection[str]) -> tuple[_Run, list[str]]:
    """Tasks that another copy of this plan has put under the epic. Those that this plan leaves out have to say so.

    This comes before the epic is saved here, so a send that stops halfway looks for them again."""
    own = re.compile(rf"{re.escape(label(run.deal.id, ''))}-([rp]\d+)")
    there = {match[1].upper(): issue for issue in run.jira.issues_under(run.found[EPIC].key) for name in issue.labels
             if (match := own.fullmatch(name))}
    others = {name: issue for name, issue in there.items() if name not in in_plan}
    run = replace(run, found={**run.found, **others})
    return run.stored({name: Sent(key=issue.key, at=run.now, id=issue.id) for name, issue in others.items()}), list(others)


def _is_unchanged(run: _Run, item: PlanItem) -> bool:
    saved = run.decisions.sent.get(item.id)
    return saved is not None and (saved.key, saved.mark) == (run.found[item.id].key, item.mark())


def send_plan(jira: Jira, deal: Deal, items: Iterable[PlanItem], decisions: Decisions, save: Callable[[Decisions], object],
              now: str, *, deal_url: str = "", space_key: str = SPACE_KEY) -> tuple[Decisions, SendReport]:
    """Bring Jira in line with the plan. Creates and updates tasks, never deletes or finishes one."""
    items = tuple(items)
    in_plan = {item.id for item in items}
    gone = [name for name, sent in decisions.sent.items()
            if name not in in_plan and PLAN_ID.fullmatch(name) and sent.mark != left_mark(decisions.items.get(name))]
    types = check_space(jira, space_key)
    run = _Run(jira, deal, save, now, space_key, decisions, deal_url, task_type=types["Task"])
    wanted = [EPIC, *(item.id for item in items), *gone]
    known = [sent.id for name, sent in decisions.sent.items() if name in wanted or name.startswith(NEW)]
    run = replace(run, found=run.look(wanted, known))
    if EPIC in run.found and EPIC not in decisions.sent:
        run, others = _from_elsewhere(run, in_plan)
        gone = list(dict.fromkeys([*gone, *others]))
    run = _with_epic(run, types["Epic"])

    same = [item for item in items if item.id in run.found and _is_unchanged(run, item)]
    changed = [item for item in items if item.id in run.found and item not in same]
    if new := [item for item in items if item.id not in run.found]:
        log.info("Adding %s to Jira.", counted(len(new), "task"))
    for batch in batched(new, BATCH):
        run = _create_batch(run, batch)
    if changed:
        log.info("Updating %s in Jira.", counted(len(changed), "task"))
    for item in changed:
        run = _update(run, item)
    run = _link_all(run, items, same)
    for item_id in gone:
        run = _take_out(run, item_id)
    return run.decisions, run.noted(unchanged=[item.id for item in same]).report
