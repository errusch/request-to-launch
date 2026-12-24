"""Compares the history of a launch with its plan. No report is written while the two disagree."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from datetime import date, timedelta
from decimal import Decimal

from .checks import money
from .dates import is_business_day, parse, words
from .days import Launch
from .history import STEPS, History, Week
from .wording import dollars, listed

FRIDAY = 4


def _unknown(kind: str, used: Iterable[str], known: Iterable[str]) -> Iterator[str]:
    if odd := sorted(set(used) - set(known)):
        yield f"There is no {kind} {listed(odd)}"


def _once(kind: str, used: Iterable[str], known: Iterable[str]) -> Iterator[str]:
    """Each one that belongs in the history is in it exactly once."""
    counts = Counter(used)
    yield from _unknown(kind, counts, known)
    if missing := [name for name in known if name not in counts]:
        yield f"The history has nothing on {kind} {listed(missing)}"
    if twice := [name for name, count in counts.items() if count > 1]:
        yield f"The history has {kind} {listed(twice)} more than once"


def _names(launch: Launch) -> Iterator[str]:
    """Everything that is mentioned has to exist. The other rules rely on it."""
    history = launch.history
    checks = {check for row in launch.rows for check in launch.checks(row)}
    yield from _once("requirement", (job.id for job in history.jobs), launch.rows)
    yield from _once("question", (reply.id for reply in history.replies), launch.problems)
    yield from _once("step", (step.id for step in history.steps), STEPS)
    yield from _unknown("role", history.names(), launch.roles)
    run = (name for job in history.jobs for run in job.runs for name in (*run.checks, *run.failed))
    yield from _unknown("check", (*run, *(item.check for item in (*history.aside, *history.defects))), checks)
    yield from _unknown("requirement", _mentioned(history), launch.rows)
    yield from (f"Every check of {row} is set aside, so it can never pass" for row in launch.rows if not launch.needed(row))
    yield from _final_test(history)
    if history.data_move and history.data_move.paid_by:
        yield from _unknown("change", (history.data_move.paid_by,), (change.id for change in history.changes))
    if history.cutover and history.data_move:
        yield from _unknown("department", (one.department for one in history.cutover.late),
                            (load.department for load in history.data_move.loads))


def _final_test(history: History) -> Iterator[str]:
    """The groups, functions and defects that the misses of the final test mention."""
    test = history.acceptance
    if test is None:
        return
    cases = (test.case,) if test.case else ()
    yield from _unknown("group", (one.group for one in (*test.misses, *cases)), test.groups)
    steps = test.case.steps if test.case else ()
    yield from _unknown("function", (one.function for one in (*test.misses, *steps)), test.functions)
    yield from _unknown("defect", (miss.defect for miss in test.misses), (defect.id for defect in history.defects))


def _mentioned(history: History) -> Iterator[str]:
    """Every requirement that is named outside of its own work."""
    yield from history.go.still_open
    yield from (history.acceptance.row,) if history.acceptance else ()
    yield from (moment.row for moment in history.moments)
    yield from (row for one in (history.process.follows if history.process else ()) for row in one.rows)
    yield from (row for part in (history.design, history.cutover) if part for row in part.rows)
    yield from (row for one in (history.design.safety if history.design else ()) for row in one.rows)


def _all_days(launch: Launch) -> Iterator[tuple[str, str]]:
    history = launch.history
    yield from ((job.id, day) for job in history.jobs for day in (job.start, job.due, job.began))
    yield from ((job.id, run.on) for job in history.jobs for run in job.runs)
    yield from ((move_of.id, move.to) for move_of in (*history.jobs, *history.steps) for move in move_of.moves)
    yield from ((reply.id, day) for reply in history.replies for day in (reply.asked, reply.answered))
    yield from ((change.id, day) for change in history.changes for day in (change.asked, change.decided))
    yield from (("An invoice", day) for bill in history.invoices for day in (bill.on, bill.paid))
    yield from ((one.point, one.on) for one in (history.process.settled if history.process else ()))


def _working_days(launch: Launch) -> Iterator[str]:
    yield from (f"{name}: {words(parse(day))} is not a working day"
                for name, day in _all_days(launch) if not is_business_day(parse(day)))


def _running_order(launch: Launch) -> Iterator[str]:
    """Days that belong together have to come one after the other."""
    history = launch.history
    chains = [
        *((f"{job.id} is planned", [job.start, job.due]) for job in history.jobs),
        *((f"{job.id} was worked on and tested", [job.began, *(run.on for run in job.runs)]) for job in history.jobs),
        *((f"{reply.id} was asked and answered", [reply.asked, reply.answered]) for reply in history.replies),
        *((f"{change.id} was asked for and decided", [change.asked, change.decided]) for change in history.changes),
        *(("An invoice was sent and paid", [bill.on, bill.paid]) for bill in history.invoices),
        ("The steps happened", [step.done for step in history.steps if step.done]),
        ("The steps are planned", [step.planned for step in history.steps]),
    ]
    yield from (f"{what} in the wrong order: {listed(days)}" for what, days in chains if sorted(days) != days)


def _tests(launch: Launch) -> Iterator[str]:
    """Everything that was needed passed in the end, and every failure has a defect that explains it."""
    for row in launch.jobs:
        for check in launch.needed(row):
            if not launch.tries(check):
                yield f"{check} was never run"
            elif not launch.tries(check)[-1].passed:
                yield f"{check} never passed"
    run_anyway = [item.check for item in launch.history.aside if launch.tries(item.check)]
    if run_anyway:
        yield f"{listed(run_anyway)} is set aside and was run all the same"
    failed = {check for row in launch.jobs for check in launch.checks(row) if any(not t.passed for t in launch.tries(check))}
    explained = {defect.check for defect in launch.history.defects}
    yield from (f"{check} failed, and no defect says why" for check in sorted(failed - explained))
    yield from (f"A defect names {check}, which never failed" for check in sorted(explained - failed))


def _set_aside(launch: Launch) -> Iterator[str]:
    """A check that had to wait passes after its requirement was signed off, and before the project ends."""
    for item in launch.history.aside:
        row = launch.row_of(item.check)
        if item.passed is None:
            continue
        if parse(item.passed) <= (launch.passed_on(row) or date.min):
            yield f"{item.check} is set aside for later, but it had passed when {row} was signed off"
        if parse(item.passed) > launch.when("closed"):
            yield f"{item.check} passed after the project was closed"


def _held_back(launch: Launch) -> Iterator[str]:
    """Nothing passes before the work it comes after, or before the questions on it are answered."""
    for row in launch.jobs:
        done = launch.passed_on(row)
        if done is None:
            continue
        early = [name for name in launch.rows[row].depends_on if (launch.passed_on(name) or date.max) > done]
        yield from (f"{row} passed before {name}, which comes first" for name in early)
        open_then = [name for name in launch.open_points(done) if name in launch.rows[row].problems]
        yield from (f"{row} passed before {name} was answered" for name in open_then)


def _stages(launch: Launch) -> Iterator[str]:
    """What has to be in place before work, before the final test and before the go-live really was."""
    def of(stage: str) -> list[str]:
        return [name for name, row in launch.rows.items() if row.ready_by == stage]

    done = {name: launch.passed_on(name) or date.max for name in launch.jobs}
    begun = min((parse(job.began) for name, job in launch.jobs.items() if name not in of("work_start")), default=date.max)
    yield from (f"Work of a later stage began before {name} passed" for name in of("work_start") if done[name] > begun)
    limits = (("testing", of("testing"), "final test started"), ("go_live", launch.jobs, "system went live"))
    for step, names, what in limits:
        late = [name for name in names if done[name] > launch.when(step) and name not in launch.history.go.still_open]
        if late:
            yield f"{listed(late)} had not passed when the {what}"


def _moves(launch: Launch) -> Iterator[str]:
    for step in launch.history.steps:
        if step.done and parse(step.done) != launch.when(step.id):
            yield f"The step {step.id} happened on {step.done}, but the plan ends with {launch.when(step.id)}"


def _counts(launch: Launch) -> Iterator[str]:
    """The records of each department add up, and the second check stayed within the limit."""
    move = launch.history.data_move
    if move is None:
        return
    yield from (f"More records of {load.department} arrived than there were" for load in move.loads
                if max(load.first, load.second) > load.files)
    if sum(load.wrong_second for load in move.loads) > move.most_wrong:
        yield "The second check found more wrong records than the limit allows"


def _switch(launch: Launch) -> Iterator[str]:
    """The switch happens in order, before anybody works in the new system, and no more arrives than there was."""
    plan = launch.history.cutover
    if plan is None:
        return
    if sorted(on := [slot.on for slot in plan.slots]) != on:
        yield f"The steps of the switch are in the wrong order: {listed(on)}"
    if parse(plan.frozen) >= launch.when("go_live"):
        yield "The old system still took files when the new one was live"
    yield from (f"More of the last files of {one.department} arrived than there were" for one in plan.late
                if one.arrived > one.files)
    yield from (f"More people came to {one.group} than were invited" for one in plan.sessions if one.came > one.invited)


def _rights(launch: Launch) -> Iterator[str]:
    design = launch.history.design
    if design is not None:
        yield from (f"The rights of {one.group} have {len(one.may)} entries for {len(design.areas)} columns"
                    for one in design.rights if len(one.may) != len(design.areas))


def _money(launch: Launch) -> Iterator[str]:
    """The invoices add up to the price with its amendments, one a month at most, at one price for each line."""
    bills = launch.history.invoices
    if not bills:
        return
    if launch.history.price is None:
        yield "There are invoices, but the history has no price they add up to"
        return
    billed, agreed = sum((bill.total for bill in bills), Decimal(0)), launch.agreed(date.max)
    if billed != agreed:
        yield f"The invoices add up to {dollars(str(billed))}, but {dollars(str(agreed))} was agreed"
    months = Counter(bill.on[:7] for bill in bills)
    yield from (f"There are {count} invoices in {month}" for month, count in months.items() if count > 1)
    prices = {(charge.what, money(charge.price)) for bill in bills for charge in bill.charges}
    yield from (f"{what} has {count} prices" for what, count in Counter(what for what, _ in prices).items() if count > 1)


def _state(launch: Launch, week: Week) -> tuple[str, ...]:
    """What a week can be called, from what is known on its last day."""
    day = parse(week.ends)
    if launch.is_over("closed", day):
        return ("closed",)
    if launch.is_over("go_live", day):
        return ("live",)
    if launch.when("go_live", day) > parse(launch.steps["go_live"].planned):
        return ("late",)
    return ("at_risk",) if launch.overdue(day) else ("on_plan", "at_risk")


def _weeks(launch: Launch) -> Iterator[str]:
    weeks = launch.history.weeks
    ends = [parse(week.ends) for week in weeks]
    yield from (f"The week that ends on {words(day)} does not end on a Friday" for day in ends if day.weekday() != FRIDAY)
    yield from (f"There is no weekly note between {words(first)} and {words(second)}"
                for first, second in zip(ends, ends[1:], strict=False) if second - first != timedelta(days=7))
    for week in weeks:
        fits = _state(launch, week)
        if week.state not in fits:
            yield f"The week of {words(parse(week.ends))} is called {week.state}, but it was {' or '.join(fits)}"
        yield from (f"In the week of {week.ends} a decision was needed by {need.by}, which was over"
                    for need in week.needs if need.by <= week.ends)


RULES: tuple[Callable[[Launch], Iterator[str]], ...] = (
    _working_days, _running_order, _tests, _set_aside, _held_back, _stages, _moves, _counts, _switch, _rights, _money,
    _weeks)


def contradictions(launch: Launch) -> list[str]:
    """One plain sentence for everything that cannot be true. An empty list means the history holds together."""
    return list(_names(launch)) or [said for rule in RULES for said in rule(launch)]
