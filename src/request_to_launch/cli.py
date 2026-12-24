"""The ``launch`` command."""

from __future__ import annotations

import argparse
import getpass
import logging
import os
import shlex
import shutil
import sys
from datetime import datetime
from pathlib import Path

from . import connect, dates, engine, pipeline, plan, reports, server, sync, webcopy
from .documents import DocumentError
from .jira import JiraError
from .models import Decisions, Findings, ShapeError
from .morning import counted
from .pictures import PageMissing
from .salesforce import Salesforce, SalesforceError
from .secrets import SecretError
from .store import DECISIONS, DealFolder, StoreError

log = logging.getLogger("launch")
EXPECTED = (engine.EngineError, DocumentError, PageMissing, ShapeError, StoreError, JiraError, SalesforceError,
            SecretError, server.PageError, sync.SyncError, reports.ReportError, dates.DateError)


class _Lines(logging.StreamHandler):
    """Says each line. When the reader has left, as after ``| head``, the rest goes nowhere and the work goes on."""

    def handleError(self, record: logging.LogRecord) -> None:
        if isinstance(sys.exception(), BrokenPipeError):
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        else:
            super().handleError(record)


def talk() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s", handlers=[_Lines(sys.stdout)])
    logging.getLogger("httpx").setLevel(logging.WARNING)


def now() -> datetime:
    return datetime.now().astimezone()


def _show(said: sync.Said) -> int:
    for line in said.lines:
        log.info(line)
    return 0 if said.complete else 1


# Reading and reviewing


def _summary(findings: Findings) -> str:
    levels = [p.level for p in findings.problems]
    cover = findings.checks["coverage"]
    return (
        f"{counted(len(findings.requirements), 'requirement')}. "
        f"{counted(levels.count('before_work'), 'question')} before work starts, "
        f"{levels.count('before_launch')} before launch, {counted(levels.count('note'), 'note')}. "
        f"{cover['in_plan']} of {cover['read']} lines are in the plan, {cover['set_aside']} set aside with a reason, "
        f"{len(cover['missing'])} not placed."
    )


def _read(args: argparse.Namespace) -> int:
    folder = DealFolder(args.deal)
    folder.deal()  # stops here with a clear message when something is wrong with the list of documents
    work, old = args.work or args.deal / "work", pipeline.earlier(folder)
    findings = pipeline.read_deal(folder, engine.pick(args.engine), work, say=log.info)
    folder.save_findings(findings)
    log.info(_summary(findings))
    _take_back(folder, old, findings)
    return 0


def _take_back(folder: DealFolder, old: Findings | None, new: Findings) -> None:
    """Undo each decision whose words changed in this reading, and say which ones."""
    decisions = folder.decisions()
    names = plan.outdated(old, new, decisions) if old else ()
    if not names:
        return
    for name in names:
        decisions = decisions.without_item(name, by="launch read", at=now().isoformat(timespec="seconds"))
    folder.save_decisions(decisions)
    were, words = ("was", "it was") if len(names) == 1 else ("were", "they were")
    log.info("%s %s taken back, because the new reading changed the words %s based on. Decide again on the approval page:",
             counted(len(names), "decision"), were, words)
    titles = {**{row.id: row.text for row in new.requirements}, **{problem.id: problem.title for problem in new.problems}}
    for name in names:
        log.info("  %s", titles[name])


def _own_command() -> str:
    """What starts this tool in a new window. An environment that is switched on in this window is not switched on there."""
    own, found = Path(sys.executable).with_name("launch"), shutil.which("launch")
    return "launch" if found and Path(found) != own else shlex.quote(str(own))


def _start_over(folder: DealFolder) -> None:
    """Open a finished launch with nothing decided. What somebody decided in this folder is never thrown away."""
    kept = folder.path / DECISIONS
    if kept.exists() and (decided := len(folder.decisions().items)):
        raise StoreError(f"{counted(decided, 'item')} {'is' if decided == 1 else 'are'} decided here already. "
                         f"To start over, move {kept} somewhere else first")
    folder.save_decisions(Decisions())


def _check_history(folder: DealFolder) -> None:
    """The page shows what the history of a launch says, so a mistake in it comes up before the page does."""
    if folder.history():
        reports.check(reports.launch_of(folder))


def _review(args: argparse.Namespace) -> int:
    """Show the approval page. The next command on it is typed in a new window, so it needs the whole path of the deal."""
    folder = DealFolder(args.deal.absolute())
    folder.findings()  # stops here with a clear message when the deal has not been read yet
    _check_history(folder)
    if args.from_start:
        _start_over(folder)
    page = server.make(folder, reviewer=args.reviewer, port=args.port, launch=_own_command())
    log.info("The approval page is at http://%s:%s. Press Ctrl+C to stop it.", *page.server_address[:2])
    try:
        page.serve_forever()
    except KeyboardInterrupt:
        log.info("Stopped. Your decisions are saved.")
    finally:
        page.server_close()
    return 0


