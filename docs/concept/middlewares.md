(middlewares)=

# Middlewares

Service requests and responses pass through each middleware object listed in
`client.middlewares`. Requests are processed in the listed order, and responses
are processed in reverse order. OPS authentication requests are made directly
with `requests.post` and do not pass through middleware hooks.

## Middleware contract

Each middleware subclasses `epo_ops.middlewares.Middleware` and implements
`process_request` and `process_response`:

- `process_request(env, url, data, **kwargs)` receives the request URL, data,
  and keyword arguments. It returns updated `url, data, kwargs`, and can place a
  prebuilt response in `env["response"]` to short-circuit the upstream request.
- `process_response(env, response)` receives the response and returns the
  response to use.

The request environment is reset for every service request. Its defaults
include `cache-key`, `from-cache`, `is-cached`, and `response`.

## Throttler

`Throttler` is enabled by default when no middlewares are supplied. It reads
the `X-Throttling-Control` response header and observes OPS throttling rules by
delaying requests based on historical service status in a storage backend. If
OPS reports a service as black with a `Retry-After` header, the throttler waits
for that retry interval while the record remains in storage. With the default
SQLite backend, records older than one minute are pruned, so a retry interval
longer than one minute is not honored in full by later requests.

The default storage is `SQLite`, which keeps a one-minute rolling window of
throttle history in `/var/tmp/python-epo-ops-client/throttle_history.db`. You
can pass a custom `Storage` implementation to `Throttler`:

```python
from epo_ops.middlewares import Throttler
from epo_ops.middlewares.throttle.storages import SQLite

throttler = Throttler(history_storage=SQLite("/path/to/throttle.db"))
```

To configure a custom path for the throttle database when constructing the
client, supply that throttler:

```python
from pathlib import Path

import epo_ops
from epo_ops.middlewares import Throttler
from epo_ops.middlewares.throttle.storages import SQLite

db_path = Path.home() / "throttle_history.db"
client = epo_ops.Client(
    key="key",
    secret="secret",
    middlewares=[Throttler(history_storage=SQLite(str(db_path)))],
)
```

A custom storage implements `Storage.delay_for(service)` to return the number
of seconds to wait before a request, and `Storage.update(headers)` to record
throttling headers from a response.

## Dogpile cache

`Dogpile` is an optional cache middleware based on
[dogpile.cache][]. By default it creates a DBM backend region with a timeout of
two weeks. It takes three optional arguments:

- `region`: A configured dogpile.cache `Region`.
- `kwargs_handlers`: Handlers that extract request elements for the cache key.
  By default the `X-OPS-Range` and `Range` headers, the `Accept` header, and
  query parameters are included.
- `http_status_codes`: HTTP status codes to cache. By default these are 200,
  404, 405, and 413. Do not add 400 or 403: the client would keep serving a
  cached expired-token error or quota error until the entry expires.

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

`Dogpile` requires `dogpile.cache`, which is listed in the package
dependencies.

[dogpile.cache]: https://dogpilecache.sqlalchemy.org/en/latest/
