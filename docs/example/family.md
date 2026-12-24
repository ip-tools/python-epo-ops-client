(example-family)=

# Family

:::{div} sd-text-muted
Retrieve extended patent family members for a document.
:::

```python
import epo_ops
from epo_ops.models import Docdb

client = epo_ops.Client(key="abc", secret="xyz")
```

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
