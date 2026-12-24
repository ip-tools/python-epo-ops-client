import os
from datetime import datetime

import pytest
import responses
from platformdirs import user_state_dir
from pytest import raises, warns

from epo_ops.api import Client
from epo_ops.exceptions import InvalidNumberConversion
from epo_ops.middlewares.throttle.storages import sqlite
from epo_ops.models import Docdb

from .helpers.api_helpers import (
    assert_bulk_service_retrival_success,
    assert_family_biblio_success,
    assert_family_legal_success,
    assert_family_success,
    assert_image_success,
    assert_legal_success,
    assert_number_service_success,
    assert_published_data_search_success,
    assert_published_data_search_with_range_success,
    assert_published_data_success,
    assert_register_search_success,
    assert_register_search_with_range_success,
    assert_register_success,
    issue_number_request,
)


def test_instantiate_simple_client():
    client = Client("key", "secret")
    assert len(client.middlewares) == 1
    assert client.middlewares[0].history.db_path == sqlite.DEFAULT_DB_PATH
    assert sqlite.DEFAULT_DB_PATH == os.path.join(
        user_state_dir("python-epo-ops-client", appauthor=False),
        "throttle_history.db",
    )
    assert client.raise_for_status is True


def test_instantiate_client_without_raise_for_status():
    client = Client("key", "secret", raise_for_status=False)
    assert client.raise_for_status is False


@pytest.mark.live_canary
@pytest.mark.vcr
def test_family(default_client):
    assert_family_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_family_biblio(default_client):
    assert_family_biblio_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_family_legal(default_client):
    assert_family_legal_success(default_client)


def test_family_warns_when_endpoint_is_provided(recording_client):
    client, calls = recording_client
    document = Docdb("1000000", "EP", "A1")

    with warns(DeprecationWarning, match="endpoint"):
        client.family(
            "publication",
            document,
            endpoint="legal",
        )

    assert calls[0][0] == (
        "https://ops.epo.org/3.2/rest-services/family/publication/docdb/"
        + document.as_api_input()
    )


@pytest.mark.live_canary
@pytest.mark.vcr
def test_image(default_client):
    assert_image_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_legal(default_client):
    assert_legal_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_published_data(default_client):
    assert_published_data_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_published_data_search(default_client):
    assert_published_data_search_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_published_data_search_with_range(default_client):
    assert_published_data_search_with_range_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_bulk_published_data_retreval(default_client):
    assert_bulk_service_retrival_success(default_client)


def test_published_data_multiple_documents(monkeypatch):
    client = Client("key", "secret")
    requests = []

    def make_request(url, data, **kwargs):
        requests.append((url, data))
        return object()

    monkeypatch.setattr(client, "_make_request", make_request)
    client.published_data(
        "publication",
        Docdb([("1000000", "EP", "A1"), ("1000001", "EP", "A1")]),
    )

    url, data = requests[0]
    assert url == (
        "https://ops.epo.org/3.2/rest-services/"
        "published-data/publication/docdb/biblio"
    )
    assert data == "(EP).(1000000).(A1)\n(EP).(1000001).(A1)"


@pytest.mark.live_canary
@pytest.mark.vcr
def test_register(default_client):
    assert_register_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_register_search(default_client):
    assert_register_search_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_register_search_with_range(default_client):
    assert_register_search_with_range_success(default_client)


@pytest.mark.live_canary
@pytest.mark.vcr
def test_number_service(default_client):
    assert_number_service_success(default_client)


@responses.activate
def test_invalid_number_conversions(offline_client):
    with raises(InvalidNumberConversion):
        issue_number_request(offline_client, "original")


@pytest.mark.live_canary
@pytest.mark.vcr
def test_get_access_token(default_client):
    assert "access_token" in default_client.access_token._content


@pytest.mark.live_canary
@pytest.mark.vcr
def test_400_expired_or_inavlid_token(default_client):
    # Put in a token that's expired or invalid, the server will raise 400 but we
    # should handle it gracefully
    token = "m34NdKmpABZ8ukqi4juRNQCrv5C5"  # noqa: S105
    default_client.access_token.token = token
    assert_published_data_success(default_client)


@responses.activate
def test_self_check_expired_token(offline_client):
    for token in ("old", "new"):
        responses.post(
            "https://ops.epo.org/3.2/auth/accesstoken",
            json={"access_token": token, "expires_in": 1200},
        )

    old_token = offline_client.access_token.token
    offline_client.access_token.expiration = datetime.now()

    assert (old_token, offline_client.access_token.token) == ("old", "new")


@responses.activate
def test_requests_carry_credentials(offline_client):
    # Recording files drop the Authorization header, so replay can't check it.
    responses.post(
        "https://ops.epo.org/3.2/auth/accesstoken",
        json={"access_token": "token", "expires_in": 1200},
    )
    responses.get(
        "https://ops.epo.org/3.2/rest-services/family/publication/docdb/"
        "(EP).(1000000).(A1)",
    )
    responses.post(
        "https://ops.epo.org/3.2/rest-services/published-data/search"
    )

    offline_client.family("publication", Docdb("1000000", "EP", "A1"))
    offline_client.published_data_search("applicant=IBM")

    # "a2V5OnNlY3JldA==" is "key:secret" in Base64.
    assert [
        call.request.headers["Authorization"] for call in responses.calls
    ] == ["Basic a2V5OnNlY3JldA==", "Bearer token", "Bearer token"]


@responses.activate
def test_caching(offline_cached_client):
    responses.post(
        "https://ops.epo.org/3.2/auth/accesstoken",
        json={"access_token": "foo", "expires_in": 1200},
    )
    responses.post(
        "https://ops.epo.org/3.2/rest-services/published-data/publication/docdb/biblio",
        headers={"X-API": "ops-v3.2"},
        body="<bibliographic-data/>",
    )
    for _i in range(3):
        assert_published_data_success(offline_cached_client)

    # One token request plus one data request: the cache served the rest.
    assert len(responses.calls) == 1 + 1


@responses.activate
def test_caching_keys_search_on_range(offline_cached_client):
    def echo_range(request):
        body = '<range value="{0}"/>'.format(request.headers["X-OPS-Range"])
        return (200, {"X-API": "ops-v3.2"}, body)

    responses.post(
        "https://ops.epo.org/3.2/auth/accesstoken",
        json={"access_token": "foo", "expires_in": 1200},
    )
    responses.add_callback(
        responses.POST,
        "https://ops.epo.org/3.2/rest-services/published-data/search",
        callback=echo_range,
    )
    search = offline_cached_client.published_data_search

    assert 'value="5-6"' in search("applicant=IBM", 5, 6).text
    assert 'value="50-60"' in search("applicant=IBM", 50, 60).text
    assert 'value="5-6"' in search("applicant=IBM", 5, 6).text

    # One token request plus one search per range: the repeat came from the cache.
    assert len(responses.calls) == 1 + 2


@pytest.mark.vcr
def test_throttling(default_client, monkeypatch):
    def mock_sleep(service):
        raise RuntimeError("Sleeping!")

    assert_published_data_success(default_client)
    monkeypatch.setattr("time.sleep", mock_sleep)
    with raises(RuntimeError):
        assert_published_data_success(default_client)
