"""Signs in to Jira and Salesforce and handles the first-time setup: which values to store and what is still missing."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import httpx

from . import jira, salesforce, secrets
from .models import replace
from .send import SPACE_KEY, SPACE_NAME, check_space

NOT_LET_IN = (401, 404)  # a wrong token, a token with scopes, or no site at this address at all
KEEP = "press Enter to keep the one you have"


@dataclass(frozen=True)
class Question:
    """How to ask the owner for one value. A hidden one never shows on the screen."""

    name: str
    text: str
    hidden: bool = False


QUESTIONS = (
    Question("JIRA_SITE", "Jira address, like name.atlassian.net"),
    Question("JIRA_EMAIL", "Email address you use for Jira"),
    Question("JIRA_TOKEN", f"Make an API token at {jira.TOKEN_PAGE}. If you make it with scopes, choose {jira.SCOPES}.\n"
                           "API token", hidden=True),
    Question("SF_DOMAIN", "Address in Salesforce under Setup, My Domain, like name.my.salesforce.com"),
    Question("SF_CLIENT_ID", "Consumer key of the External Client App", hidden=True),
    Question("SF_CLIENT_SECRET", "Consumer secret of the same app", hidden=True),
)


def _worded(question: Question, is_stored: bool) -> Question:
    """The question as it stands on the screen."""
    notes = ", ".join(note for note, fits in (("stays hidden", question.hidden), (KEEP, is_stored)) if fits)
    return replace(question, text=f"{question.text} ({notes}): " if notes else f"{question.text}: ")


def fill(service: str, ask: Callable[[Question], str], *, again: bool = False) -> None:
    """Ask for every value that is not stored yet, or for all of them, and keep them in Keychain.

    An empty answer keeps a value that is already stored.
    """
    stored = secrets.status(service)
    for question in QUESTIONS:
        if question.name in stored and (again or not stored[question.name]):
            answer = ask(_worded(question, stored[question.name]))
            if answer.strip() or not stored[question.name]:
                secrets.store(question.name, answer)


def is_set_up(service: str) -> bool:
    return all(secrets.status(service).values())


def open_jira(*, transport: httpx.BaseTransport | None = None) -> jira.Jira:
    """Sign in to Jira. A token with scopes only works through Atlassian's shared address, so that is tried second.

    Asking for that address also shows whether there is a Jira site at all.
    """
    values = secrets.load("jira")
    given = values["JIRA_SITE"], values["JIRA_EMAIL"], values["JIRA_TOKEN"]
    client = jira.connect(*given, transport=transport)
    try:
        client.me()
    except jira.JiraError as error:
        if error.status not in NOT_LET_IN:
            raise
        client = jira.connect(*given, cloud_id=client.cloud_id(), transport=transport)
        client.me()
    return client


def open_salesforce() -> salesforce.Salesforce:
    values = secrets.load("salesforce")
    return salesforce.connect(values["SF_DOMAIN"], values["SF_CLIENT_ID"], values["SF_CLIENT_SECRET"])


def jira_lines(client: jira.Jira, *, make_space: bool = False) -> list[str]:
    """Whether Jira can take the plan. Only makes the space when that was asked for."""
    lines = [f"Jira: signed in to {client.site}."]
    if client.space(SPACE_KEY) is None and make_space:
        client.make_space(SPACE_KEY, SPACE_NAME)
        lines = [*lines, f"Made the space {SPACE_NAME}: {client.browse(SPACE_KEY)}"]
    check_space(client, SPACE_KEY)
    return [*lines, f"The {SPACE_KEY} space is there, with every field the plan needs."]


def salesforce_lines(client: salesforce.Salesforce) -> list[str]:
    """Whether the app can use every field it needs on the deal, with the clicks for those it cannot."""
    lines, missing = [f"Salesforce: signed in to {client.host}."], client.missing_fields()
    if not missing:
        return [*lines, "The deal has all five launch fields."]
    if ours := [f"{field.label} ({field.type})" for field in salesforce.FIELDS if field.label in missing]:
        lines = [*lines, f"Missing on the deal, or locked for this app: {', '.join(ours)}.",
                 "Add each one in Setup, Object Manager, Opportunity, Fields & Relationships, New. "
                 "Give the app's permission set edit access."]
    if "Launch status" in missing:
        lines = [*lines, f"The values of Launch status are: {', '.join(salesforce.STATUSES)}."]
    if hidden := [label for label in salesforce.READ_FIELDS if label in missing]:
        lines = [*lines, f"Hidden from this app: {', '.join(hidden)}.",
                 "Select the Read Access box for each one in Setup, Permission Sets, this app's permission set, "
                 "Object Settings, Opportunities, Edit."]
    return lines
