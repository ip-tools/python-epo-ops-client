# -*- coding: utf-8 -*-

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
