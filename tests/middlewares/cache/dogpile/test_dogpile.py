import os
from urllib.parse import parse_qs, urlparse

import portalocker
import pytest
import responses
from platformdirs import user_cache_dir

import epo_ops
from epo_ops.api import Client
from epo_ops.middlewares.cache.dogpile import Dogpile, dogpile, locking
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


def test_portalocker_file_lock_blocks_concurrent_writer(tmp_path):
    filename = str(tmp_path / "cache.dbm.lock")
    first = PortalockerFileLock(filename)
    second = PortalockerFileLock(filename)
    assert first.acquire_write_lock(wait=True)
    try:
        assert not second.acquire_write_lock(wait=False)
    finally:
        first.release_write_lock()


def test_portalocker_file_lock_tracks_open_state(tmp_path):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    assert not lock.is_open
    assert lock.acquire_write_lock(wait=True)
    assert lock.is_open
    lock.release_write_lock()
    assert not lock.is_open


def test_portalocker_file_lock_release_without_acquire(tmp_path):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    lock.release_write_lock()
    assert not lock.is_open


def test_portalocker_file_lock_reraises_blocking_lock_failure(
    tmp_path, monkeypatch
):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    handles = []

    def fail_lock(file_handle, flags):
        handles.append(file_handle)
        raise portalocker.LockException("locked")

    monkeypatch.setattr(locking.portalocker, "lock", fail_lock)
    with pytest.raises(portalocker.LockException):
        lock.acquire_write_lock(wait=True)
    assert handles[0].closed
    assert not lock.is_open


def test_portalocker_file_lock_closes_handle_on_lock_error(
    tmp_path, monkeypatch
):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    handles = []

    def fail_lock(file_handle, flags):
        handles.append(file_handle)
        raise RuntimeError("boom")

    monkeypatch.setattr(locking.portalocker, "lock", fail_lock)
    with pytest.raises(RuntimeError, match="boom"):
        lock.acquire_read_lock(wait=True)
    assert handles[0].closed
    assert not lock.is_open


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
