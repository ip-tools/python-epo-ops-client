import requests

from epo_ops.middlewares.cache.dogpile.helpers import (
    kwarg_accept_header_handler,
    kwarg_params_handler,
    kwarg_range_header_handler,
    without_credentials,
)


def test_kwarg_range_header_handler():
    assert kwarg_range_header_handler(x=1) == ""
    assert kwarg_range_header_handler(headers={"a": 1}) == ""
    assert kwarg_range_header_handler(headers={"X-OPS-Range": 1}) == (
        "headers.X-OPS-Range=1"
    )


def test_kwarg_range_header_handler_is_order_independent():
    headers = {"X-OPS-Range": "1-25", "Range": 2}
    expected = "headers.Range=2|headers.X-OPS-Range=1-25"
    assert kwarg_range_header_handler(headers=headers) == expected


def test_kwarg_accept_header_handler():
    assert kwarg_accept_header_handler(x=1) == ""
    assert kwarg_accept_header_handler(headers={"Range": 1}) == ""
    assert kwarg_accept_header_handler(
        headers={"Accept": "application/pdf"}
    ) == ("headers.Accept=application/pdf")


def test_kwarg_params_handler():
    assert kwarg_params_handler(x=1) == ""
    assert kwarg_params_handler(params=None) == ""
    assert kwarg_params_handler(params={}) == ""
    assert kwarg_params_handler(params={"Range": 2}) == "params.Range=2"
    assert kwarg_params_handler(params="(EP).(1000000)") == (
        "params.(EP).(1000000)"
    )
    assert kwarg_params_handler(params=b"Range=2") == "params.b'Range=2'"
    assert kwarg_params_handler(params={"b": 1, "a": 2}) == (
        kwarg_params_handler(params={"a": 2, "b": 1})
    )


def response(url):
    r = requests.Response()
    r.url = url
    r._content = b"body"
    r.request = requests.Request(
        "GET", url, headers={"Authorization": "Bearer foo", "Accept": "x"}
    ).prepare()
    return r


def test_without_credentials_strips_requests_in_history():
    final = response("https://example.org/final")
    final.history = [response("https://example.org/redirect")]

    clean = without_credentials(final)

    for r in [clean] + clean.history:
        assert "Authorization" not in r.request.headers
        assert r.request.headers["Accept"] == "x"
    # The original response is left untouched.
    assert final.request.headers["Authorization"] == "Bearer foo"
    assert final.history[0].request.headers["Authorization"] == "Bearer foo"
    assert clean.content == b"body"


def test_without_credentials_keeps_response_attributes():
    final = response("https://example.org/final")
    raw = object()
    final.raw = raw
    final._content_consumed = False

    clean = without_credentials(final)

    # copy.copy() goes through Response.__getstate__ and drops these.
    assert clean.raw is raw
    assert clean._content_consumed is False


def test_without_credentials_strips_next_request():
    final = response("https://example.org/final")
    final._next = requests.Request(
        "GET",
        "https://example.org/next",
        headers={"Authorization": "Bearer foo", "Accept": "x"},
    ).prepare()

    clean = without_credentials(final)

    assert "Authorization" not in clean._next.headers
    assert clean._next.headers["Accept"] == "x"
    assert final._next.headers["Authorization"] == "Bearer foo"


def test_without_credentials_handles_self_referential_history():
    # Before requests 2.34, the second and later redirect responses are listed
    # in their own history.
    hop = response("https://example.org/redirect")
    hop.history = [hop]
    final = response("https://example.org/final")
    final.history = [hop]

    clean = without_credentials(final)

    assert [r.url for r in clean.history] == [hop.url]
    assert "Authorization" not in clean.history[0].request.headers
    assert hop.history == [hop]
