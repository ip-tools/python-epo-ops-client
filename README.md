<div align="center">

# python-epo-ops-client

<p>Python client for EPO OPS, the European Patent Office's Open Patent Services API.</p>

[![PyPI](https://img.shields.io/pypi/v/python-epo-ops-client)](https://pypi.org/project/python-epo-ops-client/)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/python-epo-ops-client)](https://pypi.org/project/python-epo-ops-client/)
[![GHA](https://github.com/ip-tools/python-epo-ops-client/actions/workflows/main.yml/badge.svg)](https://github.com/ip-tools/python-epo-ops-client/actions/workflows/main.yml)
[![Codecov](https://codecov.io/gh/ip-tools/python-epo-ops-client/branch/main/graph/badge.svg)](https://codecov.io/gh/ip-tools/python-epo-ops-client)
[![Documentation](https://readthedocs.org/projects/python-epo-ops-client/badge/?version=latest)](https://python-epo-ops-client.readthedocs.io/en/latest/?badge=latest)

</div>

## About

python-epo-ops-client is an [Apache2 licensed][apache license] client library
for accessing the [European Patent Office][epo]'s ("EPO") [Open Patent
Services][ops] ("OPS") v3.2 (based on [v1.3.16 of the reference guide][ops guide]).

It formats requests properly, bubbles up quota problems as HTTP errors, handles
token authentication and renewals automatically, throttles requests according
to OPS rules, and offers optional caching through middleware.

## Install

```shell
pip install python-epo-ops-client
```

For development, clone the repository and install the development,
documentation, and test extras as described in the
[contributing documentation].

## Synopsis

### Client

```python
import epo_ops

# Instantiate client.
client = epo_ops.Client(key="abc", secret="xyz")

# Retrieve bibliography data.
response = client.published_data(
    # publication, application, priority
    reference_type="publication",
    # docdb, epodoc
    input=epo_ops.models.Docdb("1000000", "EP", "A1"),
    # optional, defaults to biblio in case of published_data
    endpoint="biblio",
    # optional, list of constituents
    constituents=[],
)
```

Service methods return `requests.Response` objects. By default, non-success
responses raise `requests.HTTPError`, and OPS quota errors raise specific
subclasses from `epo_ops.exceptions`. `ThrottlingControlQuotaExceeded` means
OPS is temporarily overloaded, so back off and retry. Pass
`raise_for_status=False` to inspect status codes yourself. The quota and
throttling exceptions are still raised then, so catch them and read
`exc.response`.

### Middleware

Requests and responses pass through each middleware listed in
`client.middlewares`. Requests are processed in order and responses in reverse
order. Enable caching by placing the Dogpile middleware before the default
Throttler:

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

## Handbook

Please visit the [quickstart documentation], or explore the
[Python API reference], [concept pages], and [contributing documentation].

- [Installation](https://python-epo-ops-client.readthedocs.io/start/install.html)
- [OPS credentials](https://python-epo-ops-client.readthedocs.io/start/ops.html)
- [Quickstart](https://python-epo-ops-client.readthedocs.io/start/quickstart.html)
- [Python API](https://python-epo-ops-client.readthedocs.io/start/python-api.html)
- [How it works](https://python-epo-ops-client.readthedocs.io/concept/how-it-works.html)
- [Middleware](https://python-epo-ops-client.readthedocs.io/concept/middleware.html)
- [Throttler](https://python-epo-ops-client.readthedocs.io/feature/throttler/)
- [Cache](https://python-epo-ops-client.readthedocs.io/feature/cache/)
- [Examples](https://python-epo-ops-client.readthedocs.io/example/)
- [Changelog](https://python-epo-ops-client.readthedocs.io/changelog.html)

## Project

### Contribute

Contributions are very much welcome. Please visit the
[contributing documentation] to learn how to set up a development environment
on your workstation and submit patches, or create a [ticket][Issues] to report a
bug or propose a feature.

### License

The project is licensed under the Apache License 2.0, see the [LICENSE] file
for details.

### Acknowledgements

This project would not have been possible without the amazing work by the
authors and contributors to the EPO OPS API documentation and the Python
requests ecosystem, turtles all the way down. Kudos.

[apache license]: http://www.apache.org/licenses/LICENSE-2.0
[concept pages]: https://python-epo-ops-client.readthedocs.io/concept/
[contributing documentation]: https://python-epo-ops-client.readthedocs.io/contribute/
[epo]: http://epo.org
[Issues]: https://github.com/ip-tools/python-epo-ops-client/issues
[LICENSE]: https://github.com/ip-tools/python-epo-ops-client/blob/main/LICENSE
[ops guide]: https://link.epo.org/web/ops_v3.2_documentation_-_version_1.3.19_en.pdf
[ops]: https://www.epo.org/searching-for-patents/data/web-services/ops.html
[Python API reference]: https://python-epo-ops-client.readthedocs.io/start/python-api.html
[quickstart documentation]: https://python-epo-ops-client.readthedocs.io/start/quickstart.html
