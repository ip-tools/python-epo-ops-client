(api-examples)=

# Client method examples

This page shows examples for every OPS service exposed by `epo_ops.Client`.
Each method returns a `requests.Response`. Response content depends on the
service: most methods return raw OPS XML or JSON, while `client.image` returns
image data such as TIFF or PDF. The examples assume you have an OPS consumer key
and secret.

```python
import epo_ops
from epo_ops.models import Docdb, Epodoc, Original

client = epo_ops.Client(key="abc", secret="xyz")
```

## Inspect a response

Service methods return a standard `requests.Response`:

```python
response = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
)

print(response.status_code)
print(response.headers.get("Content-Type"))
print(response.headers.get("X-API"))  # ops-v3.2
print(response.headers.get("X-Throttling-Control"))
print(response.text)
```

The client does not parse OPS payloads. Parse XML with the standard library or
another XML library:

```python
from xml.etree import ElementTree as ET

root = ET.fromstring(response.content)
```

To request JSON where the OPS endpoint supports it, set `accept_type` when
constructing the client and use `response.json()`:

```python
json_client = epo_ops.Client(key="abc", secret="xyz", accept_type="json")
response = json_client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
)
data = response.json()
```

## Published data

### Bibliography

```python
response = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="biblio",
    constituents=[],
)
```

### Description and claims

Use `endpoint` rather than `constituents` to retrieve the document description
or claims. The response contains the corresponding document section:

```python
description = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="description",
)

claims = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="claims",
)
```

Other `published_data` endpoints include `"abstract"`, `"equivalents"`,
`"fulltext"`, and `"images"`:

```python
fulltext = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="fulltext",
)
```

### Bulk published data

Pass multiple documents to `Docdb` or pass a list of `Epodoc` models:

```python
bulk = client.published_data(
    reference_type="publication",
    input=Docdb(
        [
            ("1000000", "EP", "A1"),
            ("1000001", "EP", "A1"),
        ]
    ),
)

epodoc_bulk = client.published_data(
    reference_type="publication",
    input=[Epodoc("EP1000000"), Epodoc("EP1000001")],
)
```

The other document services (`family`, `legal`, `number`, and `register`)
accept only a single document.

### Images

Image retrieval uses two steps. First request the `images` endpoint and read
the image path from the response. Then call `client.image` with that path:

```python
inquiry = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="images",
)

# Use the @path value returned in the images inquiry response.
image_path = "published-data/images/EP/1000000/A1/fullimage"
image = client.image(
    path=image_path,
    range=1,
    document_format="application/tiff",
)

with open("page-1.tiff", "wb") as image_file:
    image_file.write(image.content)
```

Pass `document_format="application/pdf"` when the OPS response offers PDF
images.

### Published data search

Search with OPS common query language (CQL). `range_begin` and `range_end`
control the result window:

```python
results = client.published_data_search("applicant=IBM")

paged_results = client.published_data_search(
    "applicant=IBM",
    range_begin=5,
    range_end=6,
    constituents=["biblio"],
)
```

## Family service

Retrieve the extended patent family (INPADOC family) for a document:

```python
family = client.family(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
)

family_with_data = client.family(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    constituents=["biblio", "legal"],
)
```

Passing `endpoint` to `family` is deprecated and emits a `DeprecationWarning`.

## Legal service

Retrieve legal status information for a document:

```python
legal = client.legal(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
)
```

## Number service

Convert a patent number between original, Docdb, and Epodoc formats. Include
the date of publication when possible because number formatting can vary by
date:

```python
from_docdb = client.number(
    reference_type="application",
    input=Original("2006-147056", country_code="JP", kind_code="A"),
    output_format="docdb",
)

to_epodoc = client.number(
    reference_type="application",
    input=Original("08/921,321", "US", "A", "19970829"),
    output_format="epodoc",
)
```

Conversions follow OPS rules: `Original` converts to `Docdb` or `Epodoc`,
`Docdb` converts to `Original` or `Epodoc`, and `Epodoc` converts to `Original`.
Unsupported conversions raise
`epo_ops.exceptions.InvalidNumberConversion`.

## Register service

Retrieve European Patent Register data for an `Epodoc` identifier:

```python
register = client.register(
    reference_type="publication",
    input=Epodoc("EP1000000"),
    constituents=["biblio", "events"],
)
```

`register` supports only `Epodoc` input. When `constituents` is omitted it
defaults to `["biblio"]`.

Search the register with CQL:

```python
register_results = client.register_search("applicant=IBM")

register_page = client.register_search(
    "applicant=IBM",
    range_begin=5,
    range_end=6,
)
```

## Handle errors and quotas

By default, non-success responses raise `requests.HTTPError`. OPS quota errors
raise dedicated subclasses from `epo_ops.exceptions`:

```python
from requests.exceptions import HTTPError

from epo_ops.exceptions import (
    IndividualQuotaPerHourExceeded,
    RegisteredQuotaPerWeekExceeded,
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
except HTTPError as exc:
    print(f"OPS request failed: {exc}")
```

Disable automatic status checks when you want to inspect responses yourself.
Quota-related 403 responses still raise `IndividualQuotaPerHourExceeded` or
`RegisteredQuotaPerWeekExceeded` even with `raise_for_status=False`, so catch
those exceptions separately if OPS quota limits may be reached:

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
