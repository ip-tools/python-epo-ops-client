(example-number)=

# Number

:::{div} sd-text-muted
Convert patent numbers between original, Docdb, and Epodoc formats.
:::

The examples on this page use the `client` and `Original` imports from the
{ref}`Examples overview <examples>`.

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
