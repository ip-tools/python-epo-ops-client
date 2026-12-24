(example-legal)=

# Legal

:::{div} sd-text-muted
Retrieve legal status information for a document.
:::

The examples on this page use the `client` and `Docdb` imports from the
{ref}`Examples overview <examples>`.

```python
legal = client.legal(
    reference_type="publication",
    input=Docdb("1000000", "EP", "A1"),
)
```
