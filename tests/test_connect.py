import httpx
import pytest

from request_to_launch import connect, jira, salesforce, secrets
from request_to_launch.secrets import store as real_store

from .fakes import SITE, FakeJira, FakeSales

STORED = {"JIRA_SITE": SITE, "JIRA_EMAIL": "me@example.com", "JIRA_TOKEN": "tok"}


@pytest.fixture
def keychain(monkeypatch):
    """Keeps the values in a dictionary instead of the real Keychain."""
    kept = {}
    for name in [name for names in secrets.NEEDED.values() for name in names]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(secrets, "store", kept.__setitem__)
    monkeypatch.setattr(secrets, "_from_keychain", lambda name, run: kept.get(name))
    return kept


def answers(**values):
    """Types the given values, or only presses Enter, and remembers what was asked and whether the typing was hidden."""
    asked = []

    def ask(question):
        asked.append((question.name, question.hidden, question.text))
        return values.get(question.name, "")

    return ask, asked


def test_only_missing_values_are_asked_for_and_secrets_stay_hidden(keychain):
    keychain["JIRA_EMAIL"] = "me@example.com"
    ask, asked = answers(JIRA_SITE=SITE, JIRA_TOKEN="tok")
    connect.fill("jira", ask)
    assert [(name, hidden) for name, hidden, _ in asked] == [("JIRA_SITE", False), ("JIRA_TOKEN", True)]
    assert asked[0][2] == "Jira address, like name.atlassian.net: "
    assert asked[1][2] == (
        "Make an API token at https://id.atlassian.com/manage-profile/security/api-tokens. If you make it with scopes, "
        "choose read:jira-user, read:jira-work and write:jira-work, plus manage:jira-configuration for --make-space.\n"
        "API token (stays hidden): ")
    assert keychain == STORED


def test_every_value_can_be_asked_for_again(keychain):
    keychain.update(STORED)
    ask, asked = answers(JIRA_SITE=SITE, JIRA_EMAIL="new@example.com", JIRA_TOKEN="new")
    connect.fill("jira", ask, again=True)
    assert [name for name, *_ in asked] == ["JIRA_SITE", "JIRA_EMAIL", "JIRA_TOKEN"]
    assert (keychain["JIRA_EMAIL"], keychain["JIRA_TOKEN"]) == ("new@example.com", "new")


def test_enter_keeps_a_value_that_did_not_change(keychain):
    keychain.update(STORED)
    ask, asked = answers(JIRA_TOKEN="new")
    connect.fill("jira", ask, again=True)
    assert keychain == {**STORED, "JIRA_TOKEN": "new"}
    assert asked[1][2] == "Email address you use for Jira (press Enter to keep the one you have): "
    assert asked[2][2].endswith("\nAPI token (stays hidden, press Enter to keep the one you have): ")


def test_enter_does_not_stand_for_a_value_that_was_never_stored(keychain, monkeypatch):
    monkeypatch.setattr(secrets, "store", lambda name, value: real_store(name, value, run=pytest.fail))
    ask, _ = answers()
    with pytest.raises(secrets.SecretError, match="JIRA_SITE is empty"):
        connect.fill("jira", ask, again=True)


def test_every_value_a_service_needs_has_a_question():
    needed = {name for names in secrets.NEEDED.values() for name in names}
    assert {question.name for question in connect.QUESTIONS} == needed
    assert all(question.hidden for question in connect.QUESTIONS if "TOKEN" in question.name or "CLIENT" in question.name)


def gateway(scoped):
    """A site whose own address refuses a token with scopes, as Atlassian does."""
    def reply(request):
        if request.url.path == "/_edge/tenant_info":
            return httpx.Response(200, json={"cloudId": "1a2b"})
        through_gateway = request.url.host == "api.atlassian.com" and request.url.path.startswith("/ex/jira/1a2b/")
        return httpx.Response(200 if through_gateway == scoped else 401, json={"accountId": "abc"})
    return httpx.MockTransport(reply)


@pytest.mark.parametrize("scoped", [False, True])
def test_a_token_works_with_and_without_scopes(keychain, scoped):
    keychain.update(STORED)
    client = connect.open_jira(transport=gateway(scoped))
    assert (client.me(), client.site) == ("abc", SITE)


