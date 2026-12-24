"""The parts of the record around the requirements: the beginning, the process, the design and the switch."""

import re

import pytest

from request_to_launch import groundwork as g
from request_to_launch import reports
from request_to_launch.contradictions import contradictions
from request_to_launch.history import History
from request_to_launch.models import replace
from request_to_launch.reports import closeout, cutover, data, design, flow, names, process, schedule

from .small_launch import HISTORY, LAUNCH, changed
from .test_reports import EXAMPLE, F, rows

SWITCH = HISTORY.cutover


def test_the_new_parts_survive_the_file():
    assert History.from_json(HISTORY.to_json()) == HISTORY


# The beginning


def test_the_plan_starts_with_the_reason_the_goals_and_the_scope():
    text = schedule.write(LAUNCH)
    reason = "The old system is hard to use.\n\nIts support has ended."
    assert text.index(reason) < text.index("## Goals") < text.index("## Scope") < text.index("## Dates")
    assert rows(text, "Goals") == [["Every record moves.", "Count them."]]
    assert "Part of the project:\n\n- Every record of the clerk" in text
    assert "Not part of it:\n\n- Paper" in text


def test_the_closeout_answers_the_goals():
    assert rows(closeout.write(LAUNCH), "Goals and results") == [["Every record moves.", "104 of 105 arrived."]]


# The process


def test_the_process_page_leads_from_what_was_heard_to_the_requirement():
    text = process.write(LAUNCH)
    assert rows(text, "What the interviews showed") == [
        ["Nobody knows where a permit is.", "[R02](07-test-results.md#r02-deliver-r02)", "The screen shows its step."]]
    assert "| 1 | Clerk | Prints the form | 2 |" in text and "| 3 | Clerk | Files the paper | same day |" in text
    assert "It took 2 business days on average." in text
    assert process.outcome(LAUNCH).endswith("2 business days instead of 6.")


def test_the_process_page_says_where_people_disagreed_and_who_decided():
    said = rows(process.write(LAUNCH), "Where people disagreed")
    assert said == [["How long a permit may wait", "The clerk wanted one day and the manager five.",
                     f"Two days. (City project manager, Sep{F}11)"]]
    assert "where people disagreed" in process.outcome(LAUNCH)


def test_a_process_without_a_disagreement_says_nothing_about_one():
    quiet = changed(process=replace(HISTORY.process, settled=()))
    assert "disagreed" not in process.write(quiet) + process.outcome(quiet)


@pytest.mark.parametrize(("parts", "said"), [
    ({"by": "mayor"}, "There is no role mayor"),
    ({"on": "2025-09-13"}, "How long a permit may wait: September 13, 2025 is not a working day"),
])
def test_a_decision_has_a_known_role_and_a_working_day(parts, said):
    odd = replace(HISTORY.process, settled=(replace(HISTORY.process.settled[0], **parts),))
    assert said in contradictions(changed(process=odd))


@pytest.mark.parametrize("look", [flow.WIDE, flow.PHONE])
def test_the_picture_draws_both_ways_on_one_scale(look):
    drawn = flow.draw(HISTORY.process, "Springfield · for the tests", look)
    assert "Permit approval, before and after" in drawn
    assert "Before: 6 business days" in drawn and "With the new system: 2 business days" in drawn
    assert flow.block(look, 6, 4) == pytest.approx(2 * flow.block(look, 6, 2))
    assert drawn.index("Springfield · for the tests") < drawn.index("Before: 6 business days")


def test_the_picture_says_whose_process_it_is():
    assert f"{LAUNCH.deal.customer} · for the tests" in flow.files(LAUNCH)[flow.WIDE_FILE]
    assert "Written for the tests." in flow.files(changed(label=None))[flow.WIDE_FILE]


# The design


def test_the_design_shows_types_rights_and_workflows():
    text = design.write(LAUNCH)
    assert "- One folder for each department" in text
    assert "The design covers these requirements: [R02](07-test-results.md#r02-deliver-r02)." in text
    assert rows(text, "Document types") == [["Permit", "Clerk", "number, address", "10 years"]]
    assert rows(text, "Who may do what") == [["Full license<br>The clerk", "Read and change", "Nothing"]]
    assert rows(text, "Workflows") == [["Permit approval", "A form comes in", "Clerk, Manager", "The permit is filed"]]
    assert "## Forms\n\n- New permit" in text


# The switch


