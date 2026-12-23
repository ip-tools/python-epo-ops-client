# ruff: noqa: A005  # Module `secrets` shadows a Python standard-library module
"""OPS credentials for live runs."""

import os
from pathlib import Path

import pytest
from dotenv import dotenv_values

DOTENV_PATH = Path(__file__).parent.parent / ".env"


def load_ops_credentials():
    """
    Return the OPS key and secret from the environment, or else from `.env`.

    Only a live run needs them, so it fails without them.
    """
    dotenv = dotenv_values(str(DOTENV_PATH))
    key, secret = (
        os.environ.get(name) or dotenv.get(name)
        for name in ("OPS_KEY", "OPS_SECRET")
    )
    if not (key and secret):
        pytest.fail(
            "A live run needs OPS_KEY and OPS_SECRET, "
            "in the environment or in `.env`.",
            pytrace=False,
        )
    return key, secret
