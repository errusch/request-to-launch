import json
from urllib.parse import parse_qs

import httpx
import pytest

from request_to_launch import salesforce
from request_to_launch.models import Deal, replace
from request_to_launch.salesforce import DealStatus, SalesforceError, WonDeal

DOMAIN = "example.my.salesforce.com"
SECRET = "the-client-secret"
DATA = "/services/data/v68.0"
DEAL = Deal("cooper-city", "Laserfiche document management system", "Cooper City, Florida", "Global Solutions Group",
            "https://example.org/packet.pdf", (), value="87955.25")
STATUS = DealStatus("https://example.atlassian.net/browse/LAUNCH-1", "Plan sent", 9, "2027-01-15", "Project manager")


def error(status, code, message="It went wrong"):
    return httpx.Response(status, json=[{"message": message, "errorCode": code}])


def found(*records, **more):
    return httpx.Response(200, json={"totalSize": len(records), "done": True, "records": list(records), **more})


def made(record_id):
    return httpx.Response(201, json={"id": record_id, "success": True, "errors": []})


class Org:
    """Stands in for Salesforce: gives out tokens, then the prepared replies in order."""

    def __init__(self, *replies, token=None):
        self.replies, self.token = list(replies), token
        self.calls, self.token_calls, self.waits = [], [], []

    def __call__(self, request):
        if request.url.path == "/services/oauth2/token":
            self.token_calls.append(request)
            good = {"access_token": f"token-{len(self.token_calls)}", "instance_url": f"https://{DOMAIN}"}
            return self.token or httpx.Response(200, json=good)
        self.calls.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def connect(self, domain=DOMAIN):
        return salesforce.connect(domain, "the-client-id", SECRET, transport=httpx.MockTransport(self),
                                  sleep=self.waits.append)

    def queries(self):
        return [r.url.params["q"] for r in self.calls if "q" in r.url.params]

    def posts(self):
        return [(r.url.path, json.loads(r.content)) for r in self.calls if r.method == "POST"]


def test_one_token_is_used_for_the_whole_run():
    org = Org(found(), found())
    client = org.connect()
    client.won_without_plan()
    client.won_without_plan()
    assert len(org.token_calls) == 1
    asked = org.token_calls[0]
    assert (asked.method, asked.url.host) == ("POST", DOMAIN)
    assert parse_qs(asked.content.decode()) == {
        "grant_type": ["client_credentials"], "client_id": ["the-client-id"], "client_secret": [SECRET],
    }
    assert org.calls[0].headers["Authorization"] == "Bearer token-1"


def test_a_pasted_web_address_works_as_the_domain():
    org = Org()
    org.connect(f"https://{DOMAIN}/")
    assert org.token_calls[0].url.host == DOMAIN


@pytest.mark.parametrize("domain", [
    "login.salesforce.com", "example.lightning.force.com", f"http://{DOMAIN}", f"other.example/{DOMAIN}",
    f"other.example?{DOMAIN}", f"other.example#{DOMAIN}", f"name@{DOMAIN}", ".my.salesforce.com",
])
def test_another_host_never_gets_the_secret(domain):
    org = Org()
    with pytest.raises(SalesforceError, match="My Domain.*run: launch connect salesforce --again"):
        org.connect(domain)
    assert org.token_calls == []


def test_repr_hides_the_secret_and_the_token():
    shown = repr(Org().connect())
    assert DOMAIN in shown
    assert SECRET not in shown
    assert "token-1" not in shown


def test_a_refused_sign_in_says_why_but_not_the_secret():
    reply = httpx.Response(400, json={"error": "invalid_client", "error_description": "invalid client credentials"})
    with pytest.raises(SalesforceError) as caught:
        Org(token=reply).connect()
    assert str(caught.value) == (
        "Salesforce refused the sign-in: invalid client credentials (invalid_client). Check the consumer key and the "
        "consumer secret, and that the app has a Run As user in its policies. A new app can take about 30 minutes to "
        "work. To type the values again, run: launch connect salesforce --again")


def test_a_refused_sign_in_mentions_the_run_as_user():
    reply = httpx.Response(400, json={"error": "invalid_grant", "error_description": "no client credentials user enabled"})
    with pytest.raises(SalesforceError, match="no client credentials user enabled.*Run As"):
        Org(token=reply).connect()


def test_an_expired_token_is_renewed_once():
    org = Org(error(401, "INVALID_SESSION_ID"), found())
    assert org.connect().won_without_plan() == []
    assert len(org.token_calls) == 2
    assert org.calls[1].headers["Authorization"] == "Bearer token-2"


