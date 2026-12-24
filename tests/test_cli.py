import json
import logging
import socket
import subprocess
import sys
from datetime import datetime
from functools import partial

import httpx
import pytest

from request_to_launch import cli, connect, server
from request_to_launch.jira import JiraError
from request_to_launch.models import replace
from request_to_launch.salesforce import SalesforceError, WonDeal
from request_to_launch.secrets import SecretError

from .fakes import SITE, FakeJira, FakeSales
from .small_launch import changed, job
from .test_connect import STORED, keychain  # noqa: F401
from .test_plan import decided, findings, problem, requirement
from .test_send import DEAL


@pytest.fixture
def jira(monkeypatch):
    fake = FakeJira()
    monkeypatch.setattr(connect, "open_jira", fake.client)
    return fake


@pytest.fixture
def sales(monkeypatch):
    fake = FakeSales("006A")
    monkeypatch.setattr(connect, "open_salesforce", lambda: fake)
    return fake


@pytest.fixture
def run(monkeypatch, caplog):
    """Runs one command and gives back its exit code and what it said."""
    monkeypatch.setattr(connect, "is_set_up", lambda service: service in run.services)
    caplog.set_level(logging.INFO, logger="launch")

    def run(*words):
        caplog.clear()
        return cli.main([str(word) for word in words]), [record.getMessage() for record in caplog.records]

    run.services = {"jira", "salesforce"}
    return run


@pytest.fixture
def make_deal(tmp_path):
    def make(name="one", decisions=None):
        folder = cli.DealFolder(tmp_path / name)
        folder.path.mkdir()
        (folder.path / "deal.json").write_text(json.dumps(DEAL.to_json()))
        folder.save_findings(findings([requirement()], [problem()]))
        folder.save_decisions(decisions or decided(R01="approve", P01="ask"))
        return folder
    return make


def test_send_morning_and_record_from_start_to_end(run, jira, sales, make_deal):
    path = make_deal().path
    code, lines = run("send", path)
    assert (code, lines[0], lines[1]) == (0, "Adding 2 tasks to Jira.", f"Jira: 2 added. https://{SITE}/browse/LAUNCH-1")
    code, lines = run("morning", path)
    assert code == 0 and lines[0].startswith("Morning check for Laserfiche document management system")
    code, lines = run("record", path)
    assert (code, lines[0]) == (0, "0 of 1 requirements passed. Not ready to launch.")
    assert [status.plan_url for _, status in sales.updates] == [f"https://{SITE}/browse/LAUNCH-1"] * 2


def test_a_refused_item_ends_with_a_failure_code(run, jira, sales, make_deal):
    jira.refuse = {"R01": "Date is in the past"}
    code, lines = run("send", make_deal().path)
    assert code == 1
    assert any(line.startswith("Not sent: R01") for line in lines)


def test_salesforce_is_optional(run, jira, make_deal):
    run.services = {"jira"}
    code, lines = run("send", make_deal().path)
    assert code == 0
    assert lines[-1].startswith("Salesforce is not connected")


def test_a_refused_salesforce_sign_in_does_not_hold_up_the_morning_check(run, jira, sales, make_deal, monkeypatch):
    def refuse():
        raise SalesforceError("Salesforce refused the sign-in: invalid client.")
    path = make_deal().path
    run("send", path)
    monkeypatch.setattr(connect, "open_salesforce", refuse)
    code, lines = run("morning", path)
    assert code == 1
    assert lines[0].startswith("Morning check for Laserfiche document management system")
    assert lines[-1] == "The deal in Salesforce did not change. Salesforce refused the sign-in: invalid client."


def test_a_refused_salesforce_sign_in_stops_a_send_before_jira_gets_anything(run, jira, make_deal, monkeypatch):
    """The epic links to the deal, so the plan waits for Salesforce."""
    def refuse():
        raise SalesforceError("Salesforce refused the sign-in: invalid client.")
    monkeypatch.setattr(connect, "open_salesforce", refuse)
    assert run("send", make_deal().path) == (1, ["Stopped: Salesforce refused the sign-in: invalid client."])
    assert jira.writes == []


