"""A thin client for Jira Cloud, and the few rich text pieces its descriptions and comments need."""

from __future__ import annotations

import random
import re
import time
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import batched

import httpx

BATCH = 50  # most items Jira creates in one call, and most ids it reconciles in one search
LINK_TYPES = ("Blocks", "Relates")  # the first one that the site has is used
PAGE = 200
SEARCH_PAGE = 100
HISTORY_PAGE = 1000
TRIES = 4
TIME_LIMIT = 30.0  # seconds
TRY_AGAIN = (409, 429, 503)
MILLISECONDS_FROM = 100_000_000_000  # a larger number counts milliseconds, a smaller one seconds
FILLED_BY_JIRA = ("project", "issuetype", "reporter")
SEARCH_FIELDS = ("summary", "labels", "status", "duedate", "parent")
KANBAN = "com.pyxis.greenhopper.jira:gh-simplified-agility-kanban"
TOKEN_PAGE = "https://id.atlassian.com/manage-profile/security/api-tokens"
SCOPES = "read:jira-user, read:jira-work and write:jira-work, plus manage:jira-configuration for --make-space"
TYPE_AGAIN = "To type it again, run: launch connect jira --again"
SITE_SHAPE = re.compile(r"[a-z0-9][a-z0-9-]*\.atlassian\.net")


class JiraError(Exception):
    """Jira refused or did not answer. `unsure` means the change may still have gone through."""

    def __init__(self, message: str, *, status: int | None = None, unsure: bool = False) -> None:
        super().__init__(message)
        self.status = status
        self.unsure = unsure


@dataclass(frozen=True)
class Created:
    id: str
    key: str


@dataclass(frozen=True)
class Issue:
    id: str
    key: str
    summary: str
    status: str
    done: bool
    due: str | None
    labels: tuple[str, ...]
    parent: str | None
    started: bool = False  # moved out of the to do group


def _issue(data: dict) -> Issue:
    fields = data["fields"]
    status = fields.get("status") or {}
    return Issue(
        id=str(data["id"]), key=data["key"], summary=fields.get("summary") or "", status=status.get("name", ""),
        done=_is_done(status), due=fields.get("duedate"), labels=tuple(fields.get("labels") or ()),
        parent=(fields.get("parent") or {}).get("key"), started=_category(status) in ("indeterminate", "done"),
    )


def _category(status: dict) -> str | None:
    return (status.get("statusCategory") or {}).get("key")


def _is_done(status: dict) -> bool:
    return _category(status) == "done"


def _json(reply: httpx.Response) -> dict:
    try:
        data = reply.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _reasons(data: dict) -> str:
    named = [f"{name}: {text}" for name, text in (data.get("errors") or {}).items()]
    return "; ".join([*(data.get("errorMessages") or []), *named])


def _refusal(reply: httpx.Response) -> str:
    status = reply.status_code
    if status == 401:
        return ("Jira did not accept the email and token. Check the email, and that the token has not expired. If the token "
                f"has scopes, it needs {SCOPES}. Make a new one at {TOKEN_PAGE} and run: launch connect jira --again")
    if status == 403:
        return "This Jira account is not allowed to do that. Ask a Jira admin for access, then try again."
    if status == 404:
        return "Jira cannot find that, or this account is not allowed to see it. Check the address and the access."
    if status == 429:
        return "Jira asked for a pause because of too many calls. Wait a few minutes, then try again."
    if status >= 500:
        return f"Jira has a problem on its side (error {status}). Wait a few minutes, then try again."
    return f"Jira refused the request: {_reasons(_json(reply)) or f'error {status}'}"


def _pause(reply: httpx.Response | None, turn: int) -> float:
    """Seconds to wait: what Jira asked for, plus a little so that calls do not line up."""
    asked = reply.headers.get("Retry-After", "") if reply is not None else ""
    return (float(asked) if asked.isdigit() else 2.0**turn) + random.random()


def _when(value: int | str) -> str:
    """A time from the history as ISO text in UTC. Jira gives a number or a date string."""
    if isinstance(value, str) and not value.isdigit():
        return datetime.fromisoformat(value).astimezone(UTC).isoformat()
    number = int(value)
    seconds = number / 1000 if number >= MILLISECONDS_FROM else number
    return datetime.fromtimestamp(seconds, UTC).isoformat()