def test_a_second_401_stops():
    org = Org(error(401, "INVALID_SESSION_ID"), error(401, "INVALID_SESSION_ID"))
    with pytest.raises(SalesforceError, match="INVALID_SESSION_ID"):
        org.connect().won_without_plan()
    assert len(org.token_calls) == 2


def described(*names, locked=()):
    return httpx.Response(200, json={"fields": [{"name": n, "updateable": n not in locked} for n in names]})


def test_no_field_is_missing_when_all_can_be_edited():
    org = Org(described("Amount", "AccountId", *(f.api_name for f in salesforce.FIELDS)))
    assert org.connect().missing_fields() == []
    assert org.calls[0].url.path == f"{DATA}/sobjects/Opportunity/describe"


def test_absent_and_read_only_fields_are_named():
    names = [f.api_name for f in salesforce.FIELDS if f.label != "Launch status"]
    seen = Org(described("Amount", "AccountId", *names, locked=("Launch_plan__c",))).connect().missing_fields()
    assert seen == ["Launch plan", "Launch status"]


def test_the_amount_and_the_customer_only_have_to_be_visible():
    five = [f.api_name for f in salesforce.FIELDS]
    assert Org(described(*five)).connect().missing_fields() == ["Amount", "Account Name"]
    assert Org(described(*five, "Amount", "AccountId", locked=("Amount", "AccountId"))).connect().missing_fields() == []


def won(number, **changes):
    return {"Id": f"006{number}", "Name": f"Deal {number}", "Amount": 87955.25, "CloseDate": "2026-12-01",
            "Account": {"Name": "Cooper City, Florida"}, **changes}


def test_won_deals_come_from_every_page():
    more = f"{DATA}/query/01g-2000"
    org = Org(found(won(1), done=False, nextRecordsUrl=more), found(won(2, Amount=None, Account=None)))
    assert org.connect().won_without_plan() == [
        WonDeal("0061", "Deal 1", "Cooper City, Florida", "87955.25", "2026-12-01"),
        WonDeal("0062", "Deal 2", None, None, "2026-12-01"),
    ]
    assert "WHERE IsWon = true AND Launch_plan__c = null" in org.queries()[0]
    assert org.calls[1].url.path == more


def test_an_update_sends_only_the_five_fields():
    org = Org(httpx.Response(204))
    org.connect().update_deal("0061", STATUS)
    call = org.calls[0]
    assert (call.method, call.url.path) == ("PATCH", f"{DATA}/sobjects/Opportunity/0061")
    assert json.loads(call.content) == {
        "Launch_plan__c": "https://example.atlassian.net/browse/LAUNCH-1", "Launch_status__c": "Plan sent",
        "Items_to_settle__c": 9, "Next_date_at_risk__c": "2027-01-15", "Who_has_to_act__c": "Project manager",
    }


def test_an_update_clears_the_date_and_the_person():
    org = Org(httpx.Response(204))
    org.connect().update_deal("0061", DealStatus("https://example.org", "Launched", 0, None, None))
    sent = json.loads(org.calls[0].content)
    assert sent["Next_date_at_risk__c"] is None
    assert sent["Who_has_to_act__c"] is None
    assert sent["Items_to_settle__c"] == 0


def test_a_status_outside_the_list_is_refused():
    with pytest.raises(SalesforceError, match="Plan sent, At risk, Launched"):
        DealStatus("https://example.org", "Done", 0, None, None)


@pytest.mark.parametrize(("status", "code", "advice"), [
    (400, "INVALID_FIELD", "the field named here exists and that the permission set can read and edit it"),
    (400, "INVALID_TYPE", "the permission set is assigned to the app's user and covers deals .* and customers"),
    (403, "INSUFFICIENT_ACCESS_OR_READONLY", "Share the deal with that user as Read/Write\\.$"),
    (403, "INSUFFICIENT_ACCESS", "permission set"), (403, "REQUEST_LIMIT_EXCEEDED", "tomorrow"),
    (404, "NOT_FOUND", "the permission set is assigned to the app's user .* deal.json has a salesforce_id, check that too"),
])
def test_a_refusal_shows_the_reason_and_what_to_do(status, code, advice):
    org = Org(error(status, code, "The reason"))
    with pytest.raises(SalesforceError, match=f"The reason.*{code}.*{advice}"):
        org.connect().update_deal("0061", STATUS)
    assert len(org.calls) == 1


def test_a_refusal_that_is_not_json_is_still_readable():
    with pytest.raises(SalesforceError, match="418"):
        Org(httpx.Response(418, text="<html>")).connect().won_without_plan()


