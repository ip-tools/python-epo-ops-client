(example-response)=

# Response inspection

:::{div} sd-text-muted
Inspect response headers, parse XML payloads, and request JSON responses.
:::

Service methods return a standard `requests.Response`:

```python
import epo_ops
from epo_ops.models import Docdb

client = epo_ops.Client(key="abc", secret="xyz")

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
