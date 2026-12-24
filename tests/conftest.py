"""On the owner's Mac the Keychain holds live keys for Jira and Salesforce. No test may reach it."""

import pytest

from request_to_launch import secrets


@pytest.fixture(autouse=True)
def no_real_keychain(monkeypatch):
    def refuse(command, **_):
        pytest.fail(f"A test asked the real Keychain: {command[0]} {command[1]}")

    for ask in (secrets.store, secrets.get, secrets.status, secrets.load):
        monkeypatch.setitem(ask.__kwdefaults__, "run", refuse)
