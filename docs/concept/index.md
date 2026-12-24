(concepts)=

# Concepts

:::{div} sd-text-muted
Background on the request lifecycle and the middleware that connects requests
to features.
:::

These pages explain how python-epo-ops-client handles OPS requests and how
middleware options affect them.

- [How python-epo-ops-client works](how-it-works.md) follows a request from a
  client method through authentication, middleware, and OPS response handling.
- [Middleware](middleware.md) describes the middleware contract, ordering, and
  how to write custom middleware.

```{toctree}
:maxdepth: 1
:hidden:
how-it-works
middleware
```