def test_one_broken_deal_does_not_hold_up_the_others(run, jira, sales, make_deal):
    good, broken = make_deal("good"), make_deal("broken")
    run("send", good.path)
    code, lines = run("morning", broken.path, good.path)
    assert code == 1
    assert lines[0].startswith(f"Stopped for {broken.path}: This plan is not in Jira yet")
    assert any(line.startswith("Morning check for") for line in lines)


@pytest.mark.parametrize("error", [JiraError("Jira did not answer."), SecretError("Missing for jira: JIRA_TOKEN.")])
def test_expected_trouble_is_one_plain_line(run, monkeypatch, keychain, make_deal, error):  # noqa: F811
    def fail():
        raise error
    keychain.update(STORED)
    monkeypatch.setattr(connect, "open_jira", fail)
    assert run("send", make_deal().path) == run("connect", "jira") == (1, [f"Stopped: {error}"])


def test_won_deals_are_listed(run, sales):
    sales.won = [WonDeal("006B", "Records software", "Cooper City, Florida", None, "2027-01-02")]
    assert run("won") == (0, ["1 won deal has no launch plan yet.",
                              "Records software for Cooper City, Florida, closed 2027-01-02 (006B)"])


def test_connecting_asks_for_what_is_missing_and_hides_secrets(run, jira, keychain, monkeypatch):  # noqa: F811
    monkeypatch.setattr("builtins.input", lambda text: STORED["JIRA_SITE" if "address, like" in text else "JIRA_EMAIL"])
    monkeypatch.setattr("getpass.getpass", lambda text: STORED["JIRA_TOKEN"])
    code, lines = run("connect", "jira")
    assert (code, keychain) == (0, STORED)
    assert lines == [f"Jira: signed in to {SITE}.", "The LAUNCH space is there, with every field the plan needs."]


def test_connecting_salesforce_reports_the_fields(run, sales, keychain):  # noqa: F811
    keychain.update(SF_DOMAIN="d", SF_CLIENT_ID="i", SF_CLIENT_SECRET="s")
    code, lines = run("connect", "salesforce")
    assert (code, lines[-1]) == (0, "The deal has all five launch fields.")


@pytest.mark.parametrize("command", ["connect", "send", "morning", "record"])
def test_a_refused_token_ends_every_command_with_the_way_forward(run, keychain, monkeypatch, make_deal, command):  # noqa: F811
    """A token runs out after a year at most, long after the first sign-in."""
    keychain.update(STORED)
    refuse = httpx.MockTransport(lambda request: httpx.Response(
        200 if "tenant_info" in request.url.path else 401, json={"cloudId": "1a2b"}))
    monkeypatch.setattr(connect, "open_jira", partial(connect.open_jira, transport=refuse))
    code, lines = run(command, "jira" if command == "connect" else make_deal().path)
    assert (code, len(lines)) == (1, 1)
    assert lines[0].startswith("Stopped: Jira did not accept the email and token.")
    assert lines[0].endswith(" and run: launch connect jira --again")


def test_a_missing_field_is_no_reason_to_type_the_values_again(run, jira, keychain):  # noqa: F811
    keychain.update(STORED)
    jira.task_fields = ["summary", "description", "labels", "parent"]
    code, lines = run("connect", "jira")
    assert (code, len(lines)) == (1, 1)
    assert "--again" not in lines[0]


def test_reading_saves_the_findings_and_sums_them_up(run, monkeypatch, make_deal):
    folder = make_deal()
    result = findings([requirement()], [problem(), problem("P02", level="note")])
    counts = {"coverage": {"in_plan": 9, "read": 10, "set_aside": 1, "missing": []}}
    monkeypatch.setattr(cli.engine, "pick", lambda name: name)
    monkeypatch.setattr(cli.pipeline, "read_deal", lambda *given, **more: replace(result, checks=counts))
    code, lines = run("read", folder.path)
    assert (code, lines) == (0, ["1 requirement. 1 question before work starts, 0 before launch, 1 note. "
                                 "9 of 10 lines are in the plan, 1 set aside with a reason, 0 not placed."])
    assert len(folder.findings().problems) == 2


