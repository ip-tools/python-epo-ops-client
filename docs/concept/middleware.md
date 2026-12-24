(middleware)=

# Middleware

:::{div} sd-text-muted
Understand the middleware contract and ordering, and how to write your own.
:::

Service requests and responses pass through each middleware object listed in
`client.middlewares`. Requests are processed in the listed order, and responses
are processed in reverse order. OPS authentication requests are made directly
with `requests.post` and do not pass through middleware hooks.

Throttling and caching are implemented as middlewares. Their behavior and
configuration are described on the {ref}`Throttler <throttler>` and
{ref}`Cache <cache>` feature pages.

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

## Middleware ordering

Requests are processed in the order middlewares are listed on the client, and
responses are processed in reverse order. Caching middleware should usually be
first so a cache hit can short-circuit the request and throttling logic:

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

## Custom middleware

Subclass `epo_ops.middlewares.Middleware` to add behavior to the request or
response path. Implement both `process_request` and `process_response`; the base
class raises `NotImplementedError` for each:

```python
from epo_ops.middlewares import Middleware


class RequestLogger(Middleware):
    """Log the HTTP method of every service request."""

    def process_request(self, env, url, data, **kwargs):
        print(env["method"], url)
        return url, data, kwargs

    def process_response(self, env, response):
        return response
```

Pass instances to the `middlewares` argument of `epo_ops.Client` alongside the
middlewares you want to keep. When no middlewares are supplied, the client uses
`[Throttler()]`.
