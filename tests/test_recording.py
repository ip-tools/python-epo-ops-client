"""Tests for the recording rules, on made-up bodies and without live OPS."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import requests
import vcr
import yaml
from vcr.request import Request

from epo_ops import Client

from .helpers import mkthrottler, recording
from .helpers.api_helpers import find_range
from .helpers.recording import (
    CALM_THROTTLE_STATUS,
    find_violations,
    match_ops_headers,
    trim_response,
)

AUTH_URL = "https://ops.epo.org/3.2/auth/accesstoken"
SERVICES_URL = "https://ops.epo.org/3.2/rest-services/"
RECORDING_FILES = sorted(Path(__file__).parent.glob("**/cassettes/**/*.yaml"))

TOKEN_BODY = json.dumps(
    {
        "developer.email": "jane@example.org",
        "client_id": "consumer-key",
        "access_token": "secret-token",
        "expires_in": "1199",
    }
).encode()

SEARCH_BODY = b"""<?xml version="1.0" encoding="UTF-8"?>
<?xml-stylesheet type="text/xsl" href="/3.0/style/exchange.xsl"?>
<ops:world-patent-data xmlns="http://www.epo.org/exchange"
    xmlns:ops="http://ops.epo.org">
  <ops:meta name="elapsed-time" value="21"/>
  <ops:biblio-search total-result-count="10000">
    <ops:query syntax="CQL">applicant=IBM</ops:query>
    <ops:range begin="5" end="6"/>
    <ops:search-result>
      <!-- Secret comment -->
      <publication-reference family-id="123">
        <document-id><doc-number>Secret number</doc-number></document-id>
      </publication-reference>
    </ops:search-result>
  </ops:biblio-search>
</ops:world-patent-data>"""

FAMILY_BODY = b"""<ops:world-patent-data
    xmlns="http://www.epo.org/exchange" xmlns:ops="http://ops.epo.org">
  <ops:patent-family legal="true" total-result-count="1">
    <ops:family-member family-id="123">
      <exchange-document country="EP" doc-number="1000000">
        <bibliographic-data>
          <invention-title lang="en">Secret title</invention-title>
        </bibliographic-data>
        <abstract><p>Secret abstract</p></abstract>
      </exchange-document>
      <ops:legal code="PG25" desc="Secret event">
        <ops:pre line="1">Secret event</ops:pre>
      </ops:legal>
    </ops:family-member>
  </ops:patent-family>
