"""The numbers in the README, held against the launch record and the two test pages, so they can't drift apart."""

import re
from decimal import Decimal
from pathlib import Path

from request_to_launch import reports
from request_to_launch.dates import business_days_between, parse
from request_to_launch.reports import data
from request_to_launch.store import DealFolder
from request_to_launch.wording import dollars

PROJECT = Path(__file__).parents[1]
README = (PROJECT / "README.md").read_text()
LAUNCH = reports.launch_of(DealFolder(PROJECT / "deals" / "cooper-city"))
HISTORY = LAUNCH.history
WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def missing(*sentences):
    """The sentences the README doesn't have, whether they start with a capital letter or not."""
    return [one for one in sentences if one.lower() not in README.lower()]


def numbers(page, line):
    """The numbers in one line of a table on a test page."""
    row = re.search(rf"^\| {re.escape(line)} \|(.*)$", (PROJECT / "docs" / page).read_text(), re.MULTILINE)
    return [int(number) for number in re.findall(r"\d+", row[1])]


def day(text):
    """Like "February 10"."""
    when = parse(text)
    return f"{when:%B} {when.day}"


def test_what_the_tool_found():
    pages = sum(LAUNCH.findings.run["pages"].values())
    questions = sum(problem.level != "note" for problem in LAUNCH.problems.values())
    notes = len(LAUNCH.problems) - questions
    found = f"{len(LAUNCH.rows)} requirements, {notes} smaller points and {questions} questions"
    assert not missing(
        f"The tool read {pages} pages and came back with {found}",
        f"All {questions + notes} are in the [issue and decision log]",
        f"It's worth {dollars(LAUNCH.deal.value)} over three years.")


def test_the_support_charge():
    """Contract pages 759 and 761: Years 2 and 3 cost what the setup did, plus 3 percent a year."""
    hourly, setup, second, third = (Decimal(price) for price in ("165.00", "6600.00", "6798.00", "7001.94"))
    more = Decimal("1.03")
    assert (hourly * 40, setup * more, second * more) == (setup, second, third)
    reply = LAUNCH.replies["P01"]
    assert "40 hours a year for new forms and workflows" in reply.text
    assert f"{dollars(second)} is exactly the {dollars(setup)} setup price plus 3 percent" in reply.effect
    assert not missing(
        f"Page 761 charges {dollars(second + third)} for it in Years 2 and 3.",
        f"The {dollars(second + third)} is the first one.",
        f"The charge for Year 2 is exactly the {dollars(setup)} setup price plus 3 percent, "
        f"and setup is 40 times {dollars(hourly)}, the contract's price for an hour of custom work.",
        "So the city can ask for 40 hours a year in return, and in the dry run of the launch it gets them.")


def test_the_dates_of_the_launch():
    live = LAUNCH.steps["go_live"]
    late = f"{WORDS[business_days_between(parse(live.planned), parse(live.done))]} business days"
    caught_up = next(week.ends for before, week in zip(HISTORY.weeks[1:], HISTORY.weeks[2:], strict=False)
                     if (before.state, week.state) == ("at_risk", "on_plan"))
    first = min(parse(reply.asked) for reply in HISTORY.replies)
    weeks = (parse(LAUNCH.steps["closed"].done) - first).days // 7
    assert not missing(
        f"It takes {weeks} weeks, from the first questions to the closeout",
        f"every one of the {len(LAUNCH.rows)} requirements has an owner, a due date and a test result",
        f"The system goes live on {day(live.done)}, {parse(live.done).year}, {late} later than planned.",
        f"the go-live is set for {day(live.planned)}.",
        f"The go-live moves by {late}.",
        f"That takes until {day(LAUNCH.replies['P05'].answered)} and moves the start of work by a week.",
        f"By {day(caught_up)} the project has caught up, and the status is green again.",
        f"on {day(HISTORY.data_move.first_check)} the check fails.",
        f"play all {len(HISTORY.weeks)} weeks on one screen")


def test_the_data_move():
    move = HISTORY.data_move
    files, older, wrong = (data.total(move, what) for what in ("files", "older", "wrong_first"))
    lost, damaged = files - data.total(move, "first"), files - data.total(move, "second")
    paid = next(change.amount for change in HISTORY.changes if change.id == move.paid_by)
    places = WORDS[sum(load.older > 0 for load in move.loads)]
    assert not missing(
        f"| Load only the {lost:,} missing files | {lost - damaged:,} of them can't go in yet",
        f"The other {damaged} were already damaged.",
        f"All {wrong} wrong records come from the {places} departments with files from {move.earlier}",
        f"Load all {older:,} {move.earlier} files again",
        f"The city pays {dollars(paid)} for the 14 hours")


