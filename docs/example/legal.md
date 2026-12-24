(example-legal)=

# Legal

:::{div} sd-text-muted
Retrieve legal status information for a document.
:::

```python
import epo_ops
from epo_ops.models import Docdb

client = epo_ops.Client(key="abc", secret="xyz")

legal = client.legal(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
)
```