</ops:world-patent-data>"""


def make_response(body, status=200, **headers):
    return {
        "status": {"code": status, "message": "OK"},
        "headers": {
            name.replace("_", "-"): [value] for name, value in headers.items()
        },
        "body": {"string": body},
    }


def trim(path, body, **headers):
    response = trim_response(
        SERVICES_URL + path, make_response(body, **headers)
    )
    return response["body"]["string"].decode()


@pytest.mark.parametrize("path", RECORDING_FILES, ids=str)
def test_committed_recording_file_follows_the_rules(path):
    assert find_violations(path) == []


def test_trim_search():
    text = trim("published-data/search", SEARCH_BODY)

    assert text == (
        '<ops:world-patent-data xmlns="http://www.epo.org/exchange" '
        'xmlns:ops="http://ops.epo.org"><ops:biblio-search>'
        '<ops:range begin="5" end="6"/>'
        "</ops:biblio-search></ops:world-patent-data>"
    )
    assert find_range(text, 'begin="5"')
    assert find_range(text, 'end="6"')


def test_trim_family():
    text = trim("family/publication/docdb/EP.1000000.A1/biblio", FAMILY_BODY)

    assert 'patent-family legal="true"' in text
    assert (
        "<exchange-document><bibliographic-data/></exchange-document>" in text
    )
    assert "<ops:legal/>" in text
    for data in ("Secret", "PG25", "123", "1000000", "total-result-count"):
        assert data not in text


def test_trim_applies_the_keep_list_of_the_service():
    text = trim("published-data/publication/docdb/biblio", FAMILY_BODY)

    assert "<bibliographic-data/>" in text
    assert "ops:legal" not in text


@pytest.mark.parametrize(
    "path, element",
    [
        ("legal/publication/docdb", "legal"),
        ("number-service/application/original/docdb", "standardization"),
        ("register/publication/epodoc/biblio", "bibliographic-data"),
        ("register/search", "register-documents"),
    ],
)
def test_trim_other_services(path, element):
    body = '<data><{0} id="1">Secret</{0}><other/></data>'.format(element)

    assert trim(path, body.encode()) == "<data><{0}/></data>".format(element)


def test_trim_image():
    uri = SERVICES_URL + "published-data/images?Range=1"
    response = make_response(b"II*\x00 pixels", Content_Type="image/tiff")

    trimmed = trim_response(uri, response)

    assert trimmed["body"]["string"].startswith(b"II*\x00")
    assert b"pixels" not in trimmed["body"]["string"]
    assert trimmed["headers"] == response["headers"]


def test_trim_token():
    response = trim_response(AUTH_URL, make_response(TOKEN_BODY))

    assert json.loads(response["body"]["string"]) == {
        "access_token": "REDACTED",
        "expires_in": "1199",
    }


def test_trim_keeps_error_body():
    body = b"<error><message>invalid_access_token</message></error>"
    response = make_response(body, status=400)

    assert trim_response(SERVICES_URL + "family", response) == response


def test_trim_rejects_failed_login():
    response = make_response(TOKEN_BODY, status=403)

    with pytest.raises(ValueError, match="failed login.* HTTP 403") as error:
        trim_response(AUTH_URL, response)

    # The message ends up in the test output, which may be public.
    assert "consumer-key" not in str(error.value)
    assert "jane@example.org" not in str(error.value)


def test_trim_updates_content_length():
    response = make_response(
        SEARCH_BODY, content_length="999", X_API="ops-v3.2"
    )

    trimmed = trim_response(SERVICES_URL + "published-data/search", response)

    assert trimmed["headers"] == {
        "content-length": [str(len(trimmed["body"]["string"]))],
        "X-API": ["ops-v3.2"],
    }


@pytest.mark.parametrize(
    "body, status", [(SEARCH_BODY, 200), (b"", 200), (b"<fault/>", 403)]
)
def test_trim_replaces_throttle_status(body, status):
    response = make_response(
        body,
        status=status,
        X_Throttling_Control="overloaded (search=red:1)",
    )

    trimmed = trim_response(SERVICES_URL + "published-data/search", response)

    assert trimmed["headers"] == {
        "X-Throttling-Control": [CALM_THROTTLE_STATUS]
    }


@pytest.mark.parametrize("status", [200, 403])
def test_trim_drops_headers_that_nothing_reads(status):
    kept = {
        "x-api": "ops-v3.2",
        "x-throttling-control": CALM_THROTTLE_STATUS,
        "x-rejection-reason": "RegisteredQuotaPerWeek",
        "retry-after": "1000",
    }
    private = {
        "set-cookie": "__cf_bm=secret",
        "x-epo-client-ip": "192.0.2.1",
        "x-epo-forwarded": "[192.0.2.1]",
        "x-registeredquotaperweek-used": "123",
    }
    response = make_response(b"", status=status, **kept, **private)

    trimmed = trim_response(SERVICES_URL + "family", response)

    assert trimmed["headers"] == {k: [v] for k, v in kept.items()}


def test_trim_rejects_what_it_has_no_rule_for():
    with pytest.raises(ValueError, match="No keep list"):
        trim("classification/cpc/A01B", b"<data/>")
    with pytest.raises(ValueError, match="No placeholder"):
        trim("published-data/images", b"%PDF", Content_Type="application/pdf")
    with pytest.raises(ValueError, match="Only XML .* application/json"):
        trim("family", b"{}", Content_Type="application/json")


def test_hooks_keep_overlapping_requests_apart():
    recording.remember_uri(Request("POST", SERVICES_URL + "family", None, {}))

    # A second thread sends its request before the first response arrives.
    register = Request("POST", SERVICES_URL + "register", None, {})
    other = threading.Thread(target=recording.remember_uri, args=(register,))
    other.start()
    other.join()

    trimmed = recording.trim(make_response(FAMILY_BODY))
    assert b"patent-family" in trimmed["body"]["string"]


@pytest.mark.parametrize("name", ["X-OPS-Range", "Range", "Accept"])
def test_match_tells_requests_apart_by_header(name):
    def make_request(value):
        return Request("POST", SERVICES_URL + "family", None, {name: value})

    match_ops_headers(make_request("a"), make_request("a"))
    with pytest.raises(AssertionError, match=name):
        match_ops_headers(make_request("a"), make_request("b"))


@pytest.fixture
def recording_file(tmp_path):
    """Write a recording file with one exchange."""

    def write(uri, response, request_headers=None):
        request = {
            "method": "POST",
            "uri": uri,
            "body": None,
            "headers": request_headers or {},
        }
        exchange = {"request": request, "response": response}
        path = tmp_path / "recording.yaml"
        path.write_text(
            yaml.safe_dump({"version": 1, "interactions": [exchange]})
        )
        return path

    return write


def test_guard_accepts_trimmed_recording(recording_file):
    uri = SERVICES_URL + "published-data/search"
    response = make_response(
        SEARCH_BODY, X_Throttling_Control="idle (search=green:15)"
    )

    assert (
        find_violations(recording_file(uri, trim_response(uri, response))) == []
    )


@pytest.mark.parametrize("name", ["Authorization", "Cookie"])
def test_guard_rejects_private_request_header(recording_file, name):
    path = recording_file(
        SERVICES_URL + "family",
        make_response(b""),
        request_headers={name.lower(): ["secret"]},
    )

    assert find_violations(path) == [
        "{0} header: {1}family".format(name, SERVICES_URL)
    ]


@pytest.mark.parametrize(
    "uri, body",
    [
        (AUTH_URL, TOKEN_BODY),
        (SERVICES_URL + "published-data/search", SEARCH_BODY),
    ],
)
def test_guard_rejects_untrimmed_body(recording_file, uri, body):
    path = recording_file(uri, make_response(body))

    assert find_violations(path) == ["untrimmed body: " + uri]


def test_guard_rejects_failed_login(recording_file):
    path = recording_file(AUTH_URL, make_response(TOKEN_BODY, status=403))

    assert find_violations(path) == ["failed login: " + AUTH_URL]


def test_guard_rejects_untrimmed_headers(recording_file):
    uri = SERVICES_URL + "family"
    response = make_response(b"", x_epo_client_ip="192.0.2.1")

    assert find_violations(recording_file(uri, response)) == [
        "untrimmed headers: " + uri
    ]


def test_guard_rejects_real_throttle_status(recording_file):
    uri = SERVICES_URL + "published-data/search"
    response = make_response(
        b"<fault/>", status=403, X_Throttling_Control="busy (search=black:0)"
    )

    assert find_violations(recording_file(uri, response)) == [
        "untrimmed headers: " + uri
    ]


class FakeOPS(BaseHTTPRequestHandler):
    """Answer the auth request, and echo the range of a search request."""

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        body = TOKEN_BODY
        if self.path.endswith("/search"):
            begin, end = self.headers["X-OPS-Range"].split("-")
            body = SEARCH_BODY.replace(b'"5"', b'"%s"' % begin.encode())
            body = body.replace(b'"6"', b'"%s"' % end.encode())
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-EPO-Client-IP", "192.0.2.1")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def fake_ops():
    server = HTTPServer(("127.0.0.1", 0), FakeOPS)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    yield server
    server.shutdown()
    thread.join()
    server.server_close()


@pytest.mark.block_network(allowed_hosts=["127.0.0.1"])
@pytest.mark.parametrize("name", ["Authorization", "Cookie"])
def test_recorder_drops_private_request_header(
    tmp_path, vcr_config, fake_ops, name
):
    # This test never replays, so it needs no matchers.
    del vcr_config["match_on"]
    path = tmp_path / "recording.yaml"
    url = "http://127.0.0.1:{0}/3.2/auth/accesstoken".format(
        fake_ops.server_port
    )

    with vcr.VCR(**vcr_config).use_cassette(str(path), record_mode="all"):
        requests.post(url, data="x", headers={name: "secret"}, timeout=5)

    recorded = path.read_text()
    assert url in recorded
    assert name not in recorded


@pytest.mark.block_network(allowed_hosts=["127.0.0.1"])
def test_record_then_replay(request, tmp_path, vcr_config, fake_ops, caplog):
    recorder = vcr.VCR(**vcr_config)
    request.config.hook.pytest_recording_configure(
        config=request.config, vcr=recorder
    )
    path = tmp_path / "recording.yaml"

    def search(key, begin, end):
        client = Client(key, "secret", middlewares=[mkthrottler(request)])
        url = "http://127.0.0.1:{0}/3.2".format(fake_ops.server_port)
        client.__auth_url__ = url + "/auth/accesstoken"
        client.__service_url_prefix__ = url + "/rest-services"
        return client.published_data_search("applicant=IBM", begin, end).text

    with recorder.use_cassette(str(path), record_mode="all"):
        # The test sees the live body. Only the recording file is trimmed.
        assert "Secret number" in search("real-key", 5, 6)
        search("real-key", 50, 60)

    recorded = path.read_text()
    assert find_violations(path) == []
    assert "192.0.2.1" not in recorded
    for secret in ("Authorization", "secret-token", "consumer-key", "Secret"):
        assert secret not in recorded
        # pytest prints the log of a failed test, on CI in public.
        assert secret not in caplog.text

    # The replay asks in the opposite order, so only the range tells them apart.
    with recorder.use_cassette(str(path), record_mode="none") as recording:
        assert find_range(search("dummy-key", 50, 60), 'begin="50"')
        assert find_range(search("dummy-key", 5, 6), 'begin="5"')
        assert recording.all_played
