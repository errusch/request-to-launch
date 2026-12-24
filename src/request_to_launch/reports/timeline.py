"""The whole launch in one picture: a line for every requirement, from the day work began to the day it passed."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cached_property
from itertools import groupby

from ..checks import NUMBER_WORDS
from ..dates import business_days_between, parse, words
from ..days import Launch
from ..history import Moment, Step
from ..morning import counted
from . import drawing as d
from .markdown import day as short_day
from .markdown import pictured
from .names import STAGES, STATE_WORDS, STEP_NAMES, STEP_WORDS

STATE_FILLS = {"on_plan": (d.PLAN_FILL, d.INK), "at_risk": (d.RISK_FILL, d.INK), "late": (d.LATE, d.SHEET),
               "live": (d.DONE, d.SHEET), "closed": (d.INK, d.SHEET)}
DAY, WEEK = timedelta(days=1), timedelta(days=7)
WIDE_FILE, PHONE_FILE = "timeline.svg", "timeline-phone.svg"
THICK, DOT, MARK = 3, 3.6, 7  # a mark is a short upright line where a check failed
STRIP = 24  # height of the row of weeks
GAP, NARROW, BROAD = 26, 220, 400  # beside a line: the room before a note, the least room for one and its greatest width


@dataclass(frozen=True)
class Layout:
    """The measures of one drawing. A phone gets its own, because a wide one would shrink until nobody can read it."""

    wide: int
    left: int  # where the first day stands
    edge: int  # room around everything
    pitch: float  # from one requirement to the next
    size: float  # of the text
    title: float
    beside: bool  # the names of the stages stand beside the lines, not above them

    def named(self, title: str) -> list[str]:
        """The name of a stage in the lines it takes up."""
        return d.balanced(title, self.left - self.edge - 20, self.size, bold=True) if self.beside else [title]


WIDE = Layout(880, 164, 24, 8.6, 14, 24, True)
PHONE = Layout(390, 16, 16, 7.4, 13, 20, False)


@dataclass(frozen=True)
class Row:
    """One requirement in the picture."""

    id: str
    name: str
    y: float
    began: date
    due: date
    passed: date
    failed: tuple[date, ...]


@dataclass(frozen=True)
class Chart:
    """Where each day and each requirement stands."""

    launch: Launch
    look: Layout
    top: float  # the first line that belongs to the requirements

    @cached_property
    def first(self) -> date:
        return parse(self.launch.history.weeks[0].ends) - WEEK

    @cached_property
    def last(self) -> date:
        return parse(self.launch.history.weeks[-1].ends) + DAY

    @property
    def right(self) -> float:
        return self.look.wide - self.look.edge

    def x(self, on: date) -> float:
        """The middle of a day, from left to right."""
        share = ((on - self.first).days + 0.5) / (self.last - self.first).days
        return round(self.look.left + (self.right - self.look.left) * share, 1)

    @cached_property
    def stages(self) -> tuple[tuple[str, tuple[Row, ...]], ...]:
        """The requirements of each stage, the first to pass at the top."""
        found, y = [], self.top
        for stage, title in STAGES:
            jobs = [job for name, job in self.launch.jobs.items() if self.launch.rows[name].ready_by == stage]
            if not jobs:
                continue
            jobs.sort(key=lambda job: (self.launch.passed_on(job.id), job.began, job.id))
            y += 0 if self.look.beside else self.look.size + 12
            rows = tuple(self._row(job.id, y + place * self.look.pitch) for place, job in enumerate(jobs))
            found, y = [*found, (title, rows)], self._end(title, rows) + 18
        return tuple(found)

    def _end(self, title: str, rows: tuple[Row, ...]) -> float:
        """The last line of a stage, or of its name when that is longer."""
        name = rows[0].y + len(self.look.named(title)) * d.leading(self.look.size) if self.look.beside else 0
        return max(rows[-1].y, name)

    def _row(self, name: str, y: float) -> Row:
        job = self.launch.jobs[name]
        failed = tuple(parse(run.on) for run in job.runs if run.failed)
        return Row(name, self.launch.rows[name].text, round(y, 1), parse(job.began), parse(job.due),
                   self.launch.passed_on(name), failed)

    @cached_property
    def rows(self) -> tuple[Row, ...]:
        return tuple(row for _, rows in self.stages for row in rows)

    @property
    def bottom(self) -> float:
        return self._end(*self.stages[-1]) + 14

    def free(self, top: float, low: float) -> tuple[float, float]:
        """Between two heights, the first and the last place that a line takes up."""
        rows = [row for row in self.rows if top <= row.y <= low]
        return min(self.x(row.began) for row in rows), max(self.x(row.passed) for row in rows)


def _requirement(chart: Chart, row: Row) -> str:
    """Dark while it was on time and red after its planned date. A short upright line marks a check that failed."""
    began, end, y, late = chart.x(row.began), chart.x(row.passed), row.y, row.passed > row.due
    turn = max(chart.x(row.due), began) if late else end
    planned = f", planned {short_day(row.due)}" if late else ""
    return d.group(
        f"{row.id} {row.name}: {short_day(row.began)} to {short_day(row.passed)}{planned}",
        d.line(began, y, turn, y, d.WORK, THICK) if turn > began else "",
        d.line(turn, y, end, y, d.LATE, THICK) if late else "",
        d.dot(end, y, DOT, d.LATE if late else d.WORK, d.GROUND, 1),
        *(_failure(chart.x(on), y) for on in row.failed))


def _failure(x: float, y: float) -> str:
    return d.line(x, y - MARK / 2, x, y + MARK / 2, d.INK, 2)


def _stage_names(chart: Chart) -> Iterable[str]:
    look = chart.look
    for title, rows in chart.stages:
        count = counted(len(rows), "requirement")
        if look.beside:
            lines = look.named(title)
            yield d.paragraph(look.edge, rows[0].y + 5, lines, look.size, bold=True)
            yield d.text(look.edge, rows[0].y + 5 + len(lines) * d.leading(look.size), count, look.size - 1, color=d.INK_2)
        else:
            yield d.text(look.left, rows[0].y - 11, title, look.size, bold=True, halo=d.GROUND)
            yield d.text(chart.right, rows[0].y - 11, count, look.size - 1, color=d.INK_2, anchor="end", halo=d.GROUND)


def _months(chart: Chart, foot: float) -> Iterable[str]:
    """A thin line where a month begins, with its name below."""
    small = chart.look.size - 1
    first = [on for step in range((chart.last - chart.first).days) if (on := chart.first + step * DAY).day == 1]
    for month in first:
        year = f" {month.year}" if chart.look.beside and (month == first[0] or month.month == 1) else ""
        if chart.x(month) + d.width(f"{month:%b}", small) < chart.right:
            yield d.line(chart.x(month), chart.top - 12, chart.x(month), foot + 5, d.RULE)
            yield d.text(chart.x(month), foot + 6 + small, f"{month:%b}{year}", small, color=d.INK_2)


def _apart(wanted: Sequence[tuple[float, float]], left: float, right: float, gap: float = 8) -> list[float]:
    """Where the middle of each text goes so that none covers the next. ``wanted`` has the best middle and the width."""
    places, edge = [], right
    for middle, wide in reversed(wanted):
        places = [min(middle, edge - wide / 2), *places]
        edge = places[0] - wide / 2 - gap
    found, edge = [], left
    for place, (_, wide) in zip(places, wanted, strict=True):
        found = [*found, max(place, edge + wide / 2)]
        edge = found[-1] + wide / 2 + gap
    return found


def _steps(chart: Chart, y: float) -> Iterable[str]:
    """The big dates on one line. A hollow dot is the first plan, and the red part is the delay."""
    steps, size = chart.launch.history.steps, chart.look.size
    real = {step.id: chart.x(chart.launch.when(step.id)) for step in steps}
    yield d.line(chart.look.left, y, chart.right, y, d.RULE_STRONG)
    for step in steps:
        yield d.line(real[step.id], y, real[step.id], chart.bottom, d.RULE_STRONG)

    def said(step: Step) -> tuple[str, str, str]:
        on = chart.launch.when(step.id)
        plan = f"plan {short_day(step.planned)}" if parse(step.planned) != on else ""
        return STEP_NAMES[step.id], short_day(on), plan

    wides = [max(d.width(said(step)[0], size, bold=True), *(d.width(one, size - 1) for one in said(step)[1:]))
             for step in steps]
    middles = _apart([(real[step.id], wide) for step, wide in zip(steps, wides, strict=True)], chart.look.edge,
                     chart.look.wide - chart.look.edge / 2)
    for step, middle in zip(steps, middles, strict=True):
        name, on, plan = said(step)
        yield d.text(middle, y - 12 - d.leading(size), name, size, bold=True, anchor="middle")
        yield d.text(middle, y - 12, on, size - 1, anchor="middle")
        if plan:
            yield d.line(chart.x(parse(step.planned)), y, real[step.id], y, d.LATE, THICK)
            yield d.dot(chart.x(parse(step.planned)), y, DOT, d.GROUND, d.LATE)
            yield d.text(middle, y + 8 + size, plan, size - 1, color=d.INK_2, anchor="middle", halo=d.GROUND)
        yield d.dot(real[step.id], y, DOT + 1.4, d.INK, d.GROUND)


def _weeks(chart: Chart, y: float) -> Iterable[str]:
    """One block for each stretch of weeks with the same state."""
    small = chart.look.size - 1
    for state, found in groupby(chart.launch.history.weeks, key=lambda week: week.state):
        ends = [parse(week.ends) for week in found]
        start, stop = chart.x(ends[0] - 6 * DAY), chart.x(ends[-1] + DAY)
        fill, ink = STATE_FILLS[state]
        said = STATE_WORDS[state]
        label = d.text(start + 7, y + STRIP / 2 + 4.5, said, small, bold=True, color=ink)
        yield d.group(f"{said}, {short_day(ends[0])} to {short_day(ends[-1])}",
                      d.box(start, y, min(stop, chart.right) - start - 2, STRIP, fill, 3),
                      label if d.width(said, small, bold=True) + 12 < stop - start else "")


def _note(chart: Chart, moment: Moment, stage: tuple[Row, ...]) -> Iterable[str]:
    """A few words in the free room beside a requirement: to the right of the lines, or to the left when that is narrow."""
    row, size, on = next(row for row in stage if row.id == moment.row), chart.look.size, short_day(moment.on)
    high, top, lines, start, to_right = d.leading(size), row.y, [""], 0.0, True
    for _ in range(3):  # the height decides how much room there is, and the room decides the height
        began, ended = chart.free(top - 8, top + len(lines) * high - 8)
        to_right = chart.right - ended - GAP >= NARROW
        room = chart.right - ended - GAP if to_right else began - GAP - chart.look.left
        lines = d.balanced(f"{on} {moment.text}", min(room, BROAD), size)
        start = ended + GAP if to_right else began - GAP
        top = max(min(row.y, stage[-1].y + 4 - (len(lines) - 1) * high), stage[0].y - 2)
    near, far = (chart.x(row.passed) + 7, start - 7) if to_right else (chart.x(row.began) - 5, start + 7)
    yield d.line(near, row.y, far, row.y, d.INK_2)
    yield d.paragraph(start, top + 4.5, lines, size, halo=d.GROUND, lead=on, anchor="start" if to_right else "end")


def _notes_beside(chart: Chart) -> Iterable[str]:
    for moment in chart.launch.history.moments:
        yield from _note(chart, moment, next(rows for _, rows in chart.stages if any(row.id == moment.row for row in rows)))


def _badge(x: float, y: float, number: int) -> str:
    return d.dot(x, y, 8, d.INK, d.GROUND) + d.text(x, y + 4, str(number), 11, bold=True, color=d.SHEET, anchor="middle")


def _badges(chart: Chart) -> Iterable[str]:
    """On a phone the lines leave no room for words, so a number points at the list below."""
    for number, moment in enumerate(chart.launch.history.moments, 1):
        row = next(row for row in chart.rows if row.id == moment.row)
        x = chart.free(row.y - 10, row.y + 10)[1] + 18
        yield d.line(chart.x(row.passed) + 6, row.y, x - 9, row.y, d.INK_2)
        yield _badge(x, row.y, number)


def _listed(chart: Chart, y: float) -> tuple[list[str], float]:
    """The notes below the drawing, and where the next thing can start."""
    parts, size = [], chart.look.size
    for number, moment in enumerate(chart.launch.history.moments, 1):
        on = short_day(moment.on)
        lines = d.wrapped(f"{on} {moment.text}", chart.right - chart.look.left - 26, size)
        parts = [*parts, _badge(chart.look.left + 8, y - 4, number),
                 d.paragraph(chart.look.left + 26, y, lines, size, lead=on)]
        y += len(lines) * d.leading(size) + 6
    return parts, y


def _headline(launch: Launch) -> str:
    live, planned = launch.when("go_live"), parse(launch.steps["go_live"].planned)
    late = business_days_between(planned, live)
    if not late:
        return f"Live on {words(live)}, as planned"
    count = NUMBER_WORDS[abs(late)] if abs(late) < len(NUMBER_WORDS) else str(abs(late))
    unit = "business day" if abs(late) == 1 else "business days"
    return f"Live on {words(live)}, {count} {unit} {'later' if late > 0 else 'earlier'} than planned"


def _keys(look: Layout, y: float) -> tuple[list[str], float]:
    """What the marks mean, side by side while they fit."""
    small, x, parts = look.size - 1, float(look.edge), []
    marks = (("passed on time", d.WORK, False), ("passed after its planned date", d.LATE, False),
             ("a check failed first", d.WORK, True))
    for said, color, failed in marks:
        wide = 34 + d.width(said, small) + 22
        if x + wide - 22 > look.wide - look.edge:
            x, y = float(look.edge), y + d.leading(small) + 3
        mark = _failure(x + 12, y - 4.5) if failed else d.dot(x + 24, y - 4.5, DOT, color, d.GROUND, 1)
        parts = [*parts, d.line(x, y - 4.5, x + 24, y - 4.5, color, THICK), mark,
                 d.text(x + 34, y, said, small, color=d.INK_2)]
        x += wide
    return parts, y


def files(launch: Launch) -> dict[str, str]:
    return {WIDE_FILE: draw(launch, WIDE), PHONE_FILE: draw(launch, PHONE)}


def shown(launch: Launch) -> str:
    """What puts the picture on a page of the launch folder."""
    said = "; ".join(f"{STEP_WORDS[step.id]} planned {short_day(step.planned)}, actual {short_day(launch.when(step.id))}"
                     for step in launch.history.steps)
    alt = f"The {len(launch.rows)} requirements from the kickoff to the end of the project. {said}."
    return pictured(WIDE_FILE, PHONE_FILE, alt, WIDE.wide)


def draw(launch: Launch, look: Layout) -> str:
    """The picture as an SVG file with its fonts inside."""
    across = look.wide - 2 * look.edge
    title = d.wrapped(_headline(launch), across, look.title, bold=True)
    said = d.wrapped(f"Each line is one of the {len(launch.rows)} requirements, from the day work on it began to the day it "
                     "passed.", across, look.size)
    y = 20 + look.title * 0.8
    parts = [d.paragraph(look.edge, y, title, look.title, bold=True)]
    y += (len(title) - 1) * d.leading(look.title) + d.leading(look.size) + 8
    parts.append(d.paragraph(look.edge, y, said, look.size))
    keys, y = _keys(look, y + len(said) * d.leading(look.size) + 5)
    track = y + 66
    chart = Chart(launch, look, track + 48)
    strip = chart.bottom + (12 if look.beside else 30)
    parts += [*keys, *_months(chart, strip + STRIP), *_steps(chart, track), *_stage_names(chart),
              *(_requirement(chart, row) for row in chart.rows), *(_notes_beside if look.beside else _badges)(chart),
              *_weeks(chart, strip)]
    if look.beside:
        parts.append(d.text(look.edge, strip + STRIP / 2 + 5, "Status each Friday", look.size, bold=True))
    else:
        parts.append(d.text(look.left, strip - 8, "Status each Friday", look.size, bold=True, halo=d.GROUND))
    y = strip + STRIP + look.size + 34
    if not look.beside:
        listed, y = _listed(chart, y + 4)
        parts, y = [*parts, *listed], y + 6
    about = d.wrapped(launch.history.about, across, look.size - 1)
    parts.append(d.paragraph(look.edge, y, about, look.size - 1, color=d.INK_2))
    return d.picture(look.wide, round(y + len(about) * d.leading(look.size - 1) + 6), _headline(launch), parts)
