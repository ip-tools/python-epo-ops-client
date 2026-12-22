import logging

import pytest

from epo_ops.middlewares.throttle import Throttler, throttler
from epo_ops.middlewares.throttle.storages import Storage
from epo_ops.models import Request

from ...helpers.api_helpers import (
    assert_family_success,
    assert_published_data_success,
)
from .helpers.sqlite_helpers import table_count


class FixedDelay(Storage):
    def __init__(self, delay):
        self.delay = delay

    def delay_for(self, service):
        return self.delay


@pytest.mark.parametrize("delay, warnings", [(60.0, 0), (14400.0, 1)])
def test_long_delay_logs_a_warning(monkeypatch, caplog, delay, warnings):
    slept = []
    monkeypatch.setattr(throttler.time, "sleep", slept.append)
    url = "https://ops.epo.org/3.2/rest-services/published-data/search"

    with caplog.at_level(logging.WARNING, logger="epo_ops"):
        Throttler(FixedDelay(delay)).process_request(
            Request([]).default_env, url, None
        )

    assert slept == [delay]
    assert len(caplog.records) == warnings
    for record in caplog.records:
        assert "search" in record.getMessage()
        assert "14400" in record.getMessage()


def find_throttler(client):
    for mw in client.middlewares:
        if isinstance(mw, Throttler):
            return mw
    return None


def test_no_history_update_if_cached_response(reset_cached_clients):
    for _i in range(2):
        assert_family_success(reset_cached_clients)
    assert table_count(find_throttler(reset_cached_clients).history) == 1

    for _i in range(2):
        assert_published_data_success(reset_cached_clients)
    assert table_count(find_throttler(reset_cached_clients).history) == 2
