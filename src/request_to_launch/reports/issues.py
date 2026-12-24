"""The issue and decision log: what the papers left open, who settled it and what that changed."""

from __future__ import annotations

from ..dates import parse, words
from ..days import Launch
from ..history import Reply
from ..morning import counted
from ..wording import dollars
from . import names, pages
from .markdown import day, paper, table


def _is_note(launch: Launch, name: str) -> bool:
    return launch.problems[name].level == "note"


def _needed(launch: Launch, name: str) -> str:
    """The day an answer was needed. Nothing waits for some questions, so they have none."""
    due = launch.answer_due(name)
    return day(due) if due else "no date"


def _overview(launch: Launch, questions: list[Reply]) -> str:
    rows = [(names.issue_link(launch, reply.id), launch.problems[reply.id].title, launch.who(reply.by),
             _needed(launch, reply.id), day(reply.answered)) for reply in questions]
    return "## Questions\n\n" + table(("", "What was open", "Who answered", "Needed", "Answered"), rows)


def _one(launch: Launch, reply: Reply) -> str:
    """One question in full: what the pages say, what was asked, what came back and what it changed."""
    problem, due, late = launch.problems[reply.id], launch.answer_due(reply.id), launch.days_late(reply.id)
    needed = f", needed by {words(due)}" if due else ""
    when = f"{words(parse(reply.answered))}{needed}{f', {counted(late, 'business day')} late' if late else ''}"
    return "\n\n".join(part for part in (
        f"### {names.issue_heading(launch, reply.id)}",
        f"{problem.detail} See {pages.named(launch.deal, problem.sources)}.",
        f"Question: {problem.question}",
        f"Answer: {reply.text} ({launch.who(reply.by)}, {when})",
        f"Result: {reply.effect}" if reply.effect else "",
    ) if part)


def _notes(launch: Launch, replies: list[Reply]) -> str:
    rows = [(reply.id, launch.problems[reply.id].title, reply.text, launch.who(reply.by), day(reply.answered))
            for reply in replies]
    return f"## Smaller points\n\n{table(('', 'What was open', 'Answer', 'Who answered', 'Answered'), rows)}"


def _changes(launch: Launch) -> str:
    """What was asked for after the contract was signed."""
    if not launch.history.changes:
        return ""
    rows = [(change.id, day(change.asked), launch.who(change.by), change.text,
             f"{names.CHOICE_WORDS[change.choice]}, {launch.who(change.decided_by)}, {day(change.decided)}",
             change.reason, f"{dollars(change.amount)}, {change.signed_in}" if change.amount else "none")
            for change in launch.history.changes]
    head = ("", "Asked", "By", "Change", "Decision", "Why", "Cost")
    return f"## Changes after the contract was signed\n\n{table(head, rows)}"


def _sorted(launch: Launch) -> tuple[list[Reply], list[Reply]]:
    """The questions that had to be settled, and the smaller points."""
    replies = launch.history.replies
    return ([reply for reply in replies if not _is_note(launch, reply.id)],
            [reply for reply in replies if _is_note(launch, reply.id)])


def _late(launch: Launch, questions: list[Reply]) -> int:
    return sum(launch.days_late(reply.id) > 0 for reply in questions)


def outcome(launch: Launch) -> str:
    questions, notes = _sorted(launch)
    return (f"The {len(questions) + len(notes)} points the papers left open, who settled each one and what it changed. "
            f"{counted(_late(launch, questions), 'answer')} came later than needed.")


def _count(launch: Launch, questions: list[Reply], notes: list[Reply]) -> str:
    asked = words(parse(min(reply.asked for reply in launch.history.replies)))
    return (f"A side-by-side review of the papers found {len(questions) + len(notes)} open points. "
            f"{len(questions)} are questions that would have held up the work or the launch, and {len(notes)} are smaller. "
            f"All of them went out on {asked}. {_late(launch, questions)} of the {len(questions)} answers came later than "
            f"needed.")


def write(launch: Launch) -> str:
    questions, notes = _sorted(launch)
    return paper("Issue and decision log", names.header(launch), _count(launch, questions, notes),
                 _overview(launch, questions), _changes(launch), "## The questions in full",
                 *(_one(launch, reply) for reply in questions), _notes(launch, notes))