def test_the_thread_of_one_number():
    move, live = HISTORY.data_move, LAUNCH.steps["go_live"]
    files, first, second, sample = (data.total(move, what) for what in ("files", "first", "second", "sample"))
    more = next(change for change in HISTORY.changes if change.id == move.paid_by)
    assert not missing(
        f"{day(LAUNCH.replies['P08'].answered)}: 40 what?",
        f"{day(LAUNCH.replies['P10'].answered)}: {files:,} files, "
        f"and at most {move.most_wrong} wrong in a sample of {sample}.",
        f"{day(move.first_check)}: the first load fails, with {files - first:,} files missing "
        f"and {data.total(move, 'wrong_first')} of {sample} wrong.",
        f"{day(more.decided)}: 14 more hours for {dollars(more.amount)}, "
        f"and the go-live moves from {day(live.planned)} to {day(live.done)}.",
        f"{day(move.second_check)}: the second load passes with {second:,} files in "
        f"and {data.total(move, 'wrong_second')} of {sample} wrong.",
        f"{day(LAUNCH.steps['closed'].done)}: next time, count the records before the price is agreed.")


def test_the_table_of_documents():
    checks = sum(len(LAUNCH.checks(row)) for row in LAUNCH.rows)
    questions = sum(problem.level != "note" for problem in LAUNCH.problems.values())
    goals = [goal.result for goal in HISTORY.start.goals]
    met = sum(not result.startswith("Missed") for result in goals)
    talks, settled = len(HISTORY.data_move.loads), len(HISTORY.process.settled)
    assert not missing(
        f"| {WORDS[len(goals)]} goals, the scope, who does what, {WORDS[len(HISTORY.risks)]} risks and the dates |",
        f"| {len(LAUNCH.rows)} requirements with their pages",
        f"| {questions} questions and {len(LAUNCH.problems) - questions} smaller points",
        f"and {WORDS[len(HISTORY.changes)]} change requests |",
        f"{WORDS[talks]} interviews and {WORDS[settled]} disagreements |",
        f"| {data.total(HISTORY.data_move, 'files'):,} files, and why the first load failed |",
        f"| {checks} checks and {len(HISTORY.defects)} defects with their causes |",
        f"| {len(HISTORY.weeks)} notes on how the plan stood",
        f"| {WORDS[met]} of {WORDS[len(goals)]} goals met")


def test_the_three_ways_to_go_on():
    ways = HISTORY.data_move.ways
    assert [way.taken for way in ways] == [False, False, True]
    assert not missing(
        f"The project has {WORDS[len(ways)]} ways to go on and takes the last one.",
        *(f"| {f'**{way.what}**' if way.taken else way.what} | {way.means} |" for way in ways))


def test_the_vendor_questions():
    page = "vendor-questions.md"
    counted = numbers(page, "Questions vendors asked about the work")
    asked, part, missed = (numbers(page, line) for line in ("Asked", "Asked in part", "Missed"))
    new = numbers(page, "Raised only by the new step")
    raised = [full + half for full, half in zip(asked, part, strict=True)]
    assert [some + none for some, none in zip(raised, missed, strict=True)] == counted
    assert raised[0] == raised[1] - new[1], "the older steps raise the same number on the first request"
    assert not missing(
        f"## Tested on {counted[2]} vendor questions",
        f"The tool raised {raised[2]} of them, {asked[2]} in full and {part[2]} in part.",
        f"Raised by looking for vague words, missing dates and conflicts: {raised[2] - new[2]}.",
        f"Raised only by the new step, which asks how many, how big and in what form: {new[2]}. Missed: {missed[2]},",
        f"an earlier test on another request, where the tool had raised {raised[0]} of {counted[0]} questions.",
        f"all {counted[0] + counted[2]} questions are [listed")


def test_the_three_contracts():
    page = "accuracy.md"
    pages = numbers(page, "Pages read")[0]
    right, wanted = numbers(page, "Required deliverables on its list, with the right page")[:2]
    caught, issues = numbers(page, "Issues the readers had listed that it caught")[:2]
    part = numbers(page, "Caught only in part")[0]
    assert right == wanted
    assert not missing(
        f"three contracts with {pages} pages",
        f"listed the 35 main deliverables of each one and {issues} issues.",
        f"All {right} deliverables were on the tool's list.",
        f"It caught {caught} of the issues, and another {part} in part.")
