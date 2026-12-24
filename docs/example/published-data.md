(example-published-data)=

# Published data

:::{div} sd-text-muted
Retrieve bibliographic data, descriptions, claims, citations, and search results.
:::

```python
import epo_ops
from epo_ops.models import Docdb, Epodoc

client = epo_ops.Client(key="abc", secret="xyz")
```

## Bibliography

```python
response = client.published_data(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
    endpoint="biblio",
    constituents=[],
)
```

## Citations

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

## Description and claims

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

See {ref}`Images <example-images>` for the `"images"` endpoint and
`client.image`.

## Bulk published data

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

## Published data search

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
