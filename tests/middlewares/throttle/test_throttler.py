import responses

from epo_ops.middlewares.throttle import Throttler

from ...helpers.api_helpers import (
    assert_family_success,
    assert_published_data_success,
)
from .helpers.sqlite_helpers import table_count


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
