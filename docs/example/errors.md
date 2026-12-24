(example-errors)=

# Errors and quotas

:::{div} sd-text-muted
Handle HTTP failures, OPS quota limits, and throttling rejections.
:::

The examples on this page use the `client` and `Docdb` imports from the
{ref}`Examples overview <examples>`.

By default, non-success responses raise `requests.HTTPError`. OPS quota errors
raise dedicated subclasses from `epo_ops.exceptions`:

```python
from requests.exceptions import HTTPError

from epo_ops.exceptions import (
    IndividualQuotaPerHourExceeded,
    RegisteredQuotaPerWeekExceeded,
    ThrottlingControlQuotaExceeded,
)

try:
    response = client.published_data(
        reference_type="publication",
        input=Docdb("1000000", "EP", "A1"),
    )
except IndividualQuotaPerHourExceeded:
    print("Hourly OPS quota exceeded")
except RegisteredQuotaPerWeekExceeded:
    print("Weekly OPS quota exceeded")
except ThrottlingControlQuotaExceeded as exc:
    status = exc.response.headers.get("X-Throttling-Control")
    print(f"OPS is overloaded, retry later: {status}")
except HTTPError as exc:
    print(f"OPS request failed: {exc}")
```

Disable automatic status checks when you want to inspect responses yourself.
Quota and throttling 403 responses still raise
`IndividualQuotaPerHourExceeded`, `RegisteredQuotaPerWeekExceeded`, or
`ThrottlingControlQuotaExceeded` even with `raise_for_status=False`, so catch
those exceptions separately if quota or throttling rejections may occur:

```python
client = epo_ops.Client(
    key="abc",
    secret="xyz",
    raise_for_status=False,
)

response = client.published_data(
    reference_type="publication",
    input=Docdb("0536425", "EP", "B1"),
    endpoint="fulltext",
)

if response.status_code == 413:
    print(response.text)
```

Expired access tokens are renewed automatically and the request is retried.
See {ref}`How python-epo-ops-client works <how-it-works>` for details.
