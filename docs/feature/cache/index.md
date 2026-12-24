(cache)=

# Cache

:::{div} sd-text-muted
Serve repeated OPS requests from a local Dogpile cache.
:::

`Dogpile` is an optional cache middleware based on [dogpile.cache][]. By default
it creates a DBM backend region in `cache.dbm` under the platform-specific user
cache directory returned by
`platformdirs.user_cache_dir("python-epo-ops-client", appauthor=False)`, with a
timeout of two weeks. The DBM backend uses a `portalocker`-based file lock so
the cache works across platforms, including Windows.

## Storage

You can find that path here on different systems:

| System | Path |
|:-------|:-----|
| Linux | `~/.cache/python-epo-ops-client` |
| macOS | `~/Library/Caches/python-epo-ops-client` |
| Windows | `%LOCALAPPDATA%\python-epo-ops-client\Cache` |

The paths in the table are defaults. On Linux, setting `XDG_CACHE_HOME`
overrides the default location. The default location must be writable; with a
read-only home directory, such as for service accounts or containers, pass a
`region` configured with a writable location.

## Options

`Dogpile` takes three optional arguments:

- `region`: A configured dogpile.cache `Region`.
- `kwargs_handlers`: Handlers that extract request elements for the cache key.
  By default the `X-OPS-Range` and `Range` headers, the `Accept` header, and
  query parameters are included. The default `generate_key` also includes the
  URL and request data, and `process_request` prefixes the HTTP method.
- `http_status_codes`: HTTP status codes to cache. By default these are 200,
  404, 405, and 413. Do not add 400 or 403: the client would keep serving a
  cached expired-token error or quota error until the entry expires.

## Usage

Enable caching by placing the cache middleware first in most cases:

```python
import epo_ops

middlewares = [
    epo_ops.middlewares.Dogpile(),
    epo_ops.middlewares.Throttler(),
]
client = epo_ops.Client(
    key="key",
    secret="secret",
    middlewares=middlewares,
)
```

To configure a custom cache path, create a `dogpile.cache.Region` and pass it
as the `region` argument:

```python
from pathlib import Path

from dogpile.cache import make_region

import epo_ops
from epo_ops.middlewares.cache.dogpile.locking import PortalockerFileLock

cache_path = Path.home() / "epo-ops-cache.dbm"
region = make_region().configure(
    "dogpile.cache.dbm",
    expiration_time=60 * 60 * 24 * 14,  # two weeks
    arguments={
        "filename": str(cache_path),
        "lock_factory": PortalockerFileLock,
    },
)
client = epo_ops.Client(
    key="key",
    secret="secret",
    middlewares=[
        epo_ops.middlewares.Dogpile(region=region),
        epo_ops.middlewares.Throttler(),
    ],
)
```

Cached responses keep their originating request without its `Authorization`
header, so the cache stores no OPS access token.

`Dogpile` requires `dogpile.cache`, which is listed in the package
dependencies.

[dogpile.cache]: https://dogpilecache.sqlalchemy.org/en/latest/
