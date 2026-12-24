"""The picture of a launch: a line for every requirement, from the day work began to the day it passed."""

import re
from datetime import date
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree

import pytest

from request_to_launch import history as h
from request_to_launch import reports
from request_to_launch.models import replace
from request_to_launch.reports import drawing, names, timeline
from request_to_launch.reports.timeline import PHONE, WIDE, Chart
from request_to_launch.store import DealFolder

from .small_launch import HISTORY, LAUNCH, changed, job

EXAMPLE = reports.launch_of(DealFolder(Path(__file__).parents[1] / "deals" / "cooper-city"))
SVG = "{http://www.w3.org/2000/svg}"
LAUNCHES = pytest.mark.parametrize("launch", [LAUNCH, EXAMPLE], ids=["small", "example"])
LAYOUTS = pytest.mark.parametrize("look", [WIDE, PHONE], ids=["wide", "phone"])


def drawn(launch, look):
    return ElementTree.fromstring(timeline.draw(launch, look))


def texts(root):
    """Every line of text with the box it takes up: left, top, right and bottom."""
    found = []
    for one in root.iter(f"{SVG}text"):
        said, size, bold = "".join(one.itertext()), float(one.get("font-size")), one.get("font-weight") == "600"
        wide, x, y = drawing.width(said, size, bold), float(one.get("x")), float(one.get("y"))
        left = x - {"start": 0, "middle": wide / 2, "end": wide}[one.get("text-anchor", "start")]
        found.append((said, (left, y - size * 0.7, left + wide, y + size * 0.15)))
    return found


def titles(root):
    return [one.find(f"{SVG}title").text.replace("\u00a0", " ") for one in root.iter(f"{SVG}g")]


# Text


def test_text_is_broken_between_words_only():
    assert drawing.wrapped("one two three", 1, 14) == ["one", "two", "three"]
    assert drawing.wrapped("one two three", 1000, 14) == ["one two three"]
    assert drawing.wrapped("on Jan\u00a08 it", 1, 14) == ["on", "Jan\u00a08", "it"]


def test_no_word_is_left_alone_on_the_last_line():
    said = "The design is approved on time, and the lost week is made up."
    room = drawing.width(said, 14) - 10
    assert drawing.wrapped(said, room, 14)[-1] == "up."
    assert drawing.balanced(said, room, 14) == ["The design is approved on time,", "and the lost week is made up."]


def test_marks_in_a_text_cannot_break_the_picture():
    assert "&lt;b&gt; &amp;" in drawing.text(0, 0, "<b> &")


# Places


def test_texts_move_apart_until_none_covers_the_next():
    places = timeline._apart([(50, 40), (60, 40), (190, 40)], 0, 200)
    assert all(after - before >= 48 for before, after in zip(places, places[1:], strict=False))
    assert places[-1] == 180


def test_a_day_stands_where_it_belongs():
    chart = Chart(LAUNCH, WIDE, 100)
    assert WIDE.left < chart.x(chart.first) < chart.x(date(2025, 9, 20)) < chart.x(date(2025, 10, 10)) < chart.right


def test_requirements_stand_in_their_stage_the_first_to_pass_at_the_top():
    chart = Chart(EXAMPLE, WIDE, 100)
    assert [title for title, _ in chart.stages] == [title for _, title in names.STAGES]
    for _, rows in chart.stages:
        assert [row.passed for row in rows] == sorted(row.passed for row in rows)
    assert len(chart.rows) == len(EXAMPLE.rows)


# The whole picture


@LAYOUTS
@LAUNCHES
def test_no_text_covers_another_or_leaves_the_picture(launch, look):
    root = drawn(launch, look)
    found, wide, high = texts(root), float(root.get("width")), float(root.get("height"))
    assert [said for said, (left, top, right, low) in found if left < 0 or top < 0 or right > wide or low > high] == []
    covered = [(one, other) for (one, a), (other, b) in combinations(found, 2)
               if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]
    assert covered == []


@LAYOUTS
def test_every_requirement_says_its_days_and_whether_it_was_late(look):
    said = titles(drawn(LAUNCH, look))
    assert "R01 Deliver R01: Sep 8 to Sep 12" in said
    assert "R02 Deliver R02: Sep 15 to Sep 23, planned Sep 19" in said


def test_only_what_came_after_the_planned_date_is_red():
    late, on_time = (next(one for one in drawn(LAUNCH, WIDE).iter(f"{SVG}g") if name in one.find(f"{SVG}title").text)
                     for name in ("R02", "R01"))
    assert [line.get("stroke") for line in late.iter(f"{SVG}line")] == [drawing.WORK, drawing.LATE, drawing.INK]
    assert drawing.LATE not in [line.get("stroke") for line in on_time.iter(f"{SVG}line")]


def test_the_weeks_with_the_same_state_are_one_block():
    assert titles(drawn(LAUNCH, WIDE))[-4:] == [
        "On plan, Sep 12 to Sep 12", "Late, Sep 19 to Sep 26", "Live, Oct 3 to Oct 3", "Closed, Oct 10 to Oct 10"]


@pytest.mark.parametrize(("done", "said"), [
    ("2025-09-30", "Live on September 30, 2025, two business days later than planned"),
    ("2025-09-26", "Live on September 26, 2025, as planned"),
    ("2025-09-25", "Live on September 25, 2025, one business day earlier than planned"),
    ("2025-10-31", "Live on October 31, 2025, 24 business days later than planned")])
def test_the_headline_says_how_the_launch_went(done, said):
    moved = (h.Move("2025-09-19", done, "A test failed."),)
    steps = tuple(replace(step, done=done, moves=moved) if step.id == "go_live" else step for step in HISTORY.steps)
    assert timeline._headline(changed(steps=steps)) == said


@LAYOUTS
def test_the_picture_carries_its_fonts_and_says_where_the_data_comes_from(look):
    whole = timeline.draw(EXAMPLE, look)
    assert whole.count("data:font/woff2;base64,") == 2
    assert not re.search(r"(?:href|src)=", whole)
    said = " ".join(said for said, _ in texts(ElementTree.fromstring(whole)))
    assert EXAMPLE.history.about in said


def test_a_stage_without_requirements_is_left_out():
    rows = tuple(replace(row, ready_by="testing") for row in LAUNCH.findings.requirements)
    only = replace(LAUNCH, findings=replace(LAUNCH.findings, requirements=rows))
    assert [title for title, _ in Chart(only, PHONE, 100).stages] == ["Building the system"]


def test_the_picture_on_a_page_has_words_for_people_who_cannot_see_it():
    said = timeline.shown(LAUNCH).replace("\u00a0", " ")
    assert 'alt="The 3 requirements from the kickoff to the end of the project. Kickoff planned Sep 8, actual Sep 8;' in said
    assert 'srcset="timeline-phone.svg"' in said and set(timeline.files(LAUNCH)) == {"timeline.svg", "timeline-phone.svg"}


def test_a_long_job_that_never_failed_has_no_mark():
    quiet = changed(jobs=job("R03", began="2025-09-15"))
    line = next(one for one in drawn(quiet, WIDE).iter(f"{SVG}g") if "R03" in one.find(f"{SVG}title").text)
    assert drawing.INK not in [part.get("stroke") for part in line.iter(f"{SVG}line")]
