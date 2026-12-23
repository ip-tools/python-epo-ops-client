import os
from urllib.parse import parse_qs, urlparse

import pytest
import responses
from dogpile.cache import make_region
from platformdirs import user_cache_dir

import epo_ops
from epo_ops.api import Client
from epo_ops.middlewares.cache.dogpile import Dogpile, dogpile
from epo_ops.middlewares.cache.dogpile.locking import PortalockerFileLock
from epo_ops.models import Epodoc, Request


class Response(object):
    __slots__ = ["status_code", "_secret"]

    def __init__(self, status_code):
        self.status_code = status_code


def prefix(s):
    return "epo-ops-{0}|{1}".format(epo_ops.__version__, s)


@pytest.fixture(params=[200, 404, 405, 413])
def http_status_codes(request):
    return request.param


def test_default_instantiation():
    d = Dogpile()
    assert d.region.backend.filename == dogpile.DEFAULT_DBM_PATH
    assert dogpile.DEFAULT_DBM_PATH == os.path.join(
        user_cache_dir("python-epo-ops-client", appauthor=False), "cache.dbm"
    )
    assert d.region.backend.lock_factory is PortalockerFileLock


def test_default_region_cache_lookup(monkeypatch, tmp_path):
    monkeypatch.setattr(
        dogpile, "DEFAULT_DBM_PATH", str(tmp_path / "cache.dbm")
    )
    d = Dogpile()
    d.region.set("key", "value")
    assert d.region.get("key") == "value"


def test_generate_key(module_cache):
    assert module_cache.generate_key("a", "b", x="y") == prefix("a|b")
    assert module_cache.generate_key("a", "b", headers={"X-OPS-Range": 5}) == (
        prefix("a|b|headers.X-OPS-Range=5")
    )
    assert module_cache.generate_key(
        "a", "b", headers={"X-OPS-Range": 5}, x="x"
    ) == prefix("a|b|headers.X-OPS-Range=5")


def test_process_request_and_response(module_cache, http_status_codes):
    env = Request([]).default_env
    url = "x"
    data = http_status_codes
    response = Response(http_status_codes)
    response._secret = "me"  # noqa: S105
    key = module_cache.generate_key(url, data)

    # First process, nothing in cache
    module_cache.process_request(env, url, data)
    assert env["cache-key"] == key
    assert env["from-cache"] is False
    assert env["is-cached"] is False
    assert env["response"] is None

    # Let's set the cache
    module_cache.process_response(env, response)
    assert env["cache-key"] == key
    assert env["from-cache"] is False
    assert env["is-cached"] is True
    assert module_cache.region.get(key)._secret == response._secret

    # Reset the env (just like models.Request would do)
    env = Request([]).default_env

    # Now we should have cache
    module_cache.process_request(env, url, data)
    assert env["cache-key"] == key
    assert env["from-cache"] is True
    assert env["is-cached"] is False
    assert env["response"]._secret == response._secret

    # Cached shouldn't be set
    module_cache.process_response(env, response)
    assert env["cache-key"] == key
    assert env["from-cache"] is True
    assert env["is-cached"] is False
    assert env["response"]._secret == response._secret


def test_generate_key_distinguishes_image_requests(module_cache):
    def key(page, accept):
        return module_cache.generate_key(
            "url", "data", headers={"Accept": accept}, params={"Range": page}
        )

    tiff = "application/tiff"
    assert key(1, tiff) == prefix(
        "url|data|headers.Accept=application/tiff|params.Range=1"
    )
    assert key(1, tiff) != key(2, tiff)
    assert key(1, tiff) != key(1, "application/pdf")


@responses.activate
def test_cached_error_response_is_served_from_cache(module_cache):
    responses.add(
        responses.POST,
        "https://ops.epo.org/3.2/auth/accesstoken",
        json={"access_token": "foo", "expires_in": 42},
    )
    responses.add(
        responses.POST,
        "https://ops.epo.org/3.2/rest-services/published-data/publication/epodoc/biblio",
        status=404,
    )
    client = Client(
        "key", "secret", middlewares=[module_cache], raise_for_status=False
    )

    for _ in range(3):
        response = client.published_data("publication", Epodoc("EP1000000"))
        assert response.status_code == 404
    assert len(responses.calls) == 1 + 1


