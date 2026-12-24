(example-register)=

# Register

:::{div} sd-text-muted
Retrieve and search European Patent Register entries.
:::

Retrieve European Patent Register data for an `Epodoc` identifier:

```python
import epo_ops
from epo_ops.models import Epodoc

client = epo_ops.Client(key="abc", secret="xyz")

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
