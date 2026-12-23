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


# Request headers that carry credentials; they must not reach the cache.
CREDENTIAL_HEADERS = ("Authorization",)


def has_unread_stream(response):
    """Return whether a response holds an unread streaming body."""
    return getattr(response, "_content", None) is False and not getattr(
        response, "_content_consumed", True
    )


def without_credentials(response, materialize=False):
    """Return a copy of a response whose originating requests, including
    redirects in its history, lack credential headers such as the OAuth
    bearer token. Objects without a request pass through unchanged. When
    ``materialize`` is true, read an unread streaming body before copying."""
    if getattr(response, "request", None) is None:
        return response
    clean = _strip_credentials(response, materialize)
    clean.history = [
        _strip_credentials(r, materialize) for r in response.history
    ]
    return clean


def _copy_response(response):
    """Return a shallow copy that keeps attributes which pickling drops,
    such as ``raw`` and the content-consumed flag."""
    clean = object.__new__(type(response))
    clean.__dict__.update(response.__dict__)
    return clean


def _without_credentials_request(request):
    """Return a copy of a prepared request without credential headers."""
    clean = request.copy()
    for header in CREDENTIAL_HEADERS:
        clean.headers.pop(header, None)
    return clean


def _strip_credentials(response, materialize=False):
    """Return a copy of a single response without credential headers and
    without history."""
    # Read an unread stream before copying for serializing backends. Pickling
    # the copy shares raw with the original and would otherwise drain the live
    # response.
    if materialize and has_unread_stream(response):
        _ = response.content
    # copy.copy() uses Response.__getstate__, which consumes the content and
    # drops raw because pickled responses cannot keep it.
    clean = _copy_response(response)
    clean.request = _without_credentials_request(response.request)
    next_request = getattr(response, "_next", None)
    if next_request is not None:
        clean._next = _without_credentials_request(next_request)
    # Before requests 2.34, a redirect response can be part of its own history.
    clean.history = []
    return clean
