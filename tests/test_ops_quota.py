import pytest
import responses
from pytest import raises
from requests.exceptions import HTTPError

from epo_ops.exceptions import (
    IndividualQuotaPerHourExceeded,
    RegisteredQuotaPerWeekExceeded,
    ThrottlingControlQuotaExceeded,
)
from epo_ops.models import Docdb


@pytest.fixture
def ops_backend_with_quota_exceeded():
    """
    Emulate an OPS backend, which returns responses on the corresponding
    endpoints that the per-hour and per-week service quotas have been exceeded,
    or that throttling control has suspended the service for this client.
    """
    token = responses.Response(
        responses.POST,
        url="https://ops.epo.org/3.2/auth/accesstoken",
        status=200,
        json={
            "access_token": "foo",
            "expires_in": 42,
        },
    )
    per_hour = responses.Response(
        responses.POST,
        url="https://ops.epo.org/3.2/rest-services/individual-per-hour-exceeded/publication/docdb/biblio",
        status=403,
        headers={
            "X-Rejection-Reason": "IndividualQuotaPerHour exceeded",
            "Content-Type": "application/xml",
        },
        body="<error><code>403</code><message>This request has been rejected due to the violation of Fair Use policy</message><moreInfo>http://www.epo.org/searching/free/espacenet/fair-use.html</moreInfo></error>",
    )
    per_week = responses.Response(
        responses.POST,
        url="https://ops.epo.org/3.2/rest-services/registered-per-week-exceeded/publication/docdb/biblio",
        status=403,
        headers={
            "X-Rejection-Reason": "RegisteredQuotaPerWeek exceeded",
            "Content-Type": "application/xml",
        },
        body="<error><code>403</code><message>This request has been rejected due to the violation of Fair Use policy</message><moreInfo>http://www.epo.org/searching/free/espacenet/fair-use.html</moreInfo></error>",
    )
    throttling_control = responses.Response(
        responses.POST,
        url="https://ops.epo.org/3.2/rest-services/throttling-control-exceeded/publication/docdb/biblio",
        status=403,
        headers={
            "X-Rejection-Reason": "ThrottlingControlQuota",
            "X-Throttling-Control": "overloaded (images=green:50, inpadoc=green:30, other=green:1000, retrieval=black:0, search=black:0)",
            "Content-Type": "application/xml",
        },
        body="<fault><code>CLIENT.RobotDetected</code><message>The server is at the moment too busy to serve robots. Please try again later</message></fault>",
    )
    for response in [token, per_hour, per_week, throttling_control]:
        responses.add(response)


# Helpers
def issue_request(client):
    return client.published_data("publication", Docdb("1000000", "EP", "A1"))


# Tests
@pytest.mark.parametrize("raise_for_status", [True, False])
@responses.activate
def test_mock_quota_exceeded(
    ops_backend_with_quota_exceeded,
    offline_client,
    monkeypatch,
    raise_for_status,
):
    errors = {
        "individual-per-hour-exceeded": IndividualQuotaPerHourExceeded,
        "registered-per-week-exceeded": RegisteredQuotaPerWeekExceeded,
        "throttling-control-exceeded": ThrottlingControlQuotaExceeded,
    }
    offline_client.raise_for_status = raise_for_status

    for path, exception_class in errors.items():
        assert issubclass(exception_class, HTTPError)
        monkeypatch.setattr(offline_client, "__published_data_path__", path)
        with raises(exception_class) as excinfo:
            issue_request(offline_client)
        assert excinfo.value.response.status_code == 403


def test_check_for_exceeded_quota_alias(offline_client, monkeypatch):
    response = object()
    result = object()
    monkeypatch.setattr(
        offline_client,
        "_check_for_rejection",
        lambda value: result if value is response else None,
    )
    with pytest.warns(DeprecationWarning, match="_check_for_exceeded_quota"):
        assert offline_client._check_for_exceeded_quota(response) is result


@responses.activate
def test_throttling_control_exposes_header(
    ops_backend_with_quota_exceeded, offline_client, monkeypatch
):
    monkeypatch.setattr(
        offline_client,
        "__published_data_path__",
        "throttling-control-exceeded",
    )
    with raises(ThrottlingControlQuotaExceeded) as excinfo:
        issue_request(offline_client)
    status = excinfo.value.response.headers["X-Throttling-Control"]
    assert "retrieval=black:0" in status
