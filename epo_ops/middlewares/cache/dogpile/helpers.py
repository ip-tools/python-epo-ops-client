# -*- coding: utf-8 -*-

import copy
import logging
from urllib.parse import urlencode

log = logging.getLogger(__name__)


def _header_handler(header_names, **kwargs):
    keys = []
    headers = kwargs.get("headers") or {}
    for header in sorted(header_names & set(headers.keys())):
        keys.append("headers.{0}={1}".format(header, headers[header]))
    return "|".join(keys)


def kwarg_range_header_handler(**kwargs):
    return _header_handler({"X-OPS-Range", "Range"}, **kwargs)


def kwarg_accept_header_handler(**kwargs):
    """The response format (XML, JSON, TIFF, PDF, ...) depends on it."""
    return _header_handler({"Accept"}, **kwargs)


def kwarg_params_handler(**kwargs):
    """Query parameters, e.g. the page number of an image request."""
    params = kwargs.get("params")
    if not params:
        return ""
    if isinstance(params, (str, bytes)):
        return "params.{0}".format(params)
    if isinstance(params, dict):
        params = sorted(params.items())
    return "params.{0}".format(urlencode(params, doseq=True))


# Request headers that carry credentials; they must not reach the cache.
CREDENTIAL_HEADERS = ("Authorization",)


def without_credentials(response):
    """Return a copy of a response whose originating requests, including
    redirects in its history, lack credential headers such as the OAuth
    bearer token. Objects without a request pass through unchanged."""
    request = getattr(response, "request", None)
    if request is None:
        return response
    # Read the body first, so the copy and the original share it instead of
    # the copy draining the original's stream when the cache pickles it.
    response.content  # noqa: B018
    clean = copy.copy(response)
    clean.request = request.copy()
    for header in CREDENTIAL_HEADERS:
        clean.request.headers.pop(header, None)
    clean.history = [without_credentials(r) for r in response.history]
    return clean
