"""Keeps Jira and Salesforce in step with the approved plan: the send, the morning look and the launch record."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime

from . import dates, plan
from . import morning as am
from .checks import money
from .jira import Issue, Jira, bold, bullets, document, link, paragraph
from .models import Board, Decisions, Findings, Progress, Sent
from .salesforce import DealStatus, Salesforce, SalesforceError, WonDeal
from .send import EPIC, PARTLY, SPACE_KEY, SendReport, send_plan
from .store import DealFolder

NOTE, RECORD = "NOTE", "RECORD"  # the two comments this tool keeps on the epic
NO_SALESFORCE = "Salesforce is not connected, so the deal there did not change. Run: launch connect salesforce"
NO_DEAL = "The plan is not linked to a deal in Salesforce yet. Send it again to link it."
NOT_CHANGED = "The deal in Salesforce did not change."


class SyncError(Exception):
    """This step has to wait. The text says what to do first."""


@dataclass(frozen=True)
class Said:
    """What a step did, in lines to read."""

    lines: tuple[str, ...]
    complete: bool = True


@dataclass(frozen=True)
class _Look:
    """The plan next to what Jira says about it now."""

    tasks: tuple[am.Task, ...]
    decisions: Decisions
    epic_key: str
    to_settle: int
    undecided: tuple[str, ...]  # one sentence for requirements and one for questions, when any are left

    def on(self, today: date) -> am.Morning:
        work_start = self.decisions.events.get("work_start")
        started = bool(work_start) and dates.parse(work_start) <= today
        return am.check(self.tasks, today, work_started=started, undecided=self.undecided)


# Reading


def _progress(jira: Jira, issues: Iterable[Issue]) -> dict[str, Progress]:
    """How far each item is, by its key. Who marked it done comes from the item's own history."""
    issues = tuple(issues)
    done = [issue.id for issue in issues if issue.done]
    marked = jira.done_by(done, jira.done_statuses(SPACE_KEY)) if done else {}
    return {i.key: Progress(i.done, i.started, *marked.get(i.id, (None, None))) for i in issues}


def _undecided(findings: Findings, decisions: Decisions) -> tuple[str, ...]:
    """What nobody has decided yet. An item that was sent and then undone still has its task, so Jira is not named."""
    rows = sum(row.id not in decisions.items for row in findings.requirements)
    questions = sum(p.id not in decisions.items for p in findings.problems if p.level != "note")
    counts = [(rows, "requirement"), (questions, "question")]
    return tuple(f"{number} {noun} is not decided yet, so it is not in the plan." if number == 1 else
                 f"{number} {noun}s are not decided yet, so they are not in the plan." for number, noun in counts if number)


def _look(folder: DealFolder, jira: Jira, now: datetime) -> _Look:
    findings, decisions = folder.findings(), folder.decisions()
    epic = decisions.sent.get(EPIC)
    if epic is None:
        raise SyncError(f"This plan is not in Jira yet. Run: launch send {folder.path}")
    progress = _progress(jira, jira.issues_under(epic.key))
    seen = {name: progress[sent.key] for name, sent in decisions.sent.items() if sent.key in progress}
    folder.save_board(Board(at=now.isoformat(timespec="seconds"), site=jira.site, items=seen))
    tasks = am.tasks_from(plan.build(findings, decisions), decisions.sent, progress)
    return _Look(tasks, decisions, epic.key, len(plan.to_settle(findings, decisions)), _undecided(findings, decisions))


# Writing


def _write_note(folder: DealFolder, jira: Jira, look: _Look, name: str, body: dict, now: datetime, mark: str) -> None:
    """Keep one comment on the epic. It is rewritten while the mark stays the same, and a new mark starts a new one."""
    known = look.decisions.sent.get(name)
    comment_id = jira.comment(look.epic_key, body, known.id if known and known.mark == mark else None)
    kept = Sent(key=look.epic_key, at=now.isoformat(timespec="seconds"), id=comment_id, mark=mark)
    folder.save_sent(look.decisions.with_sent(name, kept))


def _note(seen: am.Morning, title: str, jira: Jira) -> dict:
    def row(line: am.Line) -> tuple[str | dict, ...]:
        place = link(line.key, jira.browse(line.key)) if line.key else "not in Jira yet"
        return bold(f"{line.when}: "), f"{line.what} (", place, f"). {line.call()}"

    return document([paragraph(bold(am.heading(seen, title))), bullets(map(row, seen.lines)),
                     *map(paragraph, am.closing(seen))])


