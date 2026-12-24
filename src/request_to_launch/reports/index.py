"""The front page of the launch folder: what happened, and which document shows what."""

from __future__ import annotations

from collections.abc import Mapping

from ..days import Launch
from .markdown import paper, table
from .names import header
from .timeline import shown


def write(launch: Launch, documents: Mapping[str, tuple[str, str]]) -> str:
    """``documents`` holds the title and one or two sentences for each file."""
    rows = [(f"[{title}]({name})", said) for name, (title, said) in documents.items()]
    return paper("The launch, from kickoff to closeout", header(launch), launch.history.summary, shown(launch),
                 "## Documents", table(("Document", "What is in it"), rows))
