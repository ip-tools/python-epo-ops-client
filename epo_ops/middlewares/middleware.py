# -*- coding: utf-8 -*-
"""Base class for request and response middlewares."""

import logging

log = logging.getLogger(__name__)


class Middleware(object):
    """Base middleware interface.

    Requests pass through middlewares in order; responses pass through them in
    reverse order.
    """

    def process_request(self, env, url, data, **kwargs):
        """Process a request before it reaches OPS.

        Return the updated ``url, data, kwargs`` tuple. Set
        ``env["response"]`` to short-circuit the upstream request.
        """
        raise NotImplementedError

    def process_response(self, env, response):
        """Process a response and return the response to use."""
        raise NotImplementedError
