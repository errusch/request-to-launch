"""Finds won deals in Salesforce and keeps five launch fields on them up to date."""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import httpx

from .models import Deal

API = "/services/data/v68.0"
HOST_ENDING = ".my.salesforce.com"
HOST_SHAPE = re.compile(r"[a-z0-9.-]*[a-z0-9]" + re.escape(HOST_ENDING))
TIME_LIMIT = 30.0  # seconds for one call
TRIES = 4
PAUSE = 1.0  # seconds before the second try, doubled after that
SERVER_TROUBLE = 500
WON_STAGE = "Closed Won"
STATUSES = ("Plan sent", "At risk", "Launched")

TYPE_AGAIN = "run: launch connect salesforce --again"
NO_ACCESS = ("Check that the permission set is assigned to the app's user and covers deals (Opportunity) and customers "
             "(Account).")

# What to do about a refusal, by Salesforce's error code first and then by the HTTP status.
ADVICE = {
    "INVALID_FIELD": "Check that the field named here exists and that the permission set can read and edit it.",
    "INVALID_TYPE": NO_ACCESS,
    "INSUFFICIENT_ACCESS_OR_READONLY": "The app's user can see this deal but may not change it. Share the deal with that "
                                       "user as Read/Write.",
    "REQUEST_LIMIT_EXCEEDED": "The daily call limit is used up. Try again tomorrow.",
    401: "Check that the app is still switched on in Salesforce.",
    403: "Check the permission set of the user the app runs as.",
    404: f"{NO_ACCESS} If deal.json has a salesforce_id, check that too.",
}


class SalesforceError(Exception):
    """Salesforce refused, did not answer, or is not set up for this."""


@dataclass(frozen=True)
class Field:
    """One field the owner adds to the Opportunity in Setup."""

    label: str
    api_name: str
    type: str


FIELDS = (
    Field("Launch plan", "Launch_plan__c", "URL"),
    Field("Launch status", "Launch_status__c", "Picklist"),
    Field("Items to settle", "Items_to_settle__c", "Number"),
    Field("Next date at risk", "Next_date_at_risk__c", "Date"),
    Field("Who has to act", "Who_has_to_act__c", "Text 255"),
)
READ_FIELDS = {"Amount": "Amount", "Account Name": "AccountId"}  # what the search for deals reads and a person can hide


@dataclass(frozen=True)
class WonDeal:
    """A won deal that has no launch plan yet."""

    id: str
    name: str
    account: str | None
    amount: str | None  # dollars and cents, like 87955.25
    close_date: str


@dataclass(frozen=True)
class DealStatus:
    """What the five launch fields should say."""

    plan_url: str
    status: str
    items_to_settle: int
    next_date: str | None
    who: str | None

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise SalesforceError(f"Launch status cannot be {self.status!r}. Use one of: {', '.join(STATUSES)}.")


def soql_text(value: str) -> str:
    """A value in quotes, safe to put in a query."""
    escaped = value.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def _reason(response: httpx.Response) -> tuple[str, str]:
    """Salesforce's own message and error code. Sign-in and data calls word them differently."""
    try:
        body = response.json()
    except ValueError:
        body = None
    first = body[0] if isinstance(body, list) and body else body
    if not isinstance(first, dict):
        return "No reason given", f"HTTP {response.status_code}"
    message = first.get("message") or first.get("error_description") or "No reason given"
    return message, first.get("errorCode") or first.get("error") or f"HTTP {response.status_code}"


def _refusal(response: httpx.Response) -> SalesforceError:
    message, code = _reason(response)
    advice = ADVICE.get(code) or ADVICE.get(response.status_code) or "Fix that and run it again."
    return SalesforceError(f"Salesforce refused: {message.rstrip('.')} ({code}). {advice}")


def _host(domain: str) -> str:
    """The plain host name. Anything else could send the secret to another server."""
    host = domain.strip().lower().removeprefix("https://").rstrip("/")
    if not HOST_SHAPE.fullmatch(host):
        raise SalesforceError(f"The address has to be the one in Setup, My Domain, like name{HOST_ENDING}. "
                              f"To type it again, {TYPE_AGAIN}")
    return host


