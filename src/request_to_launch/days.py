"""How a launch stood on any day, worked out from its history. Every report and chart asks here."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import cached_property

from . import plan
from .checks import money
from .dates import business_days_between, parse
from .history import Aside, Defect, History, Job, Move, Reply, Role, Step
from .models import Answer, Deal, Decision, Decisions, Findings, Problem, Requirement

ANALYST = "Business analyst"  # who keeps the list and the record, and takes no decision for either side
MORNING = "T09:00:00-05:00"
PLAN_STEPS = ("kickoff", "work_start", "testing", "go_live")


@dataclass(frozen=True)
class Try:
    """One time a check was run."""

    on: date
    by: str
    passed: bool


def _as_of(planned: str, moves: Iterable[Move], day: date | None) -> date:
    """A date with the changes that had been decided by that day. Without a day it is the last word."""
    decided = [move.to for move in moves if day is None or parse(move.on) <= day]
    return parse(decided[-1] if decided else planned)


@dataclass(frozen=True)
class Launch:
    """A deal together with everything that happened after it was signed."""

    deal: Deal
    findings: Findings
    history: History

    # Finding things by their id

    @cached_property
    def rows(self) -> dict[str, Requirement]:
        return {row.id: row for row in self.findings.requirements}

    @cached_property
    def problems(self) -> dict[str, Problem]:
        return {problem.id: problem for problem in self.findings.problems}

    @cached_property
    def jobs(self) -> dict[str, Job]:
        return {job.id: job for job in self.history.jobs}

    @cached_property
    def replies(self) -> dict[str, Reply]:
        return {reply.id: reply for reply in self.history.replies}

    @cached_property
    def roles(self) -> dict[str, Role]:
        return {role.id: role for role in self.history.roles}

    @cached_property
    def steps(self) -> dict[str, Step]:
        return {step.id: step for step in self.history.steps}

    @cached_property
    def aside(self) -> dict[str, Aside]:
        return {item.check: item for item in self.history.aside}

    def who(self, role: str) -> str:
        return self.roles[role].name

    def the(self, role: str) -> str:
        """The role in the middle of a sentence."""
        return self.roles[role].said or f"the {self.who(role)}"

    # Tests

    def checks(self, row: str) -> tuple[str, ...]:
        return tuple(line.id for line in plan.lines_of(self.rows[row]))

    def row_of(self, check: str) -> str:
        """The requirement a check belongs to."""
        return next(row for row in self.jobs if check in self.checks(row))

    def needed(self, row: str) -> tuple[str, ...]:
        """The checks a requirement could not be signed off without."""
        return tuple(check for check in self.checks(row) if check not in self.aside)

    @cached_property
    def _tries(self) -> dict[str, tuple[Try, ...]]:
        every = [(check, Try(parse(run.on), run.by, check not in run.failed))
                 for job in self.history.jobs for run in job.runs for check in run.checks or self.needed(job.id)]
        return {name: tuple(tried for check, tried in every if check == name) for name in dict(every)}

    def tries(self, check: str) -> tuple[Try, ...]:
        return self._tries.get(check, ())

    def passed_on(self, row: str) -> date | None:
        """The day the last check that was needed passed."""
        last = [self.tries(check)[-1:] for check in self.needed(row)]
        if not all(tries and tries[0].passed for tries in last):
            return None
        return max(tries[0].on for tries in last)

    def stand(self, row: str, day: date) -> str:
        """Passed, failed (a check waits for its fix), working or waiting."""
        done = self.passed_on(row)
        if done and done <= day:
            return "passed"
        so_far = [[one for one in self.tries(check) if one.on <= day] for check in self.needed(row)]
        if any(tries and not tries[-1].passed for tries in so_far):
            return "failed"
        return "working" if parse(self.jobs[row].began) <= day else "waiting"

    def passed(self, day: date) -> tuple[str, ...]:
        return tuple(row for row in self.jobs if self.stand(row, day) == "passed")

    def planned(self, day: date) -> tuple[str, ...]:
        """What should have passed by then in the first plan. Later changes to the plan do not count."""
        return tuple(job.id for job in self.history.jobs if parse(job.due) <= day)

    # Dates

    def due(self, row: str, day: date | None = None) -> date:
        return _as_of(self.jobs[row].due, self.jobs[row].moves, day)

    def when(self, step: str, day: date | None = None) -> date:
        """One of the big dates, as it was known on that day."""
        return _as_of(self.steps[step].planned, self.steps[step].moves, day)

    def is_over(self, step: str, day: date) -> bool:
        done = self.steps[step].done
        return bool(done) and parse(done) <= day

    # Questions

    def decisions(self, day: date | None = None) -> Decisions:
        """The approved plan as it stood that day, in the shape the approval page and Jira work with."""
        choices = {**self._approved(day), **self._asked(day)}
        return Decisions(events={step: self.when(step, day).isoformat() for step in PLAN_STEPS}, items=choices)

    def _known(self, reply: Reply, day: date | None) -> bool:
        return day is None or parse(reply.answered) <= day

    def _approved(self, day: date | None) -> dict[str, Decision]:
        """Each requirement with its owner and dates. It counts from the last answer it was waiting for.

        Notes hold nothing up, so their answers do not move that day.
        """
        first = min((reply.asked for reply in self.history.replies), default=self.steps["kickoff"].planned)
        chosen = {}
        for job in self.history.jobs:
            on_it = [self.replies[name] for name in self.rows[job.id].problems
                     if name in self.replies and self.problems[name].level != "note"]
            at = max([first, *(reply.answered for reply in on_it if self._known(reply, day))])
            changes = {"owner": self.roles[job.owner].side, "owner_role": self.who(job.owner),
                       "accepted_by": self.who(job.accepts), "start": job.start,
                       "due": {"kind": "planned", "date": self.due(job.id, day).isoformat()}}
            chosen[job.id] = Decision("change", ANALYST, at + MORNING, changes=changes)
        return chosen

    def _asked(self, day: date | None) -> dict[str, Decision]:
        def one(reply: Reply) -> Decision:
            if not self._known(reply, day):
                return Decision("ask", ANALYST, reply.asked + MORNING)
            answer = Answer(reply.text, self.who(reply.by), reply.answered, "issue and decision log")
            return Decision("answered", ANALYST, reply.answered + MORNING, answer=answer)

        return {reply.id: one(reply) for reply in self.history.replies if day is None or parse(reply.asked) <= day}

    def answer_due(self, problem: str) -> date | None:
        """When the answer was needed, by the first plan. Notes hold nothing up, so they have no date."""
        first = self.decisions(self.when("kickoff"))
        return plan.answer_by(self.problems[problem], self.findings.requirements, first).date

    def open_points(self, day: date, *, notes: bool = False) -> tuple[str, ...]:
        """Questions that were asked and not answered by that day."""
        return tuple(reply.id for reply in self.history.replies
                     if parse(reply.asked) <= day and not self._known(reply, day)
                     and (notes or self.problems[reply.id].level != "note"))

    def days_late(self, problem: str) -> int:
        """Business days between the day an answer was needed and the day it came. An early answer counts as none."""
        due = self.answer_due(problem)
        return max(0, business_days_between(due, parse(self.replies[problem].answered))) if due else 0

    def overdue(self, day: date) -> tuple[str, ...]:
        """Work and questions that were due before that day and still open. A note holds nothing up."""
        work = (row for row in self.jobs if self.due(row, day) < day and self.stand(row, day) != "passed")
        return (*work, *(name for name in self.open_points(day) if (due := self.answer_due(name)) and due < day))

    # Defects

    def found(self, defect: Defect) -> Try:
        return next(one for one in self.tries(defect.check) if not one.passed)

    def fixed(self, defect: Defect) -> Try:
        """The test that showed the fix works."""
        return self.tries(defect.check)[-1]

    def open_defects(self, day: date) -> tuple[Defect, ...]:
        return tuple(d for d in self.history.defects if self.found(d).on <= day < self.fixed(d).on)

    # Money

    def invoiced(self, day: date) -> Decimal:
        return sum((bill.total for bill in self.history.invoices if parse(bill.on) <= day), Decimal(0))

    def agreed(self, day: date) -> Decimal:
        """The price of the first year with every change that had been signed by that day."""
        added = (money(change.amount) for change in self.history.changes
                 if change.amount and parse(change.decided) <= day)
        return sum(added, money(self.history.price))
