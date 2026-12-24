(features)=

# Features

:::{div} sd-text-muted
Optional subsystems that build on the middleware chain.
:::

These pages describe the throttling and caching features built into
python-epo-ops-client. Both are implemented as middlewares; see
{ref}`Middleware <middleware>` for the contract and ordering that connect them.

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} Throttler
:link: throttler
:link-type: ref
Respect OPS throttling limits with a one-minute rolling window and persistent
history.
:::

:::{grid-item-card} Cache
:link: cache
:link-type: ref
Serve repeated OPS requests from a local Dogpile cache.
:::
::::

```{toctree}
:maxdepth: 1
:hidden:
throttler/index
cache/index
```
