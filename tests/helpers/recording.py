"""
Rules that every recording file passes through.

``pytest-recording`` stores OPS responses under ``cassettes/`` next to the test
module. The hooks here run before anything reaches the disk. They remove the
credentials and trim each response to what the client and the tests read.
"""

import json
import logging
import re
import threading
from xml.dom import minidom

import pytest
from vcr.persisters.filesystem import FilesystemPersister
from vcr.serializers import yamlserializer

# vcrpy logs each response before the hooks trim it, credentials included, and
# pytest prints the log of a failed test.
logging.getLogger("vcr").setLevel(logging.WARNING)

REDACTED = "REDACTED"

# The request headers that may hold credentials. A cookie is sent when OPS sets
# one in a redirect.
PRIVATE_REQUEST_HEADERS = ("Authorization", "Cookie")

# The response headers that the client or the tests read. OPS also sends the
# IP address of the caller, cookies, and the quota used by the account.
KEEP_HEADERS = {
    "content-length",
    "content-type",
    "retry-after",
    "x-api",
    "x-rejection-reason",
    "x-throttling-control",
}

# The throttler obeys recorded headers, so a replay would wait as long as OPS
# asked for during the recording. The throttler's own tests cover low limits.
CALM_THROTTLE_STATUS = (
    "idle (images=green:1000, inpadoc=green:1000, other=green:1000, "
    "retrieval=green:1000, search=green:1000)"
)

# The smallest TIFF: a header plus an image directory without entries.
TIFF_PLACEHOLDER = b"II*\x00\x08\x00\x00\x00" + b"\x00" * 6

# Per service, the elements the tests check, with the attributes they check.
# Services are searched in order, from most to least specific path.
KEEP_LISTS = (
    ("family", {
        "patent-family": ("legal",),
        "exchange-document": (),
        "bibliographic-data": (),
        "legal": (),
    }),
    ("legal", {"legal": ()}),
    ("number-service", {"standardization": ()}),
    ("published-data/search", {
        "biblio-search": (),
        "range": ("begin", "end"),
    }),
    ("published-data", {"bibliographic-data": ()}),
    ("register/search", {
        "register-documents": (),
        "range": ("begin", "end"),
    }),
    ("register", {"bibliographic-data": ()}),
)  # fmt: skip


# vcrpy passes only the response to the response hook, so the request hook keeps
# the URI. Each thread keeps its own, so overlapping requests don't mix.
_exchange = threading.local()


@pytest.fixture
def vcr_config():
    """Configure how `pytest-recording` records and replays."""
    return {
        "filter_headers": list(PRIVATE_REQUEST_HEADERS),
        "before_record_request": remember_uri,
        "before_record_response": trim,
        "decode_compressed_response": True,
        "match_on": [
            "method",
            "scheme",
            "host",
            "port",
            "path",
            "query",
            "body",
            "ops_headers",
        ],
    }


def pytest_recording_configure(vcr):
    """Register the matcher that `vcr_config` names."""
    vcr.register_matcher("ops_headers", match_ops_headers)


def is_live_run(config):
    """Tell whether tests call live OPS, to check it or to record it."""
    record_mode = config.getoption("--record-mode") or "none"
    return config.getoption("--disable-recording") or record_mode != "none"


def match_ops_headers(request, recorded):
    """Tell apart requests that differ only in their range or media type."""
    for name in ("X-OPS-Range", "Range", "Accept"):
        assert request.headers.get(name) == recorded.headers.get(name), name


def remember_uri(request):
    """Keep the URI for `trim`, which vcrpy calls next in the same thread."""
    _exchange.uri = request.uri
    return request


def trim(response):
    """Trim a response by the service that sent it."""
    return trim_response(_exchange.uri, response)


