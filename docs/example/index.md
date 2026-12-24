(examples)=

# Examples

:::{div} sd-text-muted
Complete code samples for every OPS service and common workflows.
:::

These pages show examples for every OPS service exposed by `epo_ops.Client`.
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

## Browse by topic

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} Published data
:link: example-published-data
:link-type: ref
Retrieve bibliographic data, descriptions, claims, citations, and search
results.
:::

:::{grid-item-card} Images
:link: example-images
:link-type: ref
Fetch patent document images and download complete publications as PDF.
:::

:::{grid-item-card} Family
:link: example-family
:link-type: ref
Retrieve extended patent family members for a document.
:::

:::{grid-item-card} Legal
:link: example-legal
:link-type: ref
Retrieve legal status information for a document.
:::

:::{grid-item-card} Number
:link: example-number
:link-type: ref
Convert patent numbers between original, Docdb, and Epodoc formats.
:::

:::{grid-item-card} Register
:link: example-register
:link-type: ref
Retrieve and search European Patent Register entries.
:::

:::{grid-item-card} Errors
:link: example-errors
:link-type: ref
Handle HTTP failures, OPS quota limits, and throttling rejections.
:::
::::

```{toctree}
:maxdepth: 1
:hidden:
published-data
images
family
legal
number
register
errors
```