def _marked_done(histories: Iterable[dict], done_ids: Collection[str]) -> tuple[str, str] | None:
    """Who moved an item to done last, and when. None when it is not done now."""
    moves = [
        (_when(entry["created"]), (entry.get("author") or {}).get("displayName", "Unknown"),
         str(change.get("from")), str(change.get("to")))
        for entry in histories for change in entry.get("items", []) if change.get("fieldId") == "status"
    ]
    result = None
    for at, name, before, after in sorted(moves, key=lambda move: move[0]):
        if after not in done_ids:
            result = None
        elif before not in done_ids:
            result = (name, at)
    return result


@dataclass(frozen=True)
class Jira:
    """One Jira site, seen through one account."""

    site: str
    client: httpx.Client = field(repr=False)
    sleep: Callable[[float], None] = field(default=time.sleep, repr=False)

    def _request(self, method: str, path: str, *, body: dict | None = None, params: dict | None = None,
                 repeat: bool | None = None, accept: tuple[int, ...] = ()) -> httpx.Response:
        """Make one call. Calls that are safe to repeat are tried again. Anything that creates is sent once."""
        repeat = method in ("GET", "PUT") if repeat is None else repeat
        for turn in range(TRIES):
            last = not repeat or turn == TRIES - 1
            try:
                reply = self.client.request(method, f"/rest/api/3/{path}", json=body, params=params)
            except httpx.TransportError as error:
                if last:
                    raise JiraError("Jira did not answer. Check the connection, wait a few minutes, then try again.",
                                    unsure=not repeat) from error
                self.sleep(_pause(None, turn))
                continue
            if reply.is_success or reply.status_code in accept:
                return reply
            if last or reply.status_code not in TRY_AGAIN:
                break
            self.sleep(_pause(reply, turn))
        status = reply.status_code
        raise JiraError(_refusal(reply), status=status, unsure=not repeat and (status == 429 or status >= 500))

    def browse(self, key: str) -> str:
        return f"https://{self.site}/browse/{key}"

    def cloud_id(self) -> str:
        """The number of this site, which a token with scopes needs. Anyone may ask for it, so no token goes along."""
        try:
            reply = self.client.get(f"https://{self.site}/_edge/tenant_info", auth=None)
        except httpx.TransportError as error:
            raise JiraError("Jira did not answer. Check the connection, then try again.") from error
        if not (known := _json(reply).get("cloudId")):
            raise JiraError(f"There is no Jira site at {self.site}. Use the address in your browser. {TYPE_AGAIN}")
        return known

    def me(self) -> str:
        return self._request("GET", "myself").json()["accountId"]

    def space(self, key: str) -> dict | None:
        reply = self._request("GET", f"project/{key}", accept=(404,))
        return None if reply.status_code == 404 else reply.json()

    def make_space(self, key: str, name: str) -> dict:
        """Create a team-managed Kanban space, then read it back to check it is one."""
        self._request("POST", "project", body={
            "key": key, "name": name, "projectTypeKey": "software", "projectTemplateKey": KANBAN,
            "leadAccountId": self.me(), "assigneeType": "UNASSIGNED"})
        made = self.space(key)
        if not made or not made.get("simplified"):
            raise JiraError(f"The space {key} was made, but it is not team-managed. Delete it in Jira, then choose "
                            f"Spaces, Create space, Kanban, Team-managed, with the key {key}.")
        return made

    def _listed(self, path: str, name: str) -> list[dict]:
        rows: list[dict] = []
        while True:
            data = self._request("GET", path, params={"startAt": len(rows), "maxResults": PAGE}).json()
            page = data.get(name) or []
            rows = [*rows, *page]
            if not page or len(rows) >= data.get("total", 0):
                return rows

    def work_types(self, key: str) -> dict[str, str]:
        return {row["name"]: str(row["id"]) for row in self._listed(f"issue/createmeta/{key}/issuetypes", "issueTypes")}

    def missing_fields(self, key: str, type_id: str, needed: Iterable[str]) -> tuple[list[str], list[str]]:
        """The needed fields a work type lacks, and the extra fields it insists on that nobody fills in."""
        wanted = tuple(needed)
        rows = self._listed(f"issue/createmeta/{key}/issuetypes/{type_id}", "fields")
        there = {row["fieldId"] for row in rows}
        extra = [row["fieldId"] for row in rows if row.get("required") and not row.get("hasDefaultValue")
                 and row["fieldId"] not in (*wanted, *FILLED_BY_JIRA)]
        return [name for name in wanted if name not in there], extra

    def _search(self, jql: str, ids: Sequence[int] = ()) -> list[Issue]:
        body = {"jql": jql, "fields": list(SEARCH_FIELDS), "maxResults": SEARCH_PAGE,
                **({"reconcileIssues": list(ids)} if ids else {})}
        found: list[Issue] = []
        token = None
        while True:
            page = {**body, "nextPageToken": token} if token else body
            data = self._request("POST", "search/jql", body=page, repeat=True).json()
            found = [*found, *(_issue(row) for row in data.get("issues", []))]
            token = data.get("nextPageToken")
            if data.get("isLast") or not token:
                return found

    def find(self, key: str, labels: Iterable[str], known_ids: Iterable[str]) -> dict[str, Issue]:
        """Items by label. Known ids make Jira show items it has only just stored."""
        id_groups = list(batched((int(i) for i in dict.fromkeys(known_ids) if i), BATCH)) or [()]
        found: dict[str, Issue] = {}
        for group in batched(dict.fromkeys(labels), BATCH):
            quoted = ", ".join(f'"{name}"' for name in group)
            jql = f"project = {key} AND labels in ({quoted}) ORDER BY key ASC"
            issues = [issue for ids in id_groups for issue in self._search(jql, ids)]
            for issue in issues:
                found = {**{name: issue for name in issue.labels if name in group}, **found}
        return found

    def issues_under(self, epic_key: str) -> list[Issue]:
        return self._search(f"parent = {epic_key} ORDER BY key ASC")

    def create(self, fields: dict) -> Created:
        data = self._request("POST", "issue", body={"fields": fields}).json()
        return Created(str(data["id"]), data["key"])

    def create_many(self, rows: Sequence[dict]) -> tuple[list[Created], list[str]]:
        """Create up to 50 items per call. Errors come back in the order the items were given."""
        made: list[Created] = []
        errors: list[str] = []
        for group in batched(rows, BATCH):
            reply = self._request("POST", "issue/bulk", body={"issueUpdates": [{"fields": f} for f in group]}, accept=(400,))
            data = _json(reply)
            refused = data.get("errors")
            if reply.status_code == 400 and not isinstance(refused, list):
                raise JiraError(_refusal(reply), status=400)
            ordered = sorted(refused or [], key=lambda e: e.get("failedElementNumber", 0))
            made = [*made, *(Created(str(row["id"]), row["key"]) for row in data.get("issues") or [])]
            errors = [*errors, *(_reasons(e.get("elementErrors") or {}) or "Jira gave no reason" for e in ordered)]
        return made, errors

    def update(self, key: str, fields: dict) -> None:
        self._request("PUT", f"issue/{key}", body={"fields": fields})

    def comment(self, key: str, body: dict, comment_id: str | None = None) -> str:
        """Add a comment, or rewrite the given one. A comment that is gone is written again."""
        path = f"issue/{key}/comment"
        if comment_id:
            reply = self._request("PUT", f"{path}/{comment_id}", body={"body": body}, params={"notifyUsers": "false"},
                                  accept=(404,))
            if reply.status_code != 404:
                return comment_id
        return str(self._request("POST", path, body={"body": body}).json()["id"])

    def link_blocks(self, question_key: str, requirement_key: str) -> bool:
        """Show that a question holds back a requirement. False when the site has no fitting link type."""
        reply = self._request("GET", "issueLinkType", accept=(404,))
        names = [row["name"] for row in _json(reply).get("issueLinkTypes", [])]
        name = next((n for n in LINK_TYPES if n in names), None)
        if name is None:
            return False
        # The link runs from the inward item to the outward one: "question blocks requirement".
        self._request("POST", "issueLink", repeat=True, body={  # Jira ignores a link that is already there
            "type": {"name": name}, "inwardIssue": {"key": question_key}, "outwardIssue": {"key": requirement_key}})
        return True

    def unlink(self, key: str, others: Collection[str]) -> None:
        """Take away the links that say these items hold the given one back. One that is gone already is fine."""
        ties = _json(self._request("GET", f"issue/{key}", params={"fields": "issuelinks"}))["fields"].get("issuelinks") or []
        for tie in ties:
            if tie["type"]["name"] in LINK_TYPES and (tie.get("inwardIssue") or {}).get("key") in others:
                self._request("DELETE", f"issueLink/{tie['id']}", accept=(404,))

    def done_statuses(self, key: str) -> set[str]:
        rows = self._request("GET", f"project/{key}/statuses").json()
        return {str(status["id"]) for row in rows for status in row["statuses"] if _is_done(status)}

    def done_by(self, ids: Iterable[str], done_status_ids: Collection[str]) -> dict[str, tuple[str, str]]:
        """For each item that is done now: who marked it done, and when as ISO text in UTC."""
        body = {"issueIdsOrKeys": list(ids), "fieldIds": ["status"], "maxResults": HISTORY_PAGE}
        if not body["issueIdsOrKeys"]:
            return {}
        histories: dict[str, list[dict]] = {}
        token = None
        while True:
            page = {**body, "nextPageToken": token} if token else body
            data = self._request("POST", "changelog/bulkfetch", body=page, repeat=True).json()
            for row in data.get("issueChangeLogs", []):
                item = str(row["issueId"])
                histories = {**histories, item: [*histories.get(item, []), *row["changeHistories"]]}
            token = data.get("nextPageToken")
            if not token:
                break
        marked = {item: _marked_done(rows, done_status_ids) for item, rows in histories.items()}
        return {item: who for item, who in marked.items() if who}


