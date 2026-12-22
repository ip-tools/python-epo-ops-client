"""
Rules that every recording file passes through.

``pytest-recording`` stores OPS responses under ``cassettes/`` next to the test
module. The hooks here run before anything reaches the disk. They remove the
credentials and trim each response to what the client and the tests read.
"""

import json
import logging
import re
from xml.dom import minidom

import pytest
from vcr.persisters.filesystem import FilesystemPersister
from vcr.serializers import yamlserializer

# vcrpy logs each response before the hooks trim it, credentials included, and
# pytest prints the log of a failed test.
logging.getLogger("vcr").setLevel(logging.WARNING)

REDACTED = "REDACTED"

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


@pytest.fixture
def vcr_config():
    """Configure how `pytest-recording` records and replays."""
    hooks = RecordingHooks()
    return {
        "filter_headers": ["Authorization"],
        "before_record_request": hooks.remember_uri,
        "before_record_response": hooks.trim,
        "decode_compressed_response": True,
        "match_on": [
            "method",
            "scheme",
            "host",
            "port",
            "path",
            "query",
            "body",
            "ops_range",
        ],
    }


def pytest_recording_configure(vcr):
    """Register the matcher that `vcr_config` names."""
    vcr.register_matcher("ops_range", match_ops_range)


def match_ops_range(request, recorded):
    """Tell apart requests that differ only in the range they ask for."""
    for name in ("X-OPS-Range", "Range"):
        assert request.headers.get(name) == recorded.headers.get(name), name


class RecordingHooks:
    """
    Trim responses by the service that sent them.

    vcrpy passes only the response to the response hook. It always calls the
    request hook for the same exchange first, so that hook keeps the URI.
    """

    def __init__(self):
        self.uri = None

    def remember_uri(self, request):
        self.uri = request.uri
        return request

    def trim(self, response):
        return trim_response(self.uri, response)


def trim_response(uri, response):
    """
    Return the response cut down to what the client and the tests read.

    OPS terms forbid publishing OPS data as such. The reasoning is at
    https://github.com/ip-tools/python-epo-ops-client/issues/204.
    OPS error bodies stay whole: the client parses them, and they hold no
    patent data.
    """
    headers = {
        name: values
        for name, values in response["headers"].items()
        if name.lower() in KEEP_HEADERS
    }
    body = response["body"]["string"]
    if response["status"]["code"] >= 400 or not body:
        return dict(response, headers=headers)

    trimmed = _trim_body(uri, body, _header(response, "Content-Type"))
    for name in headers:
        if name.lower() == "content-length":
            headers[name] = [str(len(trimmed))]
    return dict(response, headers=headers, body={"string": trimmed})


def find_violations(path):
    """Return what must not be committed in the recording file at `path`."""
    requests, responses = FilesystemPersister.load_cassette(
        path, yamlserializer
    )[:2]
    violations = []
    for request, response in zip(requests, responses):
        if "authorization" in {name.lower() for name in request.headers}:
            violations.append("Authorization header: " + request.uri)
        trimmed = trim_response(request.uri, response)
        for part in ("headers", "body"):
            if trimmed[part] != response[part]:
                violations.append(
                    "untrimmed {0}: {1}".format(part, request.uri)
                )
        # The throttler obeys recorded headers. After a black status, a
        # replayed test would sleep for the recorded Retry-After.
        if "black" in _header(response, "X-Throttling-Control"):
            violations.append("black throttle status: " + request.uri)
    return violations


def _trim_body(uri, body, content_type):
    if uri.endswith("/auth/accesstoken"):
        return _trim_token(body)
    if "/rest-services/published-data/images" in uri:
        if not content_type.endswith("/tiff"):
            raise ValueError("No placeholder for {0}".format(content_type))
        return TIFF_PLACEHOLDER
    return _trim_xml(body, _keep_list(uri))


def _trim_token(body):
    # OPS also returns the consumer key and the developer's email address.
    # Keep only the two fields that the client reads.
    expires_in = json.loads(body)["expires_in"]
    token = {"access_token": REDACTED, "expires_in": expires_in}
    return json.dumps(token).encode("utf-8")


def _keep_list(uri):
    for service, keep in KEEP_LISTS:
        if re.search("/rest-services/{0}(/|$)".format(service), uri):
            return keep
    raise ValueError("No keep list for {0}".format(uri))


def _trim_xml(body, keep):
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


def _header(response, name):
    """Return a response header, or an empty string without one."""
    for key, values in response["headers"].items():
        if key.lower() == name.lower():
            return ", ".join(values)
    return ""
