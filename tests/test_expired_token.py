"""Tests for the retry after OPS rejects an expired access token."""

import pytest
import requests
import responses

from epo_ops.models import Docdb

SERVICES_URL = "https://ops.epo.org/3.2/rest-services/"


@pytest.fixture
def ops_with_expired_token():
    """Reject the first access token, and accept the second one."""

    def reject_first_token(request):
        if request.headers["Authorization"] == "Bearer expired":
            body = "<error><message>invalid_access_token</message></error>"
            return (400, {}, body)
        return (200, {}, "<data/>")

    with responses.RequestsMock() as ops:
        for token in ("expired", "renewed"):
            ops.post(
                "https://ops.epo.org/3.2/auth/accesstoken",
                json={"access_token": token, "expires_in": 1200},
            )
        for method, path in (
            (responses.GET, "family/publication/docdb/(EP).(1000000).(A1)"),
            (responses.POST, "published-data/images"),
            (responses.POST, "published-data/search"),
        ):
            ops.add_callback(
                method, SERVICES_URL + path, callback=reject_first_token
            )
        ops.assert_all_requests_are_fired = False
        yield ops


@pytest.mark.parametrize(
    "send",
    [
        lambda client: client.published_data_search("applicant=IBM", 50, 60),
        lambda client: client.image(
            "published-data/images/EP/1000000/PA/fullimage",
            range=2,
            document_format="application/pdf",
        ),
        lambda client: client.family(
            "publication", Docdb("1000000", "EP", "A1")
        ),
    ],
    ids=["search", "image", "family"],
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
    assert describe(retried) == describe(rejected)


def test_second_rejection_reaches_the_caller(offline_client):
    with responses.RequestsMock() as ops:
        ops.post(
            "https://ops.epo.org/3.2/auth/accesstoken",
            json={"access_token": "rejected", "expires_in": 1200},
        )
        rejection = ops.get(
            SERVICES_URL + "family/publication/docdb/(EP).(1000000).(A1)",
            status=400,
            body="<error><message>invalid_access_token</message></error>",
        )

        with pytest.raises(requests.HTTPError) as error:
            offline_client.family("publication", Docdb("1000000", "EP", "A1"))

        assert error.value.response.status_code == 400
        assert rejection.call_count == 2


def describe(request):
    """Return a request without its token, which must differ on a retry."""
    headers = dict(request.headers)
    del headers["Authorization"]
    return request.method, request.url, request.body, headers
