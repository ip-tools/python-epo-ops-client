import pytest

from .helpers import mkcache, mksqlite, mkthrottler
from .helpers.ops_report import pytest_runtest_makereport  # noqa: F401
from .secrets import get_secrets_or_skip_tests


@pytest.fixture
def storage(request):
    return mksqlite(request)


@pytest.fixture
def recording_client(monkeypatch):
    from epo_ops import Client

    client = Client("key", "secret")
    calls = []

    def record_request(url, data, *args, **kwargs):
        calls.append((url, data, args, kwargs))
        return object()

    monkeypatch.setattr(client, "_make_request", record_request)
    return client, calls


@pytest.fixture
def reset_cached_client(request):
    from epo_ops import Client

    ops_key, ops_secret = get_secrets_or_skip_tests()
    return Client(
        ops_key,
        ops_secret,
        middlewares=[mkcache(request), mkthrottler(request)],
    )


@pytest.fixture(params=["reset_cached_client"])
def reset_cached_clients(request):
    return request.getfixturevalue(request.param)


@pytest.fixture(scope="module")
def module_cache(request):
    return mkcache(request)


@pytest.fixture(scope="module")
def default_client(request):
    from epo_ops import Client

    ops_key, ops_secret = get_secrets_or_skip_tests()

    return Client(ops_key, ops_secret, middlewares=[mkthrottler(request)])


@pytest.fixture(scope="module")
def cached_client(request, module_cache):
    from epo_ops import Client

    ops_key, ops_secret = get_secrets_or_skip_tests()

    return Client(
        ops_key, ops_secret, middlewares=[module_cache, mkthrottler(request)]
    )


@pytest.fixture(scope="module", params=["cached_client", "default_client"])
def clients(request):
    return request.getfixturevalue(request.param)


@pytest.fixture
def offline_client(request):
    """A client with dummy credentials, for tests that never reach live OPS."""
    from epo_ops import Client

    return Client("key", "secret", middlewares=[mkthrottler(request)])


@pytest.fixture
def offline_cached_client(request):
    """Like offline_client, with a fresh Dogpile cache in front."""
    from epo_ops import Client

    return Client(
        "key",
        "secret",
        middlewares=[mkcache(request), mkthrottler(request)],
    )