class Salesforce:
    """A signed-in connection. Use connect() to get one."""

    def __init__(self, host: str, client_id: str, client_secret: str, http: httpx.Client,
                 sleep: Callable[[float], None]) -> None:
        self.host, self._http, self._sleep = host, http, sleep
        self._login = {"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret}
        self._sign_in()

    def __repr__(self) -> str:
        return f"Salesforce({self.host})"

    def browse(self, record_id: str) -> str:
        return f"https://{self.host}/{record_id}"

    def missing_fields(self) -> list[str]:
        """Labels of the launch fields that are not there or cannot be edited, then of the others that are hidden."""
        fields = self._call("GET", f"{API}/sobjects/Opportunity/describe").json()["fields"]
        can_edit = {field["name"]: field["updateable"] for field in fields}
        return [*(field.label for field in FIELDS if not can_edit.get(field.api_name)),
                *(label for label, name in READ_FIELDS.items() if name not in can_edit)]

    def won_without_plan(self) -> list[WonDeal]:
        """Won deals that still need a launch plan, newest first."""
        records = self._query(
            "SELECT Id, Name, Amount, CloseDate, Account.Name FROM Opportunity "
            "WHERE IsWon = true AND Launch_plan__c = null ORDER BY CloseDate DESC"
        )
        return [_won_deal(record) for record in records]

    def update_deal(self, opportunity_id: str, status: DealStatus) -> None:
        """Write the five launch fields and nothing else."""
        self._call("PATCH", f"{API}/sobjects/Opportunity/{opportunity_id}", {
            "Launch_plan__c": status.plan_url,
            "Launch_status__c": status.status,
            "Items_to_settle__c": status.items_to_settle,
            "Next_date_at_risk__c": status.next_date,
            "Who_has_to_act__c": status.who,
        })

    def find_or_make_deal(self, deal: Deal, close_date: str) -> str:
        """The deal's Salesforce id. Makes the account and the deal only when they are not there."""
        if known := deal.salesforce_id or self.find_deal(deal):
            return known
        account = self._find_account(deal)
        if account is None:
            account = self._make("Account", {"Name": deal.customer}, lambda: self._find_account(deal))
        values = {
            "Name": deal.title, "AccountId": account, "StageName": WON_STAGE, "CloseDate": close_date,
            **({"Amount": float(deal.value)} if deal.value else {}),
        }
        return self._make("Opportunity", values, lambda: self.find_deal(deal))

    def find_deal(self, deal: Deal) -> str | None:
        """The id of the deal with this name and customer, or None."""
        records = self._query(
            f"SELECT Id FROM Opportunity WHERE Name = {soql_text(deal.title)} AND Account.Name = {soql_text(deal.customer)}"
        )
        if len(records) > 1:
            raise SalesforceError(
                f"Salesforce has {len(records)} deals called {deal.title} for {deal.customer}. "
                "Put the id of the right one in deal.json as salesforce_id."
            )
        return records[0]["Id"] if records else None

    def _find_account(self, deal: Deal) -> str | None:
        records = self._query(f"SELECT Id FROM Account WHERE Name = {soql_text(deal.customer)} ORDER BY CreatedDate")
        return records[0]["Id"] if records else None

    def _make(self, kind: str, values: dict[str, Any], find: Callable[[], str | None]) -> str:
        """Create one record. When no answer comes back, look for it instead of sending it again."""
        response = self._send("POST", f"{API}/sobjects/{kind}/", values)
        if response is None:
            if made := find():
                return made
            raise SalesforceError(f"Salesforce did not confirm the new {kind}. Run it again. It looks for it first.")
        if not response.is_success:
            raise _refusal(response)
        return response.json()["id"]

    def _query(self, soql: str) -> list[dict[str, Any]]:
        page = self._call("GET", f"{API}/query", params={"q": soql}).json()
        records = page["records"]
        while not page["done"]:
            page = self._call("GET", page["nextRecordsUrl"]).json()
            records = [*records, *page["records"]]
        return records

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None,
              params: dict[str, str] | None = None) -> httpx.Response:
        """A read or an update, which are safe to repeat."""
        response = self._send(method, path, body, params, tries=TRIES)
        if response is None:
            raise SalesforceError(
                f"Salesforce did not answer or had a fault of its own, {TRIES} times in a row. "
                "Check the connection and try again later."
            )
        if not response.is_success:
            raise _refusal(response)
        return response

    def _send(self, method: str, path: str, body: dict[str, Any] | None = None,
              params: dict[str, str] | None = None, tries: int = 1) -> httpx.Response | None:
        """Send with the token, and once more with a new token when the old one has run out."""
        for renewed in (False, True):
            headers = {"Authorization": f"Bearer {self._token}"}
            request = self._http.build_request(method, self._base + path, json=body, params=params, headers=headers)
            response = self._answer(request, tries)
            if renewed or response is None or response.status_code != httpx.codes.UNAUTHORIZED:
                break
            self._sign_in()
        return response

    def _answer(self, request: httpx.Request, tries: int) -> httpx.Response | None:
        """The reply, or None when the network or Salesforce itself failed every time."""
        for turn in range(tries):
            if turn:
                self._sleep(PAUSE * 2 ** (turn - 1))
            try:
                response = self._http.send(request)
            except httpx.TransportError:
                continue
            if response.status_code < SERVER_TROUBLE:
                return response
        return None

    def _sign_in(self) -> None:
        request = self._http.build_request("POST", f"https://{self.host}/services/oauth2/token", data=self._login)
        response = self._answer(request, TRIES)
        if response is None:
            raise SalesforceError(
                f"{self.host} did not answer or had a fault of its own. Check the connection and try again. "
                f"If the address is wrong, {TYPE_AGAIN}"
            )
        if not response.is_success:
            message, code = _reason(response)
            raise SalesforceError(
                f"Salesforce refused the sign-in: {message.rstrip('.')} ({code}). Check the consumer key and the consumer "
                "secret, and that the app has a Run As user in its policies. A new app can take about 30 minutes to work. "
                f"To type the values again, {TYPE_AGAIN}"
            )
        reply = response.json()
        self._token, self._base = reply["access_token"], reply["instance_url"].rstrip("/")


def _won_deal(record: dict[str, Any]) -> WonDeal:
    amount = record["Amount"]
    return WonDeal(
        id=record["Id"], name=record["Name"], account=(record["Account"] or {}).get("Name"),
        amount=None if amount is None else f"{Decimal(str(amount)):.2f}", close_date=record["CloseDate"],
    )


def connect(domain: str, client_id: str, client_secret: str, *, transport: httpx.BaseTransport | None = None,
            sleep: Callable[[float], None] = time.sleep) -> Salesforce:
    """Sign in to the org at its My Domain host."""
    http = httpx.Client(transport=transport, timeout=TIME_LIMIT)
    return Salesforce(_host(domain), client_id, client_secret, http, sleep)