def _tell_salesforce(sales: Salesforce | None, deal_id: str | None, seen: am.Morning, look: _Look, jira: Jira) -> Said:
    """Show the state of the plan on the deal. The date is the earliest one at risk, with who has to act on that date.

    Jira is up to date by then, so a refusal is one more line to read. It never hides the others.
    """
    if sales is None:
        return Said((NO_SALESFORCE,))
    if deal_id is None:
        return Said((NO_DEAL,))
    first = seen.soonest
    try:
        sales.update_deal(deal_id, DealStatus(
            plan_url=jira.browse(look.epic_key), status=seen.status, items_to_settle=look.to_settle,
            next_date=first.due if first else None, who=f"{first.who[0].upper()}{first.who[1:]}" if first else None))
    except SalesforceError as error:
        return Said((f"{NOT_CHANGED} {error}",), complete=False)
    return Said((f"Salesforce: the deal now links to the plan and says {seen.status}.",))


def _deal_id(folder: DealFolder, sales: Salesforce, today: date, make_deal: bool) -> str:
    """The deal in Salesforce. It is only made there when that was asked for."""
    deal = folder.deal()
    known = deal.salesforce_id or sales.find_deal(deal)
    if known is None and not make_deal:
        raise SyncError(f"Salesforce has no deal called {deal.title} for {deal.customer}. Put its id in deal.json as "
                        "salesforce_id, or add --make-deal to create it there as won.")
    deal_id = known or sales.find_or_make_deal(deal, today.isoformat())
    if deal_id != deal.salesforce_id:
        folder.save_salesforce_id(deal_id)
    return deal_id


# The steps


def _sent_lines(report: SendReport) -> list[str]:
    counts = [(report.created, "added"), (report.updated, "updated"), (report.unchanged, "unchanged"),
              (report.taken_out, "no longer in the plan")]
    said = ", ".join(f"{len(ids)} {word}" for ids, word in counts if ids) or "nothing sent"
    return [f"Jira: {said}. {report.epic_url}",
            *(f"{'Only partly sent' if reason.startswith(PARTLY) else 'Not sent'}: {name}. {reason}"
              for name, reason in report.failed)]


def send(folder: DealFolder, jira: Jira, sales: Salesforce | None, now: datetime, *, make_deal: bool = False) -> Said:
    """Bring Jira in line with the approved plan, then show it on the deal in Salesforce."""
    decisions = folder.decisions()
    items = plan.build(folder.findings(), decisions)
    if not items:
        raise SyncError(f"Nothing is approved yet. Decide on the approval page first: launch review {folder.path}")
    deal_id = _deal_id(folder, sales, now.date(), make_deal) if sales else None
    deal_url = sales.browse(deal_id) if sales else ""
    at = now.isoformat(timespec="seconds")
    report = send_plan(jira, folder.deal(), items, decisions, folder.save_sent, at, deal_url=deal_url)[1]
    look = _look(folder, jira, now)
    seen = look.on(now.date())
    told = _tell_salesforce(sales, deal_id, seen, look, jira)
    undated = [seen.undated] if seen.undated else []
    return Said((*_sent_lines(report), *look.undecided, *am.out_of_order(look.tasks), *undated, *told.lines),
                complete=told.complete and not report.failed)


def morning(folder: DealFolder, jira: Jira, sales: Salesforce | None, now: datetime, *, trouble: str = "") -> Said:
    """What is late or at risk today and who has to act, on the epic and on the deal.

    ``trouble`` is why Salesforce did not let this tool in, when it is set up. The note does not wait for it.
    """
    deal, look = folder.deal(), _look(folder, jira, now)
    seen = look.on(now.date())
    _write_note(folder, jira, look, NOTE, _note(seen, deal.title, jira), now, mark=now.date().isoformat())
    told = (Said((f"{NOT_CHANGED} {trouble}",), complete=False) if trouble
            else _tell_salesforce(sales, deal.salesforce_id, seen, look, jira))
    return Said((*am.note(seen, deal.title), *told.lines), told.complete)


def record(folder: DealFolder, jira: Jira, now: datetime) -> Said:
    """Which launch tests passed, who marked them and what is still open. One comment, kept up to date."""
    look = _look(folder, jira, now)
    first, *rest = am.launch_record(look.tasks, look.undecided).text()
    body = document([paragraph(bold(first)), bullets((line,) for line in rest)])
    _write_note(folder, jira, look, RECORD, body, now, mark=RECORD)
    return Said((first, *rest))


def _won_line(deal: WonDeal) -> str:
    customer = f" for {deal.account}" if deal.account else ""
    amount = f", ${money(deal.amount):,.2f}" if deal.amount else ""
    return f"{deal.name}{customer}{amount}, closed {deal.close_date} ({deal.id})"


def won(sales: Salesforce) -> Said:
    """Won deals that nobody has made a launch plan for."""
    deals = sales.won_without_plan()
    if not deals:
        return Said(("No won deal is waiting for a launch plan.",))
    count = "1 won deal has" if len(deals) == 1 else f"{len(deals)} won deals have"
    return Said((f"{count} no launch plan yet.", *map(_won_line, deals)))
