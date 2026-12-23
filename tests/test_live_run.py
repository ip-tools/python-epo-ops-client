"""Tests for what separates a replay run from a live run."""

from types import SimpleNamespace

import pytest
import requests

from . import secrets
from .helpers.recording import is_live_run


@pytest.fixture
def replay_run(request):
    if is_live_run(request.config):
        pytest.skip("Checks a replay run")


@pytest.fixture
def no_dotenv(monkeypatch, tmp_path):
    monkeypatch.setattr(secrets, "DOTENV_PATH", tmp_path / ".env")


def test_replay_run_blocks_the_network(replay_run):
    with pytest.raises(RuntimeError, match="Network is disabled"):
        requests.get("https://127.0.0.1", timeout=1)


def test_replay_run_ignores_real_credentials(replay_run, monkeypatch, request):
    monkeypatch.setenv("OPS_KEY", "real-key")
    monkeypatch.setenv("OPS_SECRET", "real-secret")

    client = request.getfixturevalue("default_client")

    assert (client.key, client.secret) == ("key", "secret")


@pytest.mark.parametrize(
    "options, live",
    [
        ({}, False),
        ({"--record-mode": "none"}, False),
        ({"--record-mode": "rewrite"}, True),
        ({"--disable-recording": True}, True),
    ],
)
def test_is_live_run(options, live):
    config = SimpleNamespace(getoption=options.get)

    assert bool(is_live_run(config)) is live


def test_environment_overrides_dotenv(no_dotenv, monkeypatch):
    secrets.DOTENV_PATH.write_text("OPS_KEY=dotenv-key\nOPS_SECRET=dotenv\n")
    monkeypatch.setenv("OPS_KEY", "env-key")
    monkeypatch.setenv("OPS_SECRET", "")

    assert secrets.load_ops_credentials() == ("env-key", "dotenv")


def test_live_run_fails_without_credentials(no_dotenv, monkeypatch):
    monkeypatch.delenv("OPS_KEY", raising=False)
    monkeypatch.delenv("OPS_SECRET", raising=False)

    with pytest.raises(pytest.fail.Exception, match="OPS_KEY and OPS_SECRET"):
        secrets.load_ops_credentials()
