"""A process in lanes, one for each person. Every step is a bar as long as the days it takes, with its words next to it."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import accumulate, pairwise

from ..groundwork import Act
from ..morning import counted
from . import drawing as d

BAR, ABOVE, BELOW = 24, 15, 13  # height of a bar, room in a lane above the words and below the bar
BESIDE, APART = 8, 16  # room between a line and the words next to it, and between the words of two steps
NARROW = 125  # with less room than this beside the start of a bar, the words end where the bar ends


@dataclass(frozen=True)
class Room:
    """The part of a picture the bars may use, how long a day is, and the size of the words."""

    left: float
    right: float
    day: float
    size: float


@dataclass(frozen=True)
class Step:
    """One step with the place of its bar and of its words."""

    act: Act
    x: float
    long: float
    lines: tuple[str, ...]
    words: tuple[float, float]  # where the words start and end
    anchor: str = "start"
    beside: bool = False  # the words follow the bar on the same height. All others stand above their bar


def taken(act: Act) -> str:
    return counted(act.days, "day") if act.days else "same day"


def people(acts: Sequence[Act]) -> list[str]:
    """Everybody with a step, in the order they come in. Each one has a lane."""
    return list(dict.fromkeys(act.who for act in acts))


def _fits(act: Act, long: float, size: float) -> bool:
    """True when the bar is long enough to say how many days it is."""
    return d.width(taken(act), size, bold=True) + 8 <= long


def _lines_after(acts: Sequence[Act], starts: Sequence[float], place: int, beside: bool) -> list[float]:
    """Every later line between two steps that runs through the lane, on the height of the bars or above them."""
    order = people(acts)
    lane, found = order.index(acts[place].who), []
    for x, (one, two) in zip(starts[1:], pairwise(acts), strict=False):
        top, low = sorted((order.index(one.who), order.index(two.who)))
        if x > starts[place] and top < lane <= low - beside:
            found.append(x)
    return found


def _limit(room: Room, acts: Sequence[Act], starts: Sequence[float], place: int, later: Sequence[Step],
           *, beside: bool) -> float:
    """How far to the right the words of a step may go."""
    same = [step for step in later if step.act.who == acts[place].who]
    taken_up = [step.x for step in same] if beside else [step.words[0] for step in same if not step.beside]
    lines = _lines_after(acts, starts, place, beside)
    return min([room.right, *(x - APART for x in taken_up), *(x - BESIDE for x in lines)])


def _step(room: Room, acts: Sequence[Act], starts: Sequence[float], place: int, later: Sequence[Step]) -> Step:
    """The words follow the bar if they fit there on one line. If not, they stand above it."""
    act, x, size = acts[place], starts[place], room.size
    long = act.days * room.day
    said = f"{place + 1} {act.text}" + ("" if _fits(act, long, size) else f", {taken(act)}")
    one_line, after = d.width(said, size), x + max(long, BAR / 2) + BESIDE
    if after + one_line <= _limit(room, acts, starts, place, later, beside=True):
        return Step(act, x, long, (said,), (after, after + one_line), beside=True)
    order = people(acts)
    start = x + (BESIDE if place and order.index(acts[place - 1].who) < order.index(act.who) else 0)
    wide = _limit(room, acts, starts, place, later, beside=False) - start
    if wide >= min(NARROW, one_line):
        lines = tuple(d.balanced(said, wide, size))
        return Step(act, x, long, lines, (start, start + _widest(lines, size)))
    lines = tuple(d.balanced(said, NARROW, size))
    return Step(act, x, long, lines, (x + long - _widest(lines, size), x + long), "end")


def _widest(lines: Sequence[str], size: float) -> float:
    return max(d.width(line, size) for line in lines)


def placed(room: Room, acts: Sequence[Act]) -> list[Step]:
    """All steps, worked out from the last to the first, so the words of each one know how far they may go."""
    starts = [room.left + days * room.day for days in accumulate((act.days for act in acts), initial=0)]
    steps: list[Step] = []
    for place in reversed(range(len(acts))):
        steps = [_step(room, acts, starts, place, steps), *steps]
    return steps


def _drawn(step: Step, size: float, color: str, top: float) -> str:
    """One bar with its days inside and its words above or beside it."""
    middle = top + BAR / 2
    bar = d.box(step.x, top, step.long - 2, BAR, color, 3) if step.act.days else d.dot(step.x + 6, middle, 6, color)
    label = d.text(step.x + step.long / 2 - 1, middle + size * 0.35, taken(step.act), size, bold=True, color=d.SHEET,
                   anchor="middle") if _fits(step.act, step.long, size) else ""
    first = middle + size * 0.35 if step.beside else top - 8 - (len(step.lines) - 1) * d.leading(size)
    at = step.words[1] if step.anchor == "end" else step.words[0]
    words = d.paragraph(at, first, step.lines, size, lead=step.lines[0].split(" ")[0], anchor=step.anchor)
    return d.group(f"{step.act.who}: {step.act.text}, {taken(step.act)}", bar, label) + words


def draw(room: Room, acts: Sequence[Act], color: str, edge: float, y: float) -> tuple[list[str], float]:
    """All lanes from the top down, and where they end."""
    steps, size = placed(room, acts), room.size
    order = people(acts)
    lines = [max([len(step.lines) for step in steps if step.act.who == who and not step.beside], default=0) for who in order]
    highs = [ABOVE + count * d.leading(size) + BAR + BELOW for count in lines]
    tops = [y + end - BELOW - BAR for end in accumulate(highs)]
    ends = [y, *(y + end for end in accumulate(highs))]
    bars = {who: top for who, top in zip(order, tops, strict=True)}
    parts = [d.line(edge, end, room.right, end, d.RULE) for end in ends]
    parts += [d.text(edge, top + BAR / 2 + size * 0.35, who, size, bold=True) for who, top in bars.items()]
    parts += [d.line(two.x - 1, bars[one.act.who] + BAR / 2, two.x - 1, bars[two.act.who] + BAR / 2, d.INK_2, 1.5)
              for one, two in pairwise(steps) if one.act.who != two.act.who]
    return [*parts, *(_drawn(step, size, color, bars[step.act.who]) for step in steps)], ends[-1]
