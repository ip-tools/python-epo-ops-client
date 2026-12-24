(python-api)=

# Python API

The `epo_ops.Client` class is the main entry point. It formats OPS requests,
manages access tokens, and passes requests and responses through a middleware
chain.

```python
import epo_ops

client = epo_ops.Client(key="abc", secret="xyz")
response = client.published_data(
    reference_type="publication",
    input=epo_ops.models.Docdb("1000000", "EP", "A1"),
)
```

## Constructing a client

`epo_ops.Client` accepts these arguments:

| Argument | Default | Description |
|:---------|:--------|:------------|
| `key` | required | OPS consumer key. |
| `secret` | required | OPS consumer secret. |
| `accept_type` | `"xml"` | Response media type; the client sends `application/<accept_type>`. |
| `middlewares` | `None` | List of middleware instances. Defaults to `[Throttler()]`. |
| `timeout` | `10.0` | Network timeout in seconds for auth and service requests. |
| `raise_for_status` | `True` | Raise `requests.HTTPError` for non-success responses. |

## Service methods

| Client method | API end point | throttle |
|:--------------|:--------------|:---------|
| `family(reference_type, input, endpoint=None, constituents=None)` | family | inpadoc |
| `image(path, range=1, document_format='application/tiff')` | published-data/images | images |
| `legal(reference_type, input)` | legal | inpadoc |
| `number(reference_type, input, output_format)` | number-service | other |
| `published_data(reference_type, input, endpoint='biblio', constituents=None)` | published-data | retrieval |
| `published_data_search(cql, range_begin=1, range_end=25, constituents=None)` | published-data/search | search |
| `register(reference_type, input, constituents=None)` | register | other |
| `register_search(cql, range_begin=1, range_end=25)` | register/search | other |

`reference_type` accepts `"publication"`, `"application"`, or `"priority"` where
the OPS service supports it. `published_data` endpoints include `"biblio"`,
`"equivalents"`, `"full-cycle"`, `"abstract"`, `"claims"`, `"description"`,
`"fulltext"`, and `"images"`.

The client enforces these limits before it sends a request:

- `published_data_search` and `register_search` accept a range of at most 100
  results per request, such as `range_begin=101, range_end=200`.
- `published_data` accepts at most 100 documents per bulk request, all in one
  format. The other document services accept only a single document.

Image retrieval uses a two-step process. First request the entry with
`published_data(..., endpoint="images")` to obtain the image path, then call
`client.image(path=...)` with that path. Fulltext retrieval also uses two steps.
First request `published_data(..., endpoint="fulltext")` to discover which
claims and descriptions are available, then request `endpoint="description"` or
`endpoint="claims"` to retrieve the text.

## Identifier models

Document identifiers are represented by models in `epo_ops.models`:

- `Docdb(number, country_code=None, kind_code=None, date=None)` formats DOCDB
  identifiers. It also accepts an iterable of documents or tuples for bulk
  requests.
- `Epodoc(number, kind_code=None, date=None)` formats Epodoc identifiers.
- `Original(number, country_code=None, kind_code=None, date=None)` formats
  original patent numbers for the number service.

Dates use the `YYYYMMDD` format when provided. Invalid dates raise
`epo_ops.exceptions.InvalidDate`, and missing required values raise
`epo_ops.exceptions.MissingRequiredValue`.

## Responses and errors

Invalid arguments are rejected before a request is sent. For example, passing
an `Original` document to a service other than `number()` raises
`epo_ops.exceptions.InvalidInput`, while passing an endpoint name such as
`"description"` in `constituents` raises
`epo_ops.exceptions.InvalidConstituent` with a hint to use the `endpoint`
argument instead. The accepted endpoints and constituents mirror the OPS v3.2
documentation; new OPS values require a library update.

Service methods return `requests.Response` objects. When `raise_for_status` is
enabled, the client raises `requests.HTTPError` for non-success responses.
OPS quota responses raise specific subclasses from `epo_ops.exceptions`:

- `IndividualQuotaPerHourExceeded`
- `RegisteredQuotaPerWeekExceeded`
- `ThrottlingControlQuotaExceeded`, a temporary rejection while OPS is
  overloaded. Back off and retry.

The client automatically renews an expired access token and retries the
request. The number service raises
`epo_ops.exceptions.InvalidNumberConversion` for unsupported format
conversions.

## Middleware configuration

Pass middleware instances to the client to enable caching or customize request
handling. Requests pass through middlewares in order and responses pass through
them in reverse order:

```python
import epo_ops

middlewares = [
    epo_ops.middlewares.Dogpile(),
    epo_ops.middlewares.Throttler(),
]
client = epo_ops.Client(
    key="key",
    secret="secret",
    middlewares=middlewares,
)
```

See {ref}`Middlewares <middlewares>` for the caching, throttling, and custom
middleware contract. For complete code samples covering every service method,
see {ref}`Client method examples <api-examples>`. The [generated API
reference](../apidocs/index.rst) documents every module, class, and method.