def _copy(args: argparse.Namespace) -> int:
    """Write the approval page as plain files. A visitor can try every button, and nothing they do is saved."""
    folder = DealFolder(args.deal)
    _check_history(folder)
    log.info("Drawing the pages of the documents. With 160 pages that takes about half a minute.")
    pages = webcopy.write(folder, args.out)
    log.info("The copy is in %s, with %d pages of the documents.", args.out, pages)
    return 0


def _report(args: argparse.Namespace) -> int:
    """Write the project documents. GitHub shows each one as a page."""
    names = reports.write(reports.launch_of(DealFolder(args.deal)), args.out)
    log.info("%d files are in %s. Start with %s.", len(names), args.out, names[0])
    return 0


# Jira and Salesforce


def _ask(question: connect.Question) -> str:
    return getpass.getpass(question.text) if question.hidden else input(question.text)


def _connect(args: argparse.Namespace) -> int:
    """Ask for what is missing, sign in and say what else is needed."""
    connect.fill(args.service, _ask, again=args.again)
    if args.service == "jira":
        lines = connect.jira_lines(connect.open_jira(), make_space=args.make_space)
    else:
        lines = connect.salesforce_lines(connect.open_salesforce())
    return _show(sync.Said(tuple(lines)))


def _salesforce() -> Salesforce | None:
    """Salesforce when it is set up. The plan in Jira works without it."""
    return connect.open_salesforce() if connect.is_set_up("salesforce") else None


def _won(_args: argparse.Namespace) -> int:
    return _show(sync.won(connect.open_salesforce()))


def _send(args: argparse.Namespace) -> int:
    return _show(sync.send(DealFolder(args.deal), connect.open_jira(), _salesforce(), now(), make_deal=args.make_deal))


def _morning(args: argparse.Namespace) -> int:
    """Look at every deal. Trouble with one never holds up the others, and trouble with Salesforce holds up none."""
    jira, sales, trouble, codes = connect.open_jira(), None, "", []
    try:
        sales = _salesforce()
    except SalesforceError as error:
        trouble = str(error)
    for path in args.deals:
        try:
            codes = [*codes, _show(sync.morning(DealFolder(path), jira, sales, now(), trouble=trouble))]
        except EXPECTED as error:
            log.error("Stopped for %s: %s", path, error)
            codes = [*codes, 1]
    return max(codes)


def _record(args: argparse.Namespace) -> int:
    return _show(sync.record(DealFolder(args.deal), connect.open_jira(), now()))


# The command line


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="launch", description="From the customer's request to a passing launch test.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(name: str, run: object, words: str, *, deal: bool = True) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=words, description=words)
        command.set_defaults(run=run)
        if deal:
            command.add_argument("deal", type=Path, help="folder that holds deal.json")
        return command

    joined = add("connect", _connect, "store the sign-in for Jira or Salesforce and check what is missing", deal=False)
    joined.add_argument("service", choices=("jira", "salesforce"))
    joined.add_argument("--again", action="store_true", help="ask for every value again. Enter keeps the one you have")
    joined.add_argument("--make-space", action="store_true", help="make the LAUNCH space in Jira when it is not there")
    add("won", _won, "list the won deals in Salesforce that have no launch plan", deal=False)
    read = add("read", _read, "read the documents of a deal and list requirements and problems")
    read.add_argument("--engine", choices=("command", "api"), default="command", help="how to reach Claude")
    read.add_argument("--work", type=Path, help="where raw answers are saved (default: work/ in the deal folder)")
    review = add("review", _review, "open the approval page on this computer")
    review.add_argument("--port", type=int, default=8765, help="port of the page on this computer (default: 8765)")
    review.add_argument("--from-start", action="store_true",
                        help="open a finished launch with nothing decided, to make every decision yourself")
    review.add_argument("--as", dest="reviewer", default=getpass.getuser().capitalize(), help="name saved with decisions")
    copying = add("copy", _copy, "write the approval page as plain files that anyone can try in a browser")
    copying.add_argument("out", type=Path, help="folder for the files")
    report = add("report", _report, "write the project documents, from the traceability matrix to the closeout")
    report.add_argument("out", type=Path, help="folder for the files")
    sending = add("send", _send, "put the approved plan in Jira and link it to the deal in Salesforce")
    sending.add_argument("--make-deal", action="store_true", help="create the deal in Salesforce when it is not there")
    look = add("morning", _morning, deal=False,
               words="say what is late or at risk today and who has to act, here and on the plan in Jira")
    look.add_argument("deals", type=Path, nargs="+", help="one or more folders that hold a deal.json")
    add("record", _record, "say which launch tests passed and who marked them, here and on the plan in Jira")
    return parser


def main(argv: list[str] | None = None) -> int:
    talk()
    args = _parser().parse_args(argv)
    try:
        return args.run(args)
    except EXPECTED as error:
        log.error("Stopped: %s", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
