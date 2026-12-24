"""The lanes of a process: where each step and its words go."""

from itertools import combinations, pairwise
from pathlib import Path

import pytest

from request_to_launch.reports import flow, lanes
from request_to_launch.store import DealFolder

from .small_launch import HISTORY

EXAMPLE = DealFolder(Path(__file__).parents[1] / "deals" / "cooper-city").history().process
ROOM = lanes.Room(left=150, right=850, day=50, size=14)
PROCESSES = [EXAMPLE.before, EXAMPLE.after, HISTORY.process.before, HISTORY.process.after]


def place(acts):
    return lanes.placed(ROOM, acts)


def test_a_step_starts_where_the_one_before_it_ends():
    steps = place(EXAMPLE.before)
    assert [step.x for step in steps] == [150, 250, 550, 650, 800]
    assert [step.long for step in steps] == [100, 300, 100, 150, 50]


@pytest.mark.parametrize("acts", PROCESSES)
def test_no_words_run_into_each_other_or_off_the_picture(acts):
    steps = place(acts)
    assert all(ROOM.left <= step.words[0] and step.words[1] <= ROOM.right for step in steps)
    for one, two in combinations(steps, 2):
        apart = one.words[1] < two.words[0] or two.words[1] < one.words[0]
        assert one.act.who != two.act.who or one.beside != two.beside or apart


@pytest.mark.parametrize("acts", PROCESSES)
def test_words_beside_a_bar_stay_clear_of_the_other_bars(acts):
    steps = place(acts)
    for one in [step for step in steps if step.beside]:
        for two in [step for step in steps if step.act.who == one.act.who and step is not one]:
            assert two.x + two.long < one.words[0] or one.words[1] < two.x


@pytest.mark.parametrize("acts", PROCESSES)
def test_no_line_between_two_steps_runs_through_words(acts):
    steps = place(acts)
    order = lanes.people(acts)
    for one, two in pairwise(steps):
        top, low = sorted(order.index(step.act.who) for step in (one, two))
        for step in steps:
            lane = order.index(step.act.who)
            crossed = top < lane < low if step.beside else top < lane <= low
            assert not crossed or not step.words[0] < two.x < step.words[1]


def test_words_go_above_the_bar_when_they_do_not_fit_beside_it():
    before, after = place(EXAMPLE.before), place(EXAMPLE.after)
    assert [step.beside for step in before] == [True, False, False, False, False]
    assert [step.beside for step in after] == [False, False, True, True]


def test_the_last_step_has_its_words_to_the_left_when_nothing_fits_after_its_start():
    last = place(EXAMPLE.before)[-1]
    assert last.anchor == "end" and last.words[1] == last.x + last.long


def test_a_step_on_the_same_day_is_a_dot():
    drawn, _ = lanes.draw(ROOM, HISTORY.process.before, "#000", 24, 0)
    assert "<circle" in "".join(drawn) and "same day" in "".join(drawn)


def test_the_picture_of_the_example_is_wider_than_it_is_tall():
    drawn = flow.files_of(EXAMPLE, "A dry run.")[flow.WIDE_FILE]
    wide, high = (float(n) for n in drawn.split('viewBox="0 0 ', 1)[1].split('"', 1)[0].split())
    assert high < wide
