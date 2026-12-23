"""Tests for the retry after OPS rejects an expired access token."""

import pytest
import requests
import responses

from epo_ops.models import Docdb

AUTH_URL = "https://ops.epo.org/3.2/auth/accesstoken"
SERVICES_URL = "https://ops.epo.org/3.2/rest-services/"
FAMILY_URL = SERVICES_URL + "family/publication/docdb/(EP).(1000000).(A1)"
REJECTION_BODY = "<error><message>invalid_access_token</message></error>"


def request_family(client):
    return client.family("publication", Docdb("1000000", "EP", "A1"))


@pytest.fixture
def ops_with_expired_token():
    """Reject the first access token, and accept the second one."""

    def reject_first_token(request):
        if request.headers["Authorization"] == "Bearer expired":
            return (400, {}, REJECTION_BODY)
        return (200, {}, "<data/>")

    with responses.RequestsMock() as ops:
        for token in ("expired", "renewed"):
            ops.post(
                AUTH_URL,
                json={"access_token": token, "expires_in": 1200},
            )
        for method, url in (
            (responses.GET, FAMILY_URL),
            (responses.POST, SERVICES_URL + "published-data/images"),
            (responses.POST, SERVICES_URL + "published-data/search"),
            (responses.POST, SERVICES_URL + "register/search"),
        ):
            ops.add_callback(method, url, callback=reject_first_token)
        ops.assert_all_requests_are_fired = False
        yield ops


@pytest.fixture
def ops_rejecting_every_token():
    """Reject every access token, and yield the stub for the data request."""
    with responses.RequestsMock() as ops:
        ops.post(
            AUTH_URL, json={"access_token": "rejected", "expires_in": 1200}
        )
        yield ops.get(FAMILY_URL, status=400, body=REJECTION_BODY)


@pytest.mark.parametrize(
    "send",
    [
        lambda client: client.published_data_search("applicant=IBM", 50, 60),
        lambda client: client.register_search("applicant=IBM", 50, 60),
        lambda client: client.image(
            "published-data/images/EP/1000000/PA/fullimage",
            range=2,
            document_format="application/pdf",
        ),
        request_family,
    ],
    ids=["search", "register_search", "image", "family"],
)
def test_retry_repeats_the_rejected_request(
    ops_with_expired_token, offline_client, send
):
    response = send(offline_client)

    assert response.status_code == 200
    _, rejected, _, retried = [
        call.request for call in ops_with_expired_token.calls
    ]
    assert retried.headers["Authorization"] == "Bearer renewed"
    assert without_token(retried) == without_token(rejected)


def test_second_rejection_reaches_the_caller(
    ops_rejecting_every_token, offline_client
):
    with pytest.raises(requests.HTTPError) as error:
        request_family(offline_client)

    assert error.value.response.status_code == 400
    assert ops_rejecting_every_token.call_count == 2


def test_second_rejection_is_returned_without_raise_for_status(
    ops_rejecting_every_token, offline_client
):
    offline_client.raise_for_status = False

    response = request_family(offline_client)

    assert response.status_code == 400
    assert ops_rejecting_every_token.call_count == 2


def without_token(request):
    """Return what a retry must repeat: all of a request but its token."""
    headers = dict(request.headers)
    del headers["Authorization"]
    return request.method, request.url, request.body, headers
