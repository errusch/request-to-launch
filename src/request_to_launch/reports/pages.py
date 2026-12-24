"""Links from a document to the pages of the deal it rests on."""

from __future__ import annotations

import re
from collections.abc import Iterable

from ..models import DOCS, Deal, Line, Requirement, Source
from ..send import page_url

NONE = "none"
SHORTEST_RUN = 3  # from this many pages in a row on, only the first and the last one are named
LINKS = re.compile(r"\[([a-z]+ \d+)\]|\]\[([a-z]+ \d+)\]")


def on(records: Iterable[Requirement | Line], side: str) -> list[int]:
    """Every page of one document that says something about these records."""
    return sorted({source.page for record in records for source in getattr(record, side)})


def _runs(pages: Iterable[int]) -> list[list[int]]:
    """Pages that follow each other, in groups."""
    runs: list[list[int]] = []
    for page in sorted(set(pages)):
        runs = [*runs[:-1], [*runs[-1], page]] if runs and runs[-1][-1] == page - 1 else [*runs, [page]]
    return runs


def listed(doc: str, pages: Iterable[int]) -> str:
    """Page numbers that open the document. Where each one leads stands at the end of the page."""
    parts = [f"[{run[0]}][{doc} {run[0]}] to [{run[-1]}][{doc} {run[-1]}]" if len(run) >= SHORTEST_RUN
             else ", ".join(f"[{page}][{doc} {page}]" for page in run) for run in _runs(pages)]
    return ", ".join(parts) or NONE


def named(deal: Deal, sources: Iterable[Source]) -> str:
    """Like "contract pages 759 to 761; request page 905"."""
    found = {doc: {source.page for source in sources if source.doc == doc} for doc in DOCS}
    return "; ".join(f"{_paper(deal, doc)} page{'s' if len(pages) > 1 else ''} {listed(doc, pages)}"
                     for doc, pages in found.items() if pages)


def _paper(deal: Deal, doc: str) -> str:
    """Background papers differ from deal to deal, so they go by the name the deal gives them."""
    return deal.document(doc).label.lower() if doc == "background" and deal.has(doc) else doc


def with_addresses(deal: Deal, text: str) -> str:
    """The page with the address of each link in it."""
    used = sorted({name for found in LINKS.findall(text) for name in found if name},
                  key=lambda name: (name.split()[0], int(name.split()[1])))
    if not used:
        return text
    lines = [f"[{name}]: {page_url(deal, Source(name.split()[0], int(name.split()[1]), ''))}" for name in used]
    return "\n".join((text, *lines)) + "\n"