def trim_response(uri, response):
    """
    Return the response cut down to what the client and the tests read.

    OPS terms forbid publishing OPS data as such. The reasoning is at
    https://github.com/ip-tools/python-epo-ops-client/issues/204.
    OPS error bodies stay whole: the client parses them, and they hold no
    patent data. A failed login is the exception. Its body may hold the
    consumer key and the developer's email address, so it is never recorded.
    """
    if _is_failed_login(uri, response):
        raise ValueError(
            "Will not record a failed login, HTTP {0}: {1}".format(
                response["status"]["code"], uri
            )
        )
    headers = {
        name: values
        for name, values in response["headers"].items()
        if name.lower() in KEEP_HEADERS
    }
    _replace_header(headers, "X-Throttling-Control", CALM_THROTTLE_STATUS)
    body = response["body"]["string"]
    if response["status"]["code"] >= 400 or not body:
        return dict(response, headers=headers)

    trimmed = _trim_body(uri, body, _header(response, "Content-Type"))
    _replace_header(headers, "Content-Length", str(len(trimmed)))
    return dict(response, headers=headers, body={"string": trimmed})


def find_violations(path):
    """Return what must not be committed in the recording file at `path`."""
    requests, responses = FilesystemPersister.load_cassette(
        path, yamlserializer
    )[:2]
    violations = []
    for request, response in zip(requests, responses):
        sent = {name.lower() for name in request.headers}
        for name in PRIVATE_REQUEST_HEADERS:
            if name.lower() in sent:
                violations.append("{0} header: {1}".format(name, request.uri))
        if _is_failed_login(request.uri, response):
            violations.append("failed login: " + request.uri)
            continue
        trimmed = trim_response(request.uri, response)
        for part in ("headers", "body"):
            if trimmed[part] != response[part]:
                violations.append(
                    "untrimmed {0}: {1}".format(part, request.uri)
                )
    return violations


def is_login(uri):
    """Tell whether the URI is the OPS login, which returns a token."""
    return uri.endswith("/auth/accesstoken")


def _is_failed_login(uri, response):
    """Tell whether OPS refused a login."""
    return is_login(uri) and response["status"]["code"] >= 400


def _trim_body(uri, body, content_type):
    """Trim a body by its service, or raise `ValueError` without a rule for it."""
    if is_login(uri):
        return _trim_token(body)
    if "/rest-services/published-data/images" in uri:
        if not content_type.endswith("/tiff"):
            raise ValueError("No placeholder for {0}".format(content_type))
        return TIFF_PLACEHOLDER
    keep = _keep_list(uri)
    if content_type and "xml" not in content_type:
        raise ValueError(
            "Only XML bodies can be trimmed, not {0}: {1}".format(
                content_type, uri
            )
        )
    return _trim_xml(body, keep)


def _trim_token(body):
    """Cut a login body down to the expiry time and a redacted token."""
    # OPS also returns the consumer key and the developer's email address.
    # Keep only the two fields that the client reads.
    expires_in = json.loads(body)["expires_in"]
    token = {"access_token": REDACTED, "expires_in": expires_in}
    return json.dumps(token).encode("utf-8")


def _keep_list(uri):
    """Return the keep list for the URI's service, or raise `ValueError`."""
    for service, keep in KEEP_LISTS:
        if re.search("/rest-services/{0}(/|$)".format(service), uri):
            return keep
    raise ValueError("No keep list for {0}".format(uri))


def _trim_xml(body, keep):
    """Cut an XML body down to the elements and attributes in `keep`."""
    # Unlike ElementTree, minidom preserves the namespace prefixes, which the
    # tests check. The input comes from OPS or from a reviewed recording file.
    root = minidom.parseString(body).documentElement  # noqa: S318
    _prune(root, keep)
    return root.toxml("utf-8")


def _prune(element, keep):
    """Drop everything but kept elements, their ancestors and namespaces."""
    for child in list(element.childNodes):
        if child.nodeType != child.ELEMENT_NODE or not _prune(child, keep):
            element.removeChild(child)

    kept_attributes = keep.get(element.localName, ())
    for name in list(element.attributes.keys()):
        if name.split(":")[0] != "xmlns" and name not in kept_attributes:
            element.removeAttribute(name)

    return element.localName in keep or element.hasChildNodes()


def _replace_header(headers, name, value):
    """Set a header to a new value, but only if it is present."""
    for key in headers:
        if key.lower() == name.lower():
            headers[key] = [value]


def _header(response, name):
    """Return a response header, or an empty string without one."""
    for key, values in response["headers"].items():
        if key.lower() == name.lower():
            return ", ".join(values)
    return ""
