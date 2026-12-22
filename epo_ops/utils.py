# -*- coding: utf-8 -*-
"""Shared helpers for paths, dates, and URL quoting."""

import logging
import os
import re
from datetime import datetime

from dateutil.tz import tzutc
from platformdirs import user_cache_dir, user_state_dir
from six.moves import urllib

from .exceptions import InvalidDate

log = logging.getLogger(__name__)


def default_state_dir():
    """Return the platform-specific state directory for the package."""
    return user_state_dir("python-epo-ops-client", appauthor=False)


def default_cache_dir():
    """Return the platform-specific cache directory for the package."""
    return user_cache_dir("python-epo-ops-client", appauthor=False)


def makedirs(path, mode=0o777):
    """Create a directory and its parents, ignoring existing paths.

    Any ``OSError`` is suppressed, including permission errors and invalid
    parent paths, so returning does not guarantee the directory exists.
    """
    try:
        os.makedirs(path, mode)
    except OSError:
        pass


def now():
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(tzutc())


def quote(string):
    """URL-quote a string while preserving slashes and encoding tildes."""
    parsed = urllib.parse.quote(string, safe="/\\")
    return re.sub(r"~", "%7E", parsed)


def validate_date(date):
    """Validate a ``YYYYMMDD`` date string or return an empty string."""
    if date is None or date == "":
        return ""
    try:
        datetime.strptime(date, "%Y%m%d")
        return date
    except ValueError as exc:
        raise InvalidDate(
            "{0} is not a valid YYYYMMDD date.".format(date)
        ) from exc
