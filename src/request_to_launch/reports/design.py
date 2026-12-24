"""The system design: folders, document types with how long they are kept, rights and workflows."""

from __future__ import annotations

from collections.abc import Collection

from ..days import Launch
from ..groundwork import Setting
from . import names
from .markdown import paper, table


def _listed(title: str, items: Collection[str]) -> str:
    return f"## {title}\n\n" + "\n".join(f"- {one}" for one in items) if items else ""


def _safety(launch: Launch, settings: Collection[Setting]) -> str:
    rows = [(one.topic, one.text, names.test_links(launch, one.rows)) for one in settings]
    return "## Sign-in, connections and safety\n\n" + table(("", "How it is set up", "Requirement"), rows) if rows else ""


def outcome(launch: Launch) -> str:
    if launch.history.design is None:
        return ""
    return "The folders, the document types and how long each is kept, who may open what, and the workflows."


def write(launch: Launch) -> str:
    design = launch.history.design
    if design is None:
        return ""
    kinds = table(("Document type", "Filed by", "Details it needs", "Kept"),
                  [(kind.name, kind.department, kind.details, kind.kept) for kind in design.kinds])
    rights = table(("Group", *design.areas), [(f"{one.group}<br>{one.people}", *one.may) for one in design.rights])
    flows = table(("Workflow", "Starts when", "Goes to", "Ends when"),
                  [(one.name, one.starts, one.route, one.ends) for one in design.flows])
    return paper("System design", names.header(launch), design.lead,
                 f"The design covers these requirements: {names.test_links(launch, design.rows)}.",
                 _listed("Folders", design.folders),
                 f"## Document types\n\n{design.kinds_lead}\n\n{kinds}", f"## Who may do what\n\n{rights}",
                 f"## Workflows\n\n{flows}", _listed("Forms", design.forms), _safety(launch, design.safety))
