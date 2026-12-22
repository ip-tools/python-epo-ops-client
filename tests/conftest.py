import pytest

from .helpers import mkcache, mksqlite, mkthrottler
from .helpers.ops_report import pytest_runtest_makereport  # noqa: F401
from .helpers.recording import pytest_recording_configure, vcr_config  # noqa: F401
from .secrets import load_ops_credentials


def pytest_configure(config):
    # `--block-network` also blocks a `--disable-recording` run, so it can't be
    # a default in `pyproject.toml`. A recording run may keep it: the plugin
    # opens the network for the tests that record.
    if not config.getoption("--disable-recording"):
        config.option.block_network = True


@pytest.fixture
def storage(request):
    return mksqlite(request)


@pytest.fixture(scope="module")
def module_cache(request):
    return mkcache(request)


@pytest.fixture
def default_client(request):
    """
    A client for tests that replay a recording file, or call live OPS.

    Real credentials load only in a live run. Each test gets its own client, so
    each recording file holds its own auth exchange.
    """
    from epo_ops import Client

    key, secret = "key", "secret"
    if is_live_run(request.config):
        key, secret = load_ops_credentials()
    return Client(key, secret, middlewares=[mkthrottler(request)])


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


def is_live_run(config):
    """Tell whether tests call live OPS, to check it or to record it."""
    record_mode = config.getoption("--record-mode") or "none"
    return config.getoption("--disable-recording") or record_mode != "none"
