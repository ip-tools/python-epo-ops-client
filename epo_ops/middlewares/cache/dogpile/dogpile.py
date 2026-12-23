# -*- coding: utf-8 -*-
"""Dogpile cache middleware for OPS responses."""

from __future__ import absolute_import

import logging
import os

import requests
from dogpile.cache import make_region
from dogpile.cache.api import NO_VALUE

from .... import __version__
from ....utils import default_cache_dir
from ...middleware import Middleware
from .helpers import (
    has_unread_stream,
    kwarg_accept_header_handler,
    kwarg_params_handler,
    kwarg_range_header_handler,
    without_credentials,
)
from .locking import PortalockerFileLock

log = logging.getLogger(__name__)

DEFAULT_DBM_PATH = os.path.join(default_cache_dir(), "cache.dbm")
DEFAULT_TIMEOUT = 60 * 60 * 24 * 7 * 2  # 2 weeks in seconds


class Dogpile(Middleware):
    """Cache OPS responses using dogpile.cache.

    By default, caches 200, 404, 405, and 413 responses; configure
    ``http_status_codes`` to change the status codes.
    """

    def __init__(
        self, region=None, kwargs_handlers=None, http_status_codes=None
    ):
        """Create a cache middleware with optional region and key handlers."""
        if not region:
            dbm_path = os.path.dirname(DEFAULT_DBM_PATH)
            os.makedirs(dbm_path, exist_ok=True)

            region = make_region().configure(
                "dogpile.cache.dbm",
                expiration_time=DEFAULT_TIMEOUT,
                arguments={
                    "filename": DEFAULT_DBM_PATH,
                    "lock_factory": PortalockerFileLock,
                },
            )
        self.region = region

        if not kwargs_handlers:
            kwargs_handlers = [
                kwarg_range_header_handler,
                kwarg_accept_header_handler,
                kwarg_params_handler,
            ]
        self.kwargs_handlers = kwargs_handlers

        if not http_status_codes:
            http_status_codes = (
                requests.codes.ok,  # 200
                requests.codes.not_found,  # 404
                requests.codes.method_not_allowed,  # 405
                requests.codes.request_entity_too_large,  # 413
            )
        self.http_status_codes = http_status_codes

    def generate_key(self, *args, **kwargs):
        """Build a cache key from the URL, data, and configured handlers."""
        key = ["epo-ops-{0}".format(__version__)] + list(map(str, args))

        for handler in self.kwargs_handlers:
            s = handler(**kwargs)
            if s:
                key.append(s)

        return "|".join(key)

    def is_response_cacheable(self, response):
        """Return whether a response status code may be cached."""
        return response.status_code in self.http_status_codes

    def process_request(self, env, url, data, **kwargs):
        """Look up a cached response before the request proceeds."""
        key = self.generate_key(url, data, **kwargs)
        # The HTTP method is absent when callers drive middlewares directly.
        if env.get("method"):
            key = "{0}|{1}".format(env["method"], key)
        env["cache-key"] = key
        response = self.region.get(key)
        if response != NO_VALUE:
            env["from-cache"] = True
            env["response"] = response
        return url, data, kwargs

    def process_response(self, env, response):
        """Store a cacheable response after the request completes."""
        if (not env["from-cache"]) and self.is_response_cacheable(response):
            serializer = getattr(self.region, "serializer", None)
            if has_unread_stream(response) and not serializer:
                # A non-serializing backend keeps the copy's shared raw stream.
                # Leave the live stream unread instead of buffering it.
                return response
            self.region.set(
                env["cache-key"],
                without_credentials(response, materialize=bool(serializer)),
            )
            env["is-cached"] = True
        return response