def test_a_read_is_tried_again_while_salesforce_is_busy():
    org = Org(httpx.Response(503), httpx.ConnectTimeout("slow"), found())
    assert org.connect().won_without_plan() == []
    assert org.waits == [1.0, 2.0]


def test_a_read_gives_up_after_a_few_tries():
    org = Org(*[httpx.Response(500)] * salesforce.TRIES)
    with pytest.raises(SalesforceError, match="did not answer or had a fault of its own"):
        org.connect().won_without_plan()
    assert len(org.calls) == salesforce.TRIES


def test_soql_text_is_escaped():
    assert salesforce.soql_text("Coeur d'Alene") == r"'Coeur d\'Alene'"
    assert salesforce.soql_text("a\\b") == r"'a\\b'"
    assert salesforce.soql_text("\\' OR Name != '") == r"'\\\' OR Name != \''"


def test_a_deal_that_exists_is_found_and_not_made():
    org = Org(found({"Id": "0061"}))
    assert org.connect().find_or_make_deal(DEAL, "2026-12-01") == "0061"
    assert org.posts() == []
    assert "Name = 'Laserfiche document management system'" in org.queries()[0]
    assert "Account.Name = 'Cooper City, Florida'" in org.queries()[0]


def test_a_known_salesforce_id_needs_no_lookup():
    org = Org()
    known = Deal.from_json({**DEAL.to_json(), "salesforce_id": "0069"})
    assert org.connect().find_or_make_deal(known, "2026-12-01") == "0069"
    assert org.calls == []


def test_two_deals_with_the_same_name_need_a_person():
    with pytest.raises(SalesforceError, match="salesforce_id"):
        Org(found({"Id": "0061"}, {"Id": "0062"})).connect().find_or_make_deal(DEAL, "2026-12-01")


def test_only_the_missing_deal_is_made():
    org = Org(found(), found({"Id": "0011"}), made("0061"))
    assert org.connect().find_or_make_deal(DEAL, "2026-12-01") == "0061"
    assert [path for path, _ in org.posts()] == [f"{DATA}/sobjects/Opportunity/"]


def test_a_missing_account_is_made_first():
    org = Org(found(), found(), made("0011"), made("0061"))
    assert org.connect().find_or_make_deal(DEAL, "2026-12-01") == "0061"
    assert org.posts()[0] == (f"{DATA}/sobjects/Account/", {"Name": "Cooper City, Florida"})
    assert org.posts()[1][1]["AccountId"] == "0011"


@pytest.mark.parametrize("lost", [httpx.ReadTimeout("slow"), httpx.Response(500)])
def test_a_create_without_an_answer_is_looked_up_and_never_repeated(lost):
    org = Org(found(), found({"Id": "0011"}), lost, found({"Id": "0061"}))
    assert org.connect().find_or_make_deal(DEAL, "2026-12-01") == "0061"
    assert len(org.posts()) == 1


def test_a_create_that_cannot_be_confirmed_stops():
    org = Org(found(), found(), httpx.ReadTimeout("slow"), found())
    with pytest.raises(SalesforceError, match="looks for it first"):
        org.connect().find_or_make_deal(DEAL, "2026-12-01")
    assert len(org.posts()) == 1


def test_a_create_refused_for_an_old_token_is_sent_with_a_new_one():
    org = Org(found(), found({"Id": "0011"}), error(401, "INVALID_SESSION_ID"), made("0061"))
    assert org.connect().find_or_make_deal(DEAL, "2026-12-01") == "0061"


def test_a_refused_create_shows_the_reason():
    org = Org(found(), found({"Id": "0011"}), error(400, "REQUIRED_FIELD_MISSING", "Close Date is needed"))
    with pytest.raises(SalesforceError, match="Close Date is needed"):
        org.connect().find_or_make_deal(DEAL, "2026-12-01")
    assert len(org.posts()) == 1


def test_a_sign_in_that_never_answers_stops():
    with pytest.raises(SalesforceError) as caught:
        Org(token=httpx.Response(503)).connect()
    assert str(caught.value) == (
        f"{DOMAIN} did not answer or had a fault of its own. Check the connection and try again. "
        "If the address is wrong, run: launch connect salesforce --again")


@pytest.mark.parametrize(("value", "amount"), [("87955.25", {"Amount": 87955.25}), (None, {})])
def test_a_deal_without_a_printed_total_is_made_without_an_amount(value, amount):
    org = Org(found(), found({"Id": "0011"}), made("0061"))
    org.connect().find_or_make_deal(replace(DEAL, value=value), "2026-12-01")
    assert org.posts()[0][1] == {"Name": DEAL.title, "AccountId": "0011", "StageName": "Closed Won",
                                 "CloseDate": "2026-12-01", **amount}
