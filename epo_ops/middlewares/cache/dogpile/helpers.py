# -*- coding: utf-8 -*-
"""Key handlers for Dogpile cache keys."""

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
    """Include ``Range`` and ``X-OPS-Range`` headers in the cache key."""
    return _header_handler({"X-OPS-Range", "Range"}, **kwargs)


def kwarg_accept_header_handler(**kwargs):
    """Include the ``Accept`` header, which selects the response format."""
    return _header_handler({"Accept"}, **kwargs)


def kwarg_params_handler(**kwargs):
    """Include query parameters, such as an image page number."""
    params = kwargs.get("params")
    if not params:
        return ""
    if isinstance(params, (str, bytes)):
        return "params.{0}".format(params)
    if isinstance(params, dict):
        params = sorted(params.items())
    return "params.{0}".format(urlencode(params, doseq=True))
