import logging

import pytest
import responses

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


@responses.activate
def test_no_history_update_if_cached_response(offline_cached_client):
    ops_url = "https://ops.epo.org/3.2/"
    headers = {
        "X-API": "ops-v3.2",
        "X-Throttling-Control": (
            "idle (images=green:200, inpadoc=green:60, other=green:1000, "
            "retrieval=green:200, search=green:30)"
        ),
    }
    responses.post(
        ops_url + "auth/accesstoken",
        json={"access_token": "foo", "expires_in": 1200},
    )
    responses.get(
        ops_url + "rest-services/family/publication/docdb/(EP).(1000000).(A1)",
        headers=headers,
        body="<patent-family/>",
    )
    responses.post(
        ops_url + "rest-services/published-data/publication/docdb/biblio",
        headers=headers,
        body="<bibliographic-data/>",
    )
    history = find_throttler(offline_cached_client).history

    for _i in range(2):
        assert_family_success(offline_cached_client)
    assert table_count(history) == 1

    for _i in range(2):
        assert_published_data_success(offline_cached_client)
    assert table_count(history) == 2
