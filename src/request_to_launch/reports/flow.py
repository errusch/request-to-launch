"""One process before and after, drawn as lanes on a wide screen and as a list on a phone. Both share one scale of days."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from ..days import Launch
from ..groundwork import Act, Process
from ..morning import counted
from . import drawing as d
from . import lanes
from .lanes import taken
from .markdown import pictured

WIDE_FILE, PHONE_FILE = "process.svg", "process-phone.svg"
BAR, LANE_NAME = 22, 126  # height of the bar of days on a phone, room for a name on a wide screen
SMALLEST = 15  # a part of the bar has to be this long to hold its number
SCALE = "The days include waiting time."


@dataclass(frozen=True)
class Layout:
    """The measures of one drawing."""

    wide: int
    edge: int
    size: float
    title: float
    names: int  # the room for the names of the lanes. Without it, the steps stand one below the other

    @property
    def across(self) -> int:
        return self.wide - 2 * self.edge


WIDE = Layout(838, 20, 14, 28, LANE_NAME)
PHONE = Layout(390, 16, 13, 20, 0)


def days(acts: Iterable[Act]) -> int:
    return sum(act.days for act in acts)


def sides(process: Process) -> tuple[tuple[str, tuple[Act, ...], str], ...]:
    """Both versions with their title and color."""
    def title(name: str, acts: tuple[Act, ...]) -> str:
        return f"{name}: {counted(days(acts), 'business day')}"

    return ((title("Before", process.before), process.before, d.WORK),
            (title("With the new system", process.after), process.after, d.DONE))


def headline(process: Process) -> str:
    return f"{process.name}, before and after"


def block(look: Layout, longest: int, count: int) -> float:
    """How long a number of days is. The longer of the two versions takes up the whole width."""
    return (look.across - look.names) * count / longest


def _bar(look: Layout, longest: int, acts: Sequence[Act], color: str, y: float) -> Iterable[str]:
    """All days in a row, one part for each step with the number of that step."""
    x = float(look.edge)
    for number, act in enumerate(acts, 1):
        long = block(look, longest, act.days)
        if act.days:
            label = d.text(x + long / 2 - 1, y + BAR / 2 + 4.5, str(number), look.size - 1, bold=True, color=d.SHEET,
                           anchor="middle") if long >= SMALLEST else ""
            yield d.group(f"{number} {act.who}: {taken(act)}", d.box(x, y, long - 2, BAR, color, 3), label)
        x += long


def _list(look: Layout, acts: Sequence[Act], color: str, y: float) -> tuple[list[str], float]:
    """On a phone the steps stand one below the other."""
    parts, indent, right, size = [], look.edge + 22, look.wide - look.edge, look.size
    y += size
    for number, act in enumerate(acts, 1):
        lines = d.wrapped(act.text, right - indent, size)
        parts += [d.text(look.edge, y, str(number), size, bold=True, color=color),
                  d.text(indent, y, act.who, size, bold=True),
                  d.text(right, y, taken(act), size, bold=True, color=color, anchor="end"),
                  d.paragraph(indent, y + d.leading(size), lines, size)]
        y += (len(lines) + 1) * d.leading(size) + 8
    return parts, y - size


def _top(look: Layout, process: Process, whose: str) -> tuple[list[str], float]:
    """Whose process it is, the title and what the days are. On a wide screen the last two are on one line."""
    said, y, across = d.wrapped(whose, look.across, look.size), 18 + look.size * 0.8, look.across
    parts = [d.paragraph(look.edge, y, said, look.size, color=d.INK_2)]
    y += (len(said) - 1) * d.leading(look.size) + 10 + look.title * 0.8
    title = d.balanced(headline(process), across, look.title, bold=True)
    parts.append(d.paragraph(look.edge, y, title, look.title, bold=True))
    if look.names:
        return [*parts, d.text(look.wide - look.edge, y, SCALE, look.size, color=d.INK_2, anchor="end")], y
    y += (len(title) - 1) * d.leading(look.title) + d.leading(look.size) + 8
    return [*parts, d.text(look.edge, y, SCALE, look.size)], y


def draw(process: Process, whose: str, look: Layout) -> str:
    """The picture as an SVG file with its fonts inside."""
    parts, y = _top(look, process, whose)
    longest = max(days(process.before), days(process.after))
    room = lanes.Room(look.edge + look.names, look.wide - look.edge, block(look, longest, 1), look.size)
    for name, acts, color in sides(process):
        y += 38
        parts.append(d.text(look.edge, y, name, look.size + 2, bold=True))
        if look.names:
            drawn, y = lanes.draw(room, acts, color, look.edge, y + 12)
        else:
            parts += _bar(look, longest, acts, color, y + 11)
            drawn, y = _list(look, acts, color, y + 11 + BAR + 14)
        parts += drawn
    return d.picture(look.wide, round(y + 24), headline(process), parts)


def files_of(process: Process, whose: str) -> dict[str, str]:
    return {WIDE_FILE: draw(process, whose, WIDE), PHONE_FILE: draw(process, whose, PHONE)}


def files(launch: Launch) -> dict[str, str]:
    history = launch.history
    whose = f"{launch.deal.customer} · {history.label}" if history.label else history.about
    return files_of(history.process, whose) if history.process else {}


def shown(process: Process) -> str:
    """What puts the picture on a page, with every step in words for those who can't see it."""
    said = " ".join(f"{name}. " + "; ".join(f"{act.who}: {act.text}, {taken(act)}" for act in acts) + "."
                    for name, acts, _ in sides(process))
    return pictured(WIDE_FILE, PHONE_FILE, f"{headline(process)}. {said}", WIDE.wide)
