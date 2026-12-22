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
another XML library. OPS wraps bibliographic data in the
`http://www.epo.org/exchange` namespace and its own elements in
`http://ops.epo.org`. This reads the English title from the response above:

```python
from xml.etree import ElementTree as ET

NS = {"ex": "http://www.epo.org/exchange", "ops": "http://ops.epo.org"}

root = ET.fromstring(response.content)
for title in root.iterfind(".//ex:bibliographic-data/ex:invention-title", NS):
    if title.get("lang") == "en":
        print(title.text)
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

### Citations

The bibliographic response contains backward citations: documents cited by the
requested publication. OPS has no dedicated forward citation endpoint. To find
forward citations, documents that cite a publication, search the citation CQL
index (`ct`) with `published_data_search`:

```python
forward_citations = client.published_data_search("ct=EP1000000")
```

By default, `published_data_search` returns `range_begin=1` through
`range_end=25`, so this call returns at most 25 citing documents. See
[Published data search](#published-data-search) for range parameters.

Use the `ex` or `op` CQL indexes for citations made during examination or
opposition. See the [OPS reference guide][ops-guide] for the CQL index
catalogue.

[ops-guide]: https://link.epo.org/web/web-services/ops/en-ops-v3.2-documentation-version-1.3.21.pdf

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
`"fulltext"`, and `"images"`. The `fulltext` endpoint is an inquiry that reports
which claims and descriptions are available; use `"description"` or `"claims"`
to retrieve the text:

```python
fulltext_inquiry = client.published_data(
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

Image retrieval uses two steps. First request the `images` endpoint. Each
`ops:document-instance` element in the response describes one image set, such
as `FullDocument` or `Drawing`. Its `link` attribute holds the image path, and
its `ops:document-format` children list the formats OPS offers for it. Then
call `client.image` with that path and one of those formats:

```python
from xml.etree import ElementTree as ET

NS = {"ops": "http://ops.epo.org"}

inquiry = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="images",
)

root = ET.fromstring(inquiry.content)
for instance in root.iterfind(".//ops:document-instance", NS):
    formats = [
        fmt.text
        for fmt in instance.iterfind(
            "ops:document-format-options/ops:document-format", NS
        )
    ]
    print(instance.get("desc"), instance.get("number-of-pages"), formats)

full_document = root.find(".//ops:document-instance[@desc='FullDocument']", NS)
image = client.image(
    path=full_document.get("link"),
    range=1,
    document_format="application/tiff",
)

with open("page-1.tiff", "wb") as image_file:
    image_file.write(image.content)
```

Pass `document_format="application/pdf"` when `formats` lists
`application/pdf` for that image set.

### Download a full PDF

OPS returns one page per image request, including when the requested format is
PDF. To download a complete publication as a single PDF, iterate over the
`number-of-pages` attribute of the `FullDocument` image set and merge the
single-page PDFs. The following example uses [pypdf][], which is not a dependency
of python-epo-ops-client:

```python
from io import BytesIO
from xml.etree import ElementTree as ET

from pypdf import PdfReader, PdfWriter

NS = {"ops": "http://ops.epo.org"}

inquiry = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="images",
)

root = ET.fromstring(inquiry.content)
full_document = root.find(".//ops:document-instance[@desc='FullDocument']", NS)
formats = [
    fmt.text
    for fmt in full_document.iterfind(
        "ops:document-format-options/ops:document-format", NS
    )
]
if "application/pdf" not in formats:
    raise RuntimeError("OPS does not offer this document as PDF pages")

writer = PdfWriter()
for page in range(1, int(full_document.get("number-of-pages")) + 1):
    pdf_page = client.image(
        path=full_document.get("link"),
        range=page,
        document_format="application/pdf",
    )
    writer.append(PdfReader(BytesIO(pdf_page.content)))

with open("document.pdf", "wb") as pdf_file:
    writer.write(pdf_file)
```

If OPS offers only TIFF pages for a document, download those pages and convert
them to PDF with an image conversion tool.

[pypdf]: https://pypdf.readthedocs.io/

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

List the publication numbers of the family members:

```python
from xml.etree import ElementTree as ET

NS = {"ex": "http://www.epo.org/exchange", "ops": "http://ops.epo.org"}

root = ET.fromstring(family.content)
for member in root.iterfind(".//ops:family-member", NS):
    doc_id = member.find(
        "ex:publication-reference/ex:document-id[@document-id-type='docdb']", NS
    )
    print(
        doc_id.findtext("ex:country", namespaces=NS),
        doc_id.findtext("ex:doc-number", namespaces=NS),
        doc_id.findtext("ex:kind", namespaces=NS),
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
to_docdb = client.number(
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
