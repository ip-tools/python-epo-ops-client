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
include `cache-key`, `from-cache`, `is-cached`, `response`, and `method`, which
holds the HTTP method (`GET` or `POST`) of the service request.

## Throttler

`Throttler` is enabled by default when no middlewares are supplied. It reads
the `X-Throttling-Control` response header and observes OPS throttling rules by
delaying requests based on historical service status in a storage backend. If
OPS reports a service as black with a `Retry-After` header, the throttler waits
for that retry interval, also in later processes that share the storage.

The wait blocks the calling thread for the rest of the retry interval, which
can take hours. The client's `timeout` does not limit it. Before a wait longer
than 60 seconds, the throttler logs a warning with the service and the wait
time. Configure Python logging for the `epo_ops` logger to see it.

The default storage is `SQLite`, which keeps a one-minute rolling window of
throttle history in `/var/tmp/python-epo-ops-client/throttle_history.db`.
Records with a black status are kept until their retry interval ends. Until
then, the block also outranks a newer green status for the same service: OPS
servers do not share throttle state, so a green status from one server does not
prove that the block has ended.

You can pass a custom `Storage` implementation to `Throttler`:

```python
from epo_ops.middlewares import Throttler
from epo_ops.middlewares.throttle.storages import SQLite

throttler = Throttler(history_storage=SQLite("/path/to/throttle.db"))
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
  query parameters are included. The default `generate_key` also includes the
  URL and request data, and `process_request` prefixes the HTTP method.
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

Cached responses keep their originating request without its `Authorization`
header, so the cache stores no OPS access token.

`Dogpile` requires `dogpile.cache`, which is listed in the package
dependencies.

[dogpile.cache]: https://dogpilecache.sqlalchemy.org/en/latest/
