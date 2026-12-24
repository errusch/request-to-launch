"""Finds the sign-in values for Jira and Salesforce. Never shows one."""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Callable

SERVICE = "request-to-launch"
NOT_FOUND = 44  # what the security command answers when Keychain has no such item
CLEAN = re.compile(r"[A-Za-z0-9._~@:/+=!-]+")  # what keys, addresses and tokens are made of

Runner = Callable[..., subprocess.CompletedProcess]


class SecretError(Exception):
    """A sign-in value is missing or cannot be read."""


NEEDED = {
    "jira": ("JIRA_SITE", "JIRA_EMAIL", "JIRA_TOKEN"),
    "salesforce": ("SF_DOMAIN", "SF_CLIENT_ID", "SF_CLIENT_SECRET"),
}


def store(name: str, value: str, *, run: Runner = subprocess.run) -> None:
    """Keep one value in Keychain. It goes through a pipe, so no command line or history ever shows it."""
    value = value.strip()
    if not any(name in names for names in NEEDED.values()):
        raise SecretError(f"There is no value called {name}")
    if not CLEAN.fullmatch(value):
        raise SecretError(f"{name} is empty or holds a character that does not belong in it. Copy it again.")
    run(["security", "-i"], input=f'add-generic-password -U -s {SERVICE} -a {name} -w "{value}"\n',
        capture_output=True, text=True, check=False)
    if _from_keychain(name, run) != value:
        raise SecretError(f"Keychain did not keep {name}. Unlock Keychain and try again.")


def _from_keychain(name: str, run: Runner) -> str | None:
    command = ["security", "find-generic-password", "-s", SERVICE, "-a", name, "-w"]
    try:
        done = run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError:  # not a Mac
        return None
    if done.returncode == NOT_FOUND:
        return None
    if done.returncode:
        raise SecretError(f"Keychain did not hand over {name} (code {done.returncode}). Unlock Keychain and try again.")
    return done.stdout.rstrip("\n") or None


def get(name: str, *, run: Runner = subprocess.run) -> str | None:
    """One value, from the environment first and then from Keychain."""
    return os.environ.get(name) or _from_keychain(name, run)


def status(service: str, *, run: Runner = subprocess.run) -> dict[str, bool]:
    """Which values are stored, without the values."""
    return {name: get(name, run=run) is not None for name in NEEDED[service]}


def load(service: str, *, run: Runner = subprocess.run) -> dict[str, str]:
    """Every value a service needs."""
    found = {name: get(name, run=run) for name in NEEDED[service]}
    if missing := [name for name, value in found.items() if not value]:
        raise SecretError(f"Missing for {service}: {', '.join(missing)}. Run: launch connect {service}")
    return found
