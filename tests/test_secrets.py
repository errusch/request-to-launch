import subprocess

import pytest

from request_to_launch import secrets

ALL_NAMES = [name for names in secrets.NEEDED.values() for name in names]


@pytest.fixture(autouse=True)
def empty_environment(monkeypatch):
    for name in ALL_NAMES:
        monkeypatch.delenv(name, raising=False)


def keychain(items=None, code=secrets.NOT_FOUND):
    """Stands in for the security command. Names it does not hold end with `code`."""
    items, calls = items or {}, []

    def run(command, **options):
        assert options == {"capture_output": True, "text": True, "check": False}  # uncaptured, the value reaches the screen
        calls.append(command)
        name = command[command.index("-a") + 1]
        if name in items:
            return subprocess.CompletedProcess(command, 0, stdout=items[name] + "\n", stderr="")
        return subprocess.CompletedProcess(command, code, stdout="", stderr="no")

    return run, calls


def test_the_environment_comes_first(monkeypatch):
    monkeypatch.setenv("JIRA_EMAIL", "from-environment")
    run, calls = keychain({"JIRA_EMAIL": "from-keychain"})
    assert secrets.get("JIRA_EMAIL", run=run) == "from-environment"
    assert calls == []


def test_the_keychain_is_asked_next():
    run, calls = keychain({"JIRA_EMAIL": "from-keychain"})
    assert secrets.get("JIRA_EMAIL", run=run) == "from-keychain"
    assert calls == [["security", "find-generic-password", "-s", "request-to-launch", "-a", "JIRA_EMAIL", "-w"]]


def test_a_value_nobody_stored_is_none():
    assert secrets.get("JIRA_EMAIL", run=keychain()[0]) is None


def test_a_locked_keychain_is_not_reported_as_a_missing_value():
    with pytest.raises(secrets.SecretError, match="Unlock"):
        secrets.get("JIRA_EMAIL", run=keychain(code=36)[0])


def test_a_computer_without_keychain_has_no_value():
    def run(command, **options):
        raise FileNotFoundError("security")

    assert secrets.get("JIRA_EMAIL", run=run) is None


@pytest.mark.parametrize("length", [128, 192, 1000])
def test_a_long_value_comes_back_whole(length):
    value = "x" * length
    assert secrets.get("JIRA_TOKEN", run=keychain({"JIRA_TOKEN": value})[0]) == value


class PipedKeychain:
    """Stands in for ``security -i``, which reads its commands from a pipe."""

    def __init__(self, keeps=True):
        self.items, self.commands, self.keeps = {}, [], keeps

    def __call__(self, command, **options):
        self.commands.append(command)
        if command == ["security", "-i"]:
            words = options["input"].split()
            if self.keeps:
                self.items[words[words.index("-a") + 1]] = words[words.index("-w") + 1].strip('"')
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")
        name = command[command.index("-a") + 1]
        found = name in self.items
        code = 0 if found else secrets.NOT_FOUND
        return subprocess.CompletedProcess(command, code, stdout=self.items.get(name, "") + "\n", stderr="")


def test_a_stored_value_never_shows_in_a_command_and_is_read_back():
    run, value = PipedKeychain(), "ATATT3xFfGF0" + "a1B2_-=." * 23
    secrets.store("JIRA_TOKEN", f" {value}\n", run=run)
    assert run.items == {"JIRA_TOKEN": value}
    assert not any(value in part for command in run.commands for part in command)


def test_a_value_keychain_did_not_keep_is_reported_without_showing_it():
    with pytest.raises(secrets.SecretError, match="did not keep") as caught:
        secrets.store("JIRA_TOKEN", "abc123", run=PipedKeychain(keeps=False))
    assert "abc123" not in str(caught.value)


@pytest.mark.parametrize("value", ["", "   ", 'two words', 'quote"inside', "line\nbreak", "back\\slash"])
def test_a_value_that_was_not_copied_cleanly_is_refused_before_it_is_stored(value):
    run = PipedKeychain()
    with pytest.raises(secrets.SecretError, match="Copy it again"):
        secrets.store("JIRA_TOKEN", value, run=run)
    assert run.commands == []


def test_only_known_names_can_be_stored():
    with pytest.raises(secrets.SecretError, match="SOMETHING"):
        secrets.store("SOMETHING", "x", run=PipedKeychain())


def test_load_gives_every_value():
    items = {"JIRA_SITE": "site", "JIRA_EMAIL": "mail", "JIRA_TOKEN": "tok"}
    assert secrets.load("jira", run=keychain(items)[0]) == items


def test_load_names_everything_missing_and_how_to_store_it():
    with pytest.raises(secrets.SecretError) as caught:
        secrets.load("salesforce", run=keychain({"SF_DOMAIN": "hidden-value"})[0])
    assert str(caught.value) == "Missing for salesforce: SF_CLIENT_ID, SF_CLIENT_SECRET. Run: launch connect salesforce"


def test_status_says_only_whether_each_value_is_there():
    found = secrets.status("jira", run=keychain({"JIRA_SITE": "site"})[0])
    assert found == {"JIRA_SITE": True, "JIRA_EMAIL": False, "JIRA_TOKEN": False}
