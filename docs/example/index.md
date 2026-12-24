(examples)=

# Examples

:::{div} sd-text-muted
Complete code samples for every OPS service and common workflows.
:::

These pages show examples for every OPS service exposed by `epo_ops.Client`.
Each method returns a `requests.Response`. Response content depends on the
service: most methods return raw OPS XML or JSON, while `client.image` returns
image data such as TIFF or PDF. Each page is self-contained and includes the
imports and client setup it needs.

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
::::

## Common tasks

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} Error handling
:link: example-errors
:link-type: ref
Handle HTTP failures, OPS quota limits, and throttling rejections.
:::

:::{grid-item-card} Response inspection
:link: example-response
:link-type: ref
Inspect response headers, parse XML payloads, and request JSON responses.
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
response
```
