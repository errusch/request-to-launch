"""Stand-ins for Jira, Salesforce and the clock. No test ever leaves this computer."""

import json
import re
import time

import httpx
import pytest

from request_to_launch.jira import connect

SITE = "example.atlassian.net"
STATES = {"to do": ("1", "new"), "working": ("2", "indeterminate"), "done": ("3", "done")}


@pytest.fixture
def central_time(monkeypatch):
    """Sets the clock of this computer to six hours behind UTC, wherever the test runs."""
    monkeypatch.setenv("TZ", "CST6")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


class FakeJira:
    """Keeps items in memory and answers the calls the tool makes, shaped like the documentation."""

    def __init__(self):
        self.issues, self.links, self.comments, self.writes, self.waits = {}, [], [], [], []
        self.space_there = True
        self.task_fields = ["summary", "description", "labels", "duedate", "parent"]
        self.required = []
        self.refuse = {}  # start of a summary -> reason
        self.lost = set()  # paths where the item is made but the reply never arrives
        self.down = {}  # path ending -> status
        self.down_after_bulk = {}  # the same, but only once a batch was made
        self.hidden = set()  # numbers search only shows when they are asked for by id
        self.token_works = True
        self.states = {}  # key -> name of a state
        self.history = {}  # key -> (who, when) of the move to done
        self.notes = {}  # comment id -> text of all its blocks

    def client(self):
        return connect(SITE, "me@example.com", "x", transport=httpx.MockTransport(self.handle),
                       sleep=self.waits.append)

    def handle(self, request):
        path = request.url.path.removeprefix("/rest/api/3/")
        body = json.loads(request.content) if request.content else {}
        for ending, status in self.down.items():
            if request.method != "GET" and path.endswith(ending):
                return httpx.Response(status, json={"errorMessages": ["Refused"]})
        if request.method == "GET":
            return self.read(path)
        if path == "search/jql":
            return self.search(body)
        if path == "changelog/bulkfetch":
            return self.changes(body)
        self.writes.append((request.method, path, body))
        reply = self.write(request.method, path, body)
        if path in self.lost:
            raise httpx.ReadTimeout("slow", request=request)
        return reply

    def read(self, path):
        if path == "myself":
            return httpx.Response(200 if self.token_works else 401, json={"accountId": "abc"})
        if path.endswith("/statuses"):
            rows = [{"id": number, "statusCategory": {"key": group}} for number, group in STATES.values()]
            return httpx.Response(200, json=[{"statuses": rows}])
        if path.startswith("project/"):
            return httpx.Response(200 if self.space_there else 404, json={"id": "1", "simplified": True})
        if key := re.fullmatch(r"issue/([^/]+)", path):
            ties = [{"id": str(n), "type": {"name": "Blocks"}, "inwardIssue": {"key": one}}
                    for n, (one, other) in enumerate(self.links) if other == key[1]]
            return httpx.Response(200, json={"fields": {"issuelinks": ties}})
        if path == "issueLinkType":
            return httpx.Response(200, json={"issueLinkTypes": [{"name": "Blocks"}]})
        if path.endswith("/issuetypes"):
            types = [{"id": "1", "name": "Epic"}, {"id": "2", "name": "Task"}]
            return httpx.Response(200, json={"issueTypes": types, "total": 2})
        names = self.task_fields if path.endswith("/2") else ["summary", "description", "labels"]
        rows = [{"fieldId": name, "required": name in self.required} for name in [*names, *self.required]]
        return httpx.Response(200, json={"fields": rows, "total": len(rows)})

    def row(self, key):
        number, group = STATES[self.states.get(key, "to do")]
        status = {"id": number, "name": group, "statusCategory": {"key": group}}
        return {"id": self.issues[key]["id"], "key": key, "fields": {**self.issues[key]["fields"], "status": status}}

    def search(self, body):
        if under := re.match(r"parent = (\S+)", body["jql"]):
            keys = [key for key, i in self.issues.items() if i["fields"].get("parent") == {"key": under[1]}]
        else:
            wanted = set(re.findall(r'"([^"]+)"', body["jql"]))
            keys = [key for key, i in self.issues.items() if wanted & set(i["fields"]["labels"])
                    and (i["id"] not in self.hidden or int(i["id"]) in body.get("reconcileIssues", []))]
        return httpx.Response(200, json={"issues": [self.row(key) for key in keys], "isLast": True})

    def changes(self, body):
        rows = [{"issueId": i["id"], "changeHistories": [{
                    "created": self.history[key][1], "author": {"displayName": self.history[key][0]},
                    "items": [{"fieldId": "status", "from": "1", "to": "3"}]}]}
                for key, i in self.issues.items() if key in self.history and i["id"] in body["issueIdsOrKeys"]]
        return httpx.Response(200, json={"issueChangeLogs": rows})

    def add(self, fields):
        number = len(self.issues) + 1
        key = f"LAUNCH-{number}"
        self.issues[key] = {"id": str(10050 + number), "fields": fields}
        return {"id": str(10050 + number), "key": key}

    def write(self, method, path, body):
        if path == "project":
            self.space_there = True
            return httpx.Response(201, json={"id": 1, "key": body["key"]})
        if path == "issue":
            return httpx.Response(201, json=self.add(body["fields"]))
        if path == "issue/bulk":
            self.down = {**self.down, **self.down_after_bulk}
            return self.bulk([entry["fields"] for entry in body["issueUpdates"]])
        if path == "issueLink":
            tie = (body["inwardIssue"]["key"], body["outwardIssue"]["key"])
            self.links = [*self.links, *([tie] if tie not in self.links else [])]
            return httpx.Response(201)
        if method == "DELETE" and path.startswith("issueLink/"):
            self.links = [tie for number, tie in enumerate(self.links) if number != int(path.partition("/")[2])]
            return httpx.Response(204)
        if "/comment" in path:
            return self.write_note(path, body["body"])
        self.issues[path.split("/")[1]]["fields"].update(body["fields"])
        return httpx.Response(204)

    def write_note(self, path, body):
        key, _, known = path.removeprefix("issue/").partition("/comment")
        number = known.strip("/") or str(len(self.notes) + 7)
        self.notes[number] = words(body)
        if not known:
            self.comments.append((key, " ".join(self.notes[number])))
        return httpx.Response(200 if known else 201, json={"id": number})

    def bulk(self, rows):
        made, errors = [], []
        for number, fields in enumerate(rows):
            reason = next((why for start, why in self.refuse.items() if fields["summary"].startswith(start)), None)
            if reason:
                errors.append({"status": 400, "failedElementNumber": number,
                               "elementErrors": {"errorMessages": [], "errors": {"duedate": reason}}})
            else:
                made.append(self.add(fields))
        return httpx.Response(201 if made else 400, json={"issues": made, "errors": errors})

    def key(self, item_id):
        return next(key for key, i in self.issues.items() if i["fields"]["summary"].startswith(f"{item_id} "))


def words(body):
    """All the text of a rich text body, one line per block or list item."""
    def inside(node):
        return node.get("text", "") + "".join(inside(child) for child in node.get("content", []))

    blocks = [row for block in body["content"] for row in (block["content"] if block["type"] == "bulletList" else [block])]
    return [inside(block) for block in blocks]


class FakeSales:
    """The few calls the tool makes to Salesforce, kept in memory."""

    host = "example.my.salesforce.com"

    def __init__(self, deal_id=None, won=()):
        self.deal_id, self.won, self.made, self.updates, self.missing = deal_id, list(won), [], [], []
        self.refusal = None  # the error that every change to a deal ends with

    def browse(self, record_id):
        return f"https://{self.host}/{record_id}"

    def missing_fields(self):
        return self.missing

    def won_without_plan(self):
        return self.won

    def find_deal(self, deal):
        return self.deal_id

    def find_or_make_deal(self, deal, close_date):
        if self.deal_id is None:
            self.made.append((deal.title, close_date))
            self.deal_id = "006NEW"
        return self.deal_id

    def update_deal(self, deal_id, status):
        if self.refusal:
            raise self.refusal
        self.updates.append((deal_id, status))
