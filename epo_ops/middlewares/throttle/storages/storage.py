# -*- coding: utf-8 -*-
"""Base interface for throttle history storage backends."""

import logging

log = logging.getLogger(__name__)


class Storage(object):
    """Interface for throttle history backends."""

    def delay_for(self, service):
        """Return the delay in seconds before requesting ``service``.

        Implementations should observe the one-minute sliding throttle window.
        """
        raise NotImplementedError

    def update(self, headers):
        """Record throttling headers from a response.

        ``headers`` must provide ``x-throttling-control`` and may provide
        ``retry-after``.
        """
        raise NotImplementedError
