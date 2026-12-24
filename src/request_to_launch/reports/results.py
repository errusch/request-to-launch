"""The test results: every defect, the final test by the departments, and each check with its page and its days."""

from __future__ import annotations

from ..dates import parse
from ..days import Launch
from ..history import Acceptance, Defect
from ..models import Line
from ..morning import counted
from ..plan import lines_of
from ..wording import STOPS
from . import names, pages
from .markdown import day, folded, full_day, paper, table


def _checks(launch: Launch) -> list[str]:
    return [check for row in launch.jobs for check in launch.checks(row)]


def _count(launch: Launch) -> str:
    """How the checks came out, in one paragraph."""
    every = _checks(launch)
    aside = launch.aside
    ran = [check for check in every if check not in aside or aside[check].passed]
    failed = [check for check in ran if any(not one.passed for one in launch.tries(check))]
    dropped = [check for check in every if check in aside and aside[check].kind == "not_needed"]
    at_once, later = len(ran) - len(failed), len(every) - len(ran) - len(dropped)
    return (f"The {len(launch.rows)} requirements have {len(every)} checks. {at_once} passed the first time and "
            f"{len(failed)} passed after a fix. {len(dropped)} weren't needed, and {later} can only be run after the "
            f"project.")


def outcome(launch: Launch) -> str:
    test = launch.history.acceptance
    final = f", and the final test by {len(test.groups)} departments" if test else ""
    return (f"The {len(_checks(launch))} checks and how each one ended, the {len(launch.history.defects)} defects "
            f"with their causes{final}.")


def _defect(launch: Launch, defect: Defect) -> tuple[str, ...]:
    again = f" The second test failed too. {defect.again}" if defect.again else ""
    name = f"{defect.id}<br>{names.test_link(launch, launch.row_of(defect.check))}"
    return (name, names.WEIGHT_WORDS[defect.weight], defect.seen, defect.cause, f"{defect.fix}{again}",
            day(launch.found(defect).on), day(launch.fixed(defect).on))


def _defects(launch: Launch) -> str:
    rows = [_defect(launch, defect) for defect in launch.history.defects]
    head = ("", "Severity", "What was wrong", "Cause", "Fix", "Found", "Closed")
    return "## Defects\n\n" + table(head, rows) if rows else ""


def _acceptance(launch: Launch) -> str:
    """The final test as a grid: every department against every function."""
    test = launch.history.acceptance
    if test is None:
        return ""
    missed = {(miss.group, miss.function): miss.defect for miss in test.misses}

    def result(group: str, function: str) -> str:
        defect = missed.get((group, function))
        return "passed" if defect is None else f"failed, {names.defect_link(defect)}, passed {day(test.again)}"

    rows = [(group, *(result(group, function) for function in test.functions)) for group in test.groups]
    lead = (f"{test.ready}{' ' if test.ready else ''}On {day(test.on)} people from each department took a document through "
            f"all {len(test.functions)} functions. "
            f"What failed was tested again on {day(test.again)}. After the go-live, on {day(test.live)}, each department "
            "did the same once more in the live system, and every step worked.")
    grid = table(("Department", *test.functions), rows)
    return "\n\n".join(part for part in ("## Final test by the departments (UAT)", lead, grid, _case(test)) if part)


def _case(test: Acceptance) -> str:
    """One test case with every step, so a reader sees how the tests were run."""
    if test.case is None:
        return ""
    missed = {miss.function: miss.defect for miss in test.misses if miss.group == test.case.group}
    rows = [(place, step.function, step.does, step.expects,
             f"failed, {names.defect_link(missed[step.function])}" if step.function in missed else "passed",
             "passed" if step.function in missed else "") for place, step in enumerate(test.case.steps, start=1)]
    head = ("", "Function", "What the test user does", "What should happen", day(test.on), day(test.again))
    return f"### One test case in full\n\n{test.case.about}\n\n{table(head, rows)}"


def _outcome(launch: Launch, check: str) -> str:
    aside = launch.aside.get(check)
    if aside and aside.kind == "not_needed":
        return f"Not needed. {aside.reason}"
    if aside:
        return f"{f'Passed {day(aside.passed)}' if aside.passed else 'After the project'}. {aside.reason}"
    said = [f"{'passed' if one.passed else 'failed'} {day(one.on)}" for one in launch.tries(check)]
    found = [names.defect_link(defect.id) for defect in launch.history.defects if defect.check == check]
    return ", ".join((f"{said[0][0].upper()}{said[0][1:]}", *said[1:], *found))


def _line(launch: Launch, line: Line) -> tuple[str, ...]:
    sources = [source for side in STOPS for source in getattr(line, side)]
    return line.id, line.test, pages.named(launch.deal, sources), _outcome(launch, line.id)


def _waited(launch: Launch, name: str) -> str:
    """The checks a signature could not wait for, because they need something that comes later."""
    waiting = [launch.aside[check] for check in launch.checks(name) if check in launch.aside]
    later = sorted(parse(one.passed) for one in waiting if one.passed)
    after = [one for one in waiting if one.kind == "later" and not one.passed]
    said = []
    if later:
        said.append(f"One check passed later, on {full_day(later[-1])}." if len(later) == 1 else
                    f"{len(later)} checks passed later, the last one on {full_day(later[-1])}.")
    if after:
        said.append(f"{'One check' if len(after) == 1 else f'{len(after)} checks'} can only be run after the project.")
    return "".join(f" {one}" for one in said)


def _requirement(launch: Launch, name: str) -> str:
    row, job = launch.rows[name], launch.jobs[name]
    lines = [_line(launch, line) for line in lines_of(row)]
    note = f" {job.note}" if job.note else ""
    done = (f"Signed off by {launch.the(job.accepts)} on {full_day(launch.passed_on(name))}."
            f"{note}{_waited(launch, name)} Proof: {row.evidence}.")
    checks = folded(counted(len(lines), "check"), table(("", "Test", "Pages", "Result"), lines))
    return f"### {names.test_heading(launch, name)}\n\n{done}\n\n{checks}"


def write(launch: Launch) -> str:
    return paper("Test results", names.header(launch), _count(launch), _defects(launch), _acceptance(launch),
                 "## Every requirement and its checks", *(_requirement(launch, name) for name in launch.rows))