def _host(site: str) -> str:
    """The site's address without the rest of a pasted link. No other address ever gets the token."""
    host = site.strip().lower().removeprefix("https://").split("/", 1)[0]
    if not SITE_SHAPE.fullmatch(host):
        raise JiraError(f"{site!r} is not a Jira site. Use the address in your browser, like name.atlassian.net. "
                        f"{TYPE_AGAIN}")
    return host


def connect(site: str, email: str, token: str, *, cloud_id: str | None = None,
            transport: httpx.BaseTransport | None = None, sleep: Callable[[float], None] = time.sleep) -> Jira:
    """Open a Jira site. A token with scopes also needs the site's cloud id."""
    host = _host(site)
    base = f"https://api.atlassian.com/ex/jira/{cloud_id}" if cloud_id else f"https://{host}"
    client = httpx.Client(base_url=base, auth=(email, token), transport=transport, timeout=TIME_LIMIT,
                          headers={"Accept": "application/json"})
    return Jira(host, client, sleep)


# Rich text. Every helper gives {} for empty text, and document() leaves those out, because Jira refuses empty text.

def _text(text: str, *marks: dict) -> dict:
    clean = re.sub(r"\s*\n\s*", " ", text or "")
    if not clean.strip():
        return {}
    return {"type": "text", "text": clean, **({"marks": list(marks)} if marks else {})}


def bold(text: str) -> dict:
    return _text(text, {"type": "strong"})


def link(text: str, url: str) -> dict:
    return _text(text, {"type": "link", "attrs": {"href": url}})


def paragraph(*parts: str | dict) -> dict:
    """A paragraph from plain text and the results of bold() and link()."""
    nodes = [node for part in parts if (node := _text(part) if isinstance(part, str) else part)]
    return {"type": "paragraph", "content": nodes} if nodes else {}


def quote(*lines: str) -> dict:
    inside = [part for line in lines if (part := paragraph(line))]
    return {"type": "blockquote", "content": inside} if inside else {}


def bullets(items: Iterable[Sequence[str | dict]]) -> dict:
    """A bulleted list. Each item is given as the parts of a paragraph."""
    rows = [{"type": "listItem", "content": [inside]} for item in items if (inside := paragraph(*item))]
    return {"type": "bulletList", "content": rows} if rows else {}


def document(blocks: Iterable[dict]) -> dict:
    return {"type": "doc", "version": 1, "content": [block for block in blocks if block]}