def test_a_decision_only_stands_for_the_words_it_was_made_on(run, monkeypatch, make_deal):
    folder = make_deal(decisions=decided(R01="approve", R02="approve", P01="ask"))
    folder.save_findings(findings([requirement(), requirement("R02", text="Train the staff")], [problem()]))
    again = replace(findings([requirement(test="A new test"), requirement("R02", text="Train the staff")], [problem()]),
                    checks={"coverage": {"in_plan": 9, "read": 10, "set_aside": 1, "missing": []}})
    monkeypatch.setattr(cli.engine, "pick", lambda name: name)
    monkeypatch.setattr(cli.pipeline, "read_deal", lambda *given, **more: again)
    lines = run("read", folder.path)[1]
    assert lines[1:] == [
        "1 decision was taken back, because the new reading changed the words it was based on. "
        "Decide again on the approval page:",
        "  Get insurance approved"]
    assert set(folder.decisions().items) == {"R02", "P01"}
    assert (folder.decisions().log[-1].item, folder.decisions().log[-1].action) == ("R01", "undo")
    assert run("read", folder.path)[1][1:] == []


@pytest.mark.parametrize("command", ["review", "read", "send", "morning"])
def test_a_wrong_folder_gets_one_clear_sentence(run, jira, sales, make_deal, tmp_path, command):
    folder = make_deal()
    nowhere, inside = tmp_path / "nowhere", folder.path / "deal.json"
    assert run(command, nowhere)[1][-1].endswith(f"There is no folder {nowhere}")
    assert run(command, inside)[1][-1].endswith(f"{inside} is a file. Give the folder it is in: {folder.path}")


def test_a_deal_that_was_not_read_yet_says_how_to_read_it(run, make_deal, tmp_path):
    folder = make_deal()
    (folder.path / "findings.json").unlink()
    assert run("review", folder.path) == (
        1, [f"Stopped: This deal has not been read yet. Run: launch read {folder.path}"])
    (folder.path / "deal.json").unlink()
    assert run("review", folder.path) == (1, [f"Stopped: deal.json is missing in {folder.path}"])


def test_a_port_that_is_taken_gets_one_clear_sentence(run, make_deal):
    folder = make_deal()
    with socket.create_server(("127.0.0.1", 0)) as taken:
        port = taken.getsockname()[1]
        assert run("review", folder.path, "--port", port) == (
            1, [f"Stopped: Port {port} is already in use. Close the other page with Ctrl+C, or add --port {port + 1}"])
    said = run("review", folder.path, "--port", 99999)[1]
    assert said == ["Stopped: Port 99999 cannot be used here. Pick one from 1024 to 65535, such as --port 8766"]


def test_the_page_can_be_written_as_plain_files(run, make_deal, tmp_path):
    folder, out = make_deal(), tmp_path / "site"
    said = ["Drawing the pages of the documents. With 160 pages that takes about half a minute.",
            f"The copy is in {out}, with 0 pages of the documents."]
    assert run("copy", folder.path, out) == (0, said)
    assert json.loads((out / "api" / "deal").read_text())["is_copy"] is True


@pytest.fixture
def page(monkeypatch):
    """An approval page that is stopped at once. It remembers what it was made with."""
    class Page:
        server_address, closed, given = ("127.0.0.1", 8765), False, {}

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            Page.closed = True

    def make(folder, **more):
        Page.given = {"folder": folder.path, **more}
        return Page()

    monkeypatch.setattr(server, "make", make)
    return Page


