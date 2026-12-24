(example-images)=

# Images

:::{div} sd-text-muted
Fetch patent document images and download complete publications as PDF.
:::

```python
import epo_ops
from epo_ops.models import Docdb

client = epo_ops.Client(key="abc", secret="xyz")
```

## Retrieve image pages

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

## Download a full PDF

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