def test_the_cutover_page_shows_each_step_the_last_files_and_the_way_back():
    text = cutover.write(LAUNCH)
    assert rows(text, "Step by step")[0] == [f"Mon,{F}Sep{F}29, 5{F}PM", "Vendor project manager", "Close the old system.",
                                             "Done."]
    assert rows(text, "The last files") == [["Clerk", "5", "5"], ["All", "5", "5"]]
    assert "2 of them were opened and compared, and none was wrong." in text
    assert rows(text, "The way back") == [["September 30, noon", "The counts don't match.", "The old system opens again."]]
    assert rows(text, "Training") == [[f"Sep{F}25", "Administrators", f"1{F}of{F}2", "Rights"]]
    assert rows(text, "Who was told what") == [[f"Sep{F}26", "Everybody", "City project manager",
                                                "The old system closes on Monday."]]


def test_a_time_of_day_stays_on_one_line():
    late = replace(SWITCH, slots=(replace(SWITCH.slots[0], result="Closed by 5 PM."), SWITCH.slots[1]))
    assert rows(cutover.write(changed(cutover=late)), "Step by step")[0][3] == f"Closed by 5{F}PM."


def test_the_data_page_counts_the_last_files_as_well():
    assert ("104 of 105 files are in the new system. That includes 5 files that were added after the count and followed "
            "during the [switch](08-cutover-plan.md#the-last-files). In the second") in data.write(LAUNCH)
    assert "99 of 100 files are in the new system." in data.write(changed(cutover=None))


@pytest.mark.parametrize(("parts", "said"), [
    ({"slots": SWITCH.slots[::-1]}, "The steps of the switch are in the wrong order: 2025-09-30 and 2025-09-29"),
    ({"late": (g.Late("Clerk", 5, 6),)}, "More of the last files of Clerk arrived than there were"),
    ({"late": (g.Late("Police", 5, 5),)}, "There is no department Police"),
    ({"frozen": "2025-10-01"}, "The old system still took files when the new one was live"),
    ({"sessions": (g.Session("2025-09-25", "Administrators", 2, 3, "Rights"),)},
     "More people came to Administrators than were invited"),
    ({"decides": "mayor"}, "There is no role mayor"),
])
def test_the_switch_cannot_contradict_itself(parts, said):
    assert said in contradictions(changed(cutover=replace(SWITCH, **parts)))


@pytest.mark.parametrize("parts", [
    {"process": replace(HISTORY.process, follows=(g.Follow("x", ("R09",), "y"),))},
    {"design": replace(HISTORY.design, rows=("R09",))},
    {"cutover": replace(SWITCH, rows=("R09",))},
])
def test_every_requirement_that_is_named_exists(parts):
    assert "There is no requirement R09" in contradictions(changed(**parts))


def test_the_rights_fill_every_column():
    odd = replace(HISTORY.design, areas=("Own folder", "Settings", "Portal"))
    assert "The rights of Full license have 2 entries for 3 columns" in contradictions(changed(design=odd))


# A record may leave out each part


@pytest.mark.parametrize(("part", "document"), [("process", names.PROCESS), ("design", names.DESIGN),
                                                ("cutover", names.CUTOVER)])
def test_a_part_nobody_wrote_down_has_no_page(part, document):
    without = changed(**{part: None})
    assert contradictions(without) == []
    assert document in reports.files(LAUNCH) and document not in reports.files(without)


def test_a_plan_without_a_beginning_starts_with_the_picture():
    text = schedule.write(changed(start=None))
    assert "## Goals" not in text and "## Scope" not in text
    assert "## Goals" not in closeout.write(changed(start=None))


# The example


def test_the_numbers_in_the_words_of_the_example_are_the_ones_in_its_tables():
    launch = reports.launch_of(EXAMPLE)
    history, (there, arrived) = launch.history, data.moved(launch)
    said = " ".join((*(goal.result for goal in history.start.goals), *(slot.result for slot in history.cutover.slots)))
    assert f"{arrived:,}" in said and f"{there:,}" in said and f"{there - arrived:,}" in said
    assert f"{cutover.last_files(history.cutover)[0]:,}" in said
    before, after = flow.days(history.process.before), flow.days(history.process.after)
    assert f"took {after} business days on average" in said and f"It was {before} before." in said


def test_the_questions_after_the_go_live_add_up_in_the_example():
    history = reports.launch_of(EXAMPLE).history
    total, *topics = (int(number) for number in re.findall(r"\b\d+\b", history.cutover.help))
    assert total == sum(topics) == sum(week.calls or 0 for week in history.weeks)


def test_the_users_of_the_example_are_trained_before_the_departments_test():
    history = reports.launch_of(EXAMPLE).history
    users = [session.on for session in history.cutover.sessions if session.group.startswith("Users")]
    assert users and max(users) < history.acceptance.on
