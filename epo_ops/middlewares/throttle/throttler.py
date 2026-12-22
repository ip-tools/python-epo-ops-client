# -*- coding: utf-8 -*-

import logging
import time

from ..middleware import Middleware
from .storages import SQLite
from .utils import service_for_url

log = logging.getLogger(__name__)

# Seconds. Pacing within the one-minute window never waits longer than this, so
# a longer delay means that OPS blocked the service.
LONG_DELAY = 60


class Throttler(Middleware):
    def __init__(self, history_storage=None):
        self.history = history_storage or SQLite()

    def process_request(self, env, url, data, **kwargs):
        if not env["from-cache"]:
            service = service_for_url(url)
            delay = self.history.delay_for(service)
            if delay > LONG_DELAY:
                log.warning(
                    "OPS blocked the %s service, waiting %.0f seconds",
                    service,
                    delay,
                )
            time.sleep(delay)
        return url, data, kwargs

    def process_response(self, env, response):
        if not env["from-cache"]:
            self.history.update(response.headers)
        return response