def test_the_page_stops_cleanly(run, page, make_deal):
    code, lines = run("review", make_deal().path)
    assert (code, page.closed) == (0, True)
    assert lines == ["The approval page is at http://127.0.0.1:8765. Press Ctrl+C to stop it.",
                     "Stopped. Your decisions are saved."]


def test_the_example_can_be_decided_from_the_start(run, page, make_deal):
    """A finished launch opens with every decision in it. This takes them out of the page, and never out of the record."""
    folder = make_deal()
    (folder.path / "decisions.json").unlink()
    assert run("review", folder.path, "--from-start")[0] == 0
    assert (folder.decisions().items, folder.saves()) == ({}, 1)
    assert run("review", folder.path, "--from-start")[0] == 0, "it can be opened again the same way"


def test_starting_over_never_throws_a_decision_away(run, page, make_deal):
    folder = make_deal()
    code, lines = run("review", folder.path, "--from-start")
    file = folder.path / "decisions.json"
    assert (code, lines) == (
        1, [f"Stopped: 2 items are decided here already. To start over, move {file} somewhere else first"])
    assert len(folder.decisions().items) == 2


@pytest.mark.parametrize("words", [("review",), ("copy", "site")])
def test_a_page_never_opens_on_a_record_that_cannot_be_true(run, page, tmp_path, words):
    command, *out = words
    folder = cli.DealFolder(tmp_path / "deal")
    folder.path.mkdir()
    early = changed(jobs=job("R01", began="2025-10-30"))
    for name, what in (("deal", early.deal), ("findings", early.findings), ("history", early.history)):
        (folder.path / f"{name}.json").write_text(json.dumps(what.to_json()))
    page.given = {}
    code, lines = run(command, folder.path, *(tmp_path / name for name in out))
    assert (code, page.given, (tmp_path / "site").exists()) == (1, {}, False)
    assert lines[-1].startswith("Stopped: The history of the launch cannot be true:\n  R01 ")


def test_a_mistyped_date_in_the_history_gets_one_clear_sentence(run, tmp_path):
    folder = tmp_path / "deal"
    folder.mkdir()
    typed = changed(jobs=job("R01", due="March 3"))
    for name, what in (("deal", typed.deal), ("findings", typed.findings), ("history", typed.history)):
        (folder / f"{name}.json").write_text(json.dumps(what.to_json()))
    assert run("report", folder, tmp_path / "out") == (1, ["Stopped: 'March 3' is not a date like 2027-01-31"])


@pytest.mark.parametrize(("found", "shown"), [
    ("/usr/local/bin/launch", "launch"), (None, "'/my tools/bin/launch'"),
    ("/my tools/bin/launch", "'/my tools/bin/launch'"),  # its environment is switched on, but only in this window
])
def test_the_page_gets_a_command_that_works_in_a_new_window(run, page, make_deal, monkeypatch, found, shown):
    """The window that runs the page is taken, and a new one starts in another folder."""
    folder = make_deal().path
    monkeypatch.chdir(folder.parent)
    monkeypatch.setattr("shutil.which", lambda name: found)
    monkeypatch.setattr("sys.executable", "/my tools/bin/python")
    run("review", folder.name)
    assert (page.given["launch"], page.given["folder"]) == (shown, folder)


def test_the_clock_knows_its_time_zone():
    assert isinstance(cli.now(), datetime) and cli.now().tzinfo is not None


def test_the_work_goes_on_when_nobody_reads_the_rest():
    """As with ``launch record deal | head -1``: the reader leaves after one line."""
    script = ("from request_to_launch import cli\n"
              "cli.talk()\n"
              "for number in range(2000): cli.log.info('line %s', number)\n"
              "import sys; print('finished', file=sys.stderr)")
    piped = ["/bin/sh", "-c", '"$0" -c "$1" | head -1', sys.executable, script]
    done = subprocess.run(piped, capture_output=True, text=True)
    assert (done.stdout, done.stderr) == ("line 0\n", "finished\n")