def test_a_wrong_token_is_reported_as_such(keychain):
    keychain.update(STORED)
    refuse = httpx.MockTransport(lambda request: httpx.Response(
        200 if "tenant_info" in request.url.path else 401, json={"cloudId": "1a2b"}))
    with pytest.raises(jira.JiraError, match="did not accept the email and token"):
        connect.open_jira(transport=refuse)


@pytest.mark.parametrize("status", [401, 404])
def test_an_address_without_a_jira_site_says_so_and_how_to_type_it_again(keychain, status):
    keychain.update(STORED)
    nobody = httpx.MockTransport(lambda request: httpx.Response(status))
    with pytest.raises(jira.JiraError) as caught:
        connect.open_jira(transport=nobody)
    assert str(caught.value) == (f"There is no Jira site at {SITE}. Use the address in your browser. "
                                 "To type it again, run: launch connect jira --again")


def test_an_address_that_is_not_jira_never_gets_the_token(keychain):
    keychain.update(STORED, JIRA_SITE="jira.example.com")
    with pytest.raises(jira.JiraError) as caught:
        connect.open_jira(transport=gateway(False))
    assert str(caught.value) == (
        "'jira.example.com' is not a Jira site. Use the address in your browser, like name.atlassian.net. "
        "To type it again, run: launch connect jira --again")


def test_trouble_at_jira_is_not_taken_for_a_wrong_token(keychain):
    keychain.update(STORED)
    with pytest.raises(jira.JiraError, match="problem on its side") as caught:
        connect.open_jira(transport=httpx.MockTransport(lambda request: httpx.Response(500)))
    assert "--again" not in str(caught.value)


def test_jira_is_ready_when_the_space_can_hold_the_plan():
    assert connect.jira_lines(FakeJira().client()) == [
        f"Jira: signed in to {SITE}.", "The LAUNCH space is there, with every field the plan needs."]


def test_a_missing_space_names_the_command_that_makes_it():
    fake = FakeJira()
    fake.space_there = False
    with pytest.raises(jira.JiraError, match="--make-space"):
        connect.jira_lines(fake.client())
    assert fake.writes == []


def test_the_space_is_made_when_asked_for():
    fake = FakeJira()
    fake.space_there = False
    lines = connect.jira_lines(fake.client(), make_space=True)
    assert lines[1] == f"Made the space Launch plans: https://{SITE}/browse/LAUNCH"
    assert fake.writes[0][:2] == ("POST", "project")


def test_salesforce_is_ready_when_the_five_fields_are_there():
    assert connect.salesforce_lines(FakeSales()) == [
        "Salesforce: signed in to example.my.salesforce.com.", "The deal has all five launch fields."]


def test_missing_salesforce_fields_come_with_their_type_and_the_clicks():
    sales = FakeSales()
    sales.missing = ["Launch plan", "Launch status"]
    lines = connect.salesforce_lines(sales)
    assert lines[1].startswith("Missing on the deal, or locked for this app: Launch plan (URL), Launch status (Picklist)")
    assert "Object Manager, Opportunity" in lines[2]
    assert lines[3] == "The values of Launch status are: Plan sent, At risk, Launched."


def test_fields_that_are_hidden_from_the_app_come_with_the_clicks():
    sales = FakeSales()
    sales.missing = ["Amount", "Account Name"]
    clicks = ("Select the Read Access box for each one in Setup, Permission Sets, this app's permission set, "
              "Object Settings, Opportunities, Edit.")
    assert connect.salesforce_lines(sales)[1:] == ["Hidden from this app: Amount, Account Name.", clicks]
    sales.missing = ["Launch plan", "Amount"]
    lines = connect.salesforce_lines(sales)
    assert lines[1] == "Missing on the deal, or locked for this app: Launch plan (URL)."
    assert lines[-2:] == ["Hidden from this app: Amount.", clicks]


def test_a_service_is_known_once_its_values_are_stored(keychain):
    assert not connect.is_set_up("jira")
    keychain.update(STORED)
    assert connect.is_set_up("jira")


def test_stored_values_open_salesforce(keychain, monkeypatch):
    keychain.update(SF_DOMAIN="d", SF_CLIENT_ID="i", SF_CLIENT_SECRET="s")
    monkeypatch.setattr(salesforce, "connect", lambda *given: given)
    assert connect.open_salesforce() == ("d", "i", "s")
