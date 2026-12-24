(throttler)=

# Throttler

:::{div} sd-text-muted
Respect OPS throttling limits with a one-minute rolling window and persistent
history.
:::

`Throttler` is enabled by default when no middlewares are supplied. It reads
the `X-Throttling-Control` response header and observes OPS throttling rules by
delaying requests based on historical service status in a storage backend. If
OPS reports a service as black with a `Retry-After` header, the throttler waits
for that retry interval, also in later processes that share the storage.

The wait blocks the calling thread for the rest of the retry interval, which
can take hours. The client's `timeout` does not limit it. Before a wait longer
than 60 seconds, the throttler logs a warning with the service and the wait
time. Configure Python logging for the `epo_ops` logger to see it.

## Storage

The default storage is `SQLite`, which keeps a one-minute rolling window of
throttle history in `throttle_history.db` under the platform-specific user state
directory returned by
`platformdirs.user_state_dir("python-epo-ops-client", appauthor=False)`.

You can find that path here on different systems:

| System | Path |
|:-------|:-----|
| Linux | `~/.local/state/python-epo-ops-client` |
| macOS | `~/Library/Application Support/python-epo-ops-client` |
| Windows | `%LOCALAPPDATA%\python-epo-ops-client` |

The paths in the table are defaults. On Linux, setting `XDG_STATE_HOME`
overrides the default location. To share throttle history across workers or
rolling versions, configure the same `db_path` on every client. The default
location must be writable; with a read-only home directory, such as for service
accounts or containers, pass a writable path to `SQLite(db_path=...)`.

Records with a black status are kept until their retry interval ends. Until
then, the block also outranks a newer green status for the same service: OPS
servers do not share throttle state, so a green status from one server does not
prove that the block has ended.

### Custom storage

You can pass a custom `Storage` implementation to `Throttler`:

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
