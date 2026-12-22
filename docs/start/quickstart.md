(quickstart)=

# Quickstart

This walkthrough creates an `epo_ops.Client` and retrieves published patent
data from the EPO OPS API. You need an OPS account with a consumer key and
secret from the [Developer's Area][developer's area].

## Before you begin

1. {ref}`Install python-epo-ops-client <installation>`.
2. Have your OPS consumer key and secret ready.

## Create a client

Pass your OPS credentials when instantiating the client. The default client
uses the Throttler middleware and raises `requests.HTTPError` for non-success
responses.

```python
import epo_ops

client = epo_ops.Client(key="abc", secret="xyz")
```

On Windows, the default SQLite throttle storage cannot use its `/var/tmp` path
and client construction raises `sqlite3.OperationalError`. Pass a `Throttler`
with a writable SQLite path; see {ref}`Throttler <middlewares>` for an example.

## Retrieve bibliographic data

Use a `Docdb` or `Epodoc` identifier to request a publication:

```python
response = client.published_data(
    # publication, application, priority
    reference_type="publication",
    # docdb, epodoc
    input=epo_ops.models.Docdb("1000000", "EP", "A1"),
    # optional, defaults to biblio in case of published_data
    endpoint="biblio",
    # optional, list of constituents
    constituents=[],
)

print(response.status_code)
print(response.text)
```

The response is a `requests.Response` object. The client does not interpret
the OPS XML or JSON payload, so parse `response.text` or `response.content`
for your own purposes.

## Retrieve descriptions and claims

Use the `published_data` endpoint argument to request other document parts:

```python
description = client.published_data(
    reference_type="publication",
    input=epo_ops.models.Docdb("1000000", "EP", "A1"),
    endpoint="description",
)

claims = client.published_data(
    reference_type="publication",
    input=epo_ops.models.Docdb("1000000", "EP", "A1"),
    endpoint="claims",
)
```

## Retrieve multiple documents

For bulk `published_data` requests, pass a list of documents to `Docdb`:

```python
response = client.published_data(
    reference_type="publication",
    input=epo_ops.models.Docdb(
        [
            ("1000000", "EP", "A1"),
            ("1000001", "EP", "A1"),
        ]
    ),
)
```

For Epodoc identifiers, pass a list of `Epodoc` models to the `published_data`
input field. The other document services (`family`, `legal`, `number`, and
`register`) accept only a single document.

## Handle errors

By default, non-success HTTP responses raise `requests.HTTPError`. OPS quota
errors raise subclasses of `requests.HTTPError` from `epo_ops.exceptions`:

```python
from requests.exceptions import HTTPError

try:
    response = client.published_data(
        reference_type="publication",
        input=epo_ops.models.Docdb("1000000", "EP", "A1"),
    )
except HTTPError as exc:
    print(exc)
```

Pass `raise_for_status=False` to the client if you prefer to inspect response
status codes yourself. Quota and throttling 403 responses still raise
`IndividualQuotaPerHourExceeded`, `RegisteredQuotaPerWeekExceeded`, or
`ThrottlingControlQuotaExceeded` even with this flag disabled. Expired access
tokens are renewed automatically and the request is retried.

## Next steps

- Read {ref}`How python-epo-ops-client works <how-it-works>` for the request
  lifecycle and error handling.
- Explore the {ref}`Python API <python-api>` for all service methods and models.
- Browse the {ref}`client method examples <api-examples>` for every OPS
  service.
- Enable caching with {ref}`Middlewares <middlewares>`.
- See the [OPS guide][] or the [Developer's Area][] for service details.

[developer's area]: https://developers.epo.org/ops-v3-2/apis
[ops guide]: https://link.epo.org/web/ops_v3.2_documentation_-_version_1.3.19_en.pdf