@responses.activate
def test_client_image_pages_and_formats_are_cached_separately(module_cache):
    responses.add(
        responses.POST,
        "https://ops.epo.org/3.2/auth/accesstoken",
        json={"access_token": "foo", "expires_in": 42},
    )

    def image(request):
        page = parse_qs(urlparse(request.url).query)["Range"][0]
        return 200, {}, "{0} {1}".format(page, request.headers["Accept"])

    responses.add_callback(
        responses.POST,
        "https://ops.epo.org/3.2/rest-services/published-data/images",
        callback=image,
    )
    client = Client("key", "secret", middlewares=[module_cache])
    path = "EP/1000000/A1/fullimage"

    for _ in range(2):
        assert client.image(path, 1).text == "1 application/tiff"
        assert client.image(path, 2).text == "2 application/tiff"
        assert (
            client.image(path, 1, document_format="application/pdf").text
            == "1 application/pdf"
        )
    # The second round is served from the cache.
    assert len(responses.calls) == 1 + 3


@responses.activate
def test_cached_response_carries_no_credentials(module_cache):
    responses.add(
        responses.POST,
        "https://ops.epo.org/3.2/auth/accesstoken",
        json={"access_token": "foo", "expires_in": 42},
    )
    responses.add(
        responses.POST,
        "https://ops.epo.org/3.2/rest-services/published-data/publication/epodoc/biblio",
        body="biblio",
    )
    client = Client("key", "secret", middlewares=[module_cache])

    live = client.published_data("publication", Epodoc("EP2000000"))
    cached = client.published_data("publication", Epodoc("EP2000000"))

    assert len(responses.calls) == 1 + 1
    # The caller still sees the request as sent; the cache stores none of it.
    assert live.request.headers["Authorization"] == "Bearer foo"
    assert "Authorization" not in cached.request.headers
    assert cached.text == live.text == "biblio"


@responses.activate
def test_streaming_response_keeps_live_content(module_cache):
    url = "https://ops.epo.org/3.2/rest-services/stream"
    responses.add(responses.GET, url, body=b"payload")
    request = Request([module_cache])

    live = request.get(url, stream=True)
    cached = request.get(url, stream=True)
    assert len(responses.calls) == 1

    assert live.content == b"payload"
    assert cached.content == b"payload"


@responses.activate
def test_streaming_response_stays_unread_for_memory_cache():
    region = make_region().configure("dogpile.cache.memory")
    url = "https://ops.epo.org/3.2/rest-services/stream-memory"
    responses.add(responses.GET, url, body=b"payload")
    request = Request([Dogpile(region)])

    response = request.get(url, stream=True)

    assert response.raw.read() == b"payload"


@responses.activate
def test_get_and_post_requests_are_cached_separately(module_cache):
    url = "https://ops.epo.org/3.2/rest-services/x"
    responses.add(responses.GET, url, body="get")
    responses.add(responses.POST, url, body="post")
    request = Request([module_cache])

    for _ in range(2):
        assert request.get(url).text == "get"
        assert request.post(url).text == "post"
    # The second round is served from the cache.
    assert len(responses.calls) == 2


@responses.activate
def test_generate_key_override_keeps_working(module_cache):
    class Cache(Dogpile):
        def generate_key(self, url, data, **kwargs):
            return "custom"

    url = "https://ops.epo.org/3.2/rest-services/y"
    other_url = "https://ops.epo.org/3.2/rest-services/z"
    responses.add(responses.GET, url, body="get")
    responses.add(responses.GET, other_url, body="other")
    responses.add(responses.POST, url, body="post")
    request = Request([Cache(module_cache.region)])

    assert request.get(url).text == "get"
    # The override gives both URLs one key, so this is served from the cache.
    assert request.get(other_url).text == "get"
    # The method still separates entries that share an overridden key.
    assert request.post(url).text == "post"
    assert len(responses.calls) == 2
