(python-epo-ops-client)=

# EPO OPS Client

:::{div} sd-text-muted
Python client for EPO OPS, the European Patent Office's Open Patent Services API.
:::

python-epo-ops-client is an [Apache-2.0 licensed][apache license] Python client
library for accessing the [European Patent Office][epo]'s ("EPO") [Open Patent
Services][ops] ("OPS") v3.2 API. It formats OPS requests, handles token
authentication and renewal, throttles requests to respect OPS limits, and
offers optional caching through a composable middleware stack.

## What's inside

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} OPS request formatting
Build valid OPS URLs and payloads for `Docdb`, `Epodoc`, and `Original`
identifiers, and receive standard `requests.Response` objects.
:::

:::{grid-item-card} Authentication and quotas
Acquire and renew OPS access tokens automatically, and surface OPS quota limits
as specific `requests.HTTPError` subclasses.
:::

:::{grid-item-card} Throttling and caching
Respect OPS throttling windows with the built-in Throttler, and enable the
Dogpile cache middleware when repeated requests should be served locally.
:::
::::

## Features

`python-epo-ops-client` abstracts away the complexities of accessing EPO OPS:

- Format requests properly for OPS services and identifier models.
- Bubble up quota problems as proper HTTP errors.
- Handle token authentication and renewals automatically.
- Handle throttling properly with a one-minute rolling window.
- Add optional caching to minimize impact on the OPS servers.
- Return raw XML or JSON payloads as `requests.Response` objects for your own
  parser.

## Get started

::::{grid} 1 2 2 3
:gutter: 3

:::{grid-item-card} Quickstart
:link: quickstart
:link-type: ref
Create a client and retrieve bibliographic data, descriptions, and claims.
:::

:::{grid-item-card} Installation
:link: installation
:link-type: ref
Install the package from PyPI or from a development checkout.
:::

:::{grid-item-card} Python API
:link: python-api
:link-type: ref
Explore the `Client` methods, models, middleware options, and exceptions.
:::

:::{grid-item-card} Examples
:link: examples
:link-type: ref
See complete code examples for every OPS service method and response handling.
:::

:::{grid-item-card} OPS credentials
:link: ops-credentials
:link-type: ref
Register an OPS account and obtain a consumer key and secret.
:::
::::

## Explore the handbook

- {ref}`How python-epo-ops-client works <how-it-works>` follows a request from
  client method to OPS response.
- {ref}`Middleware <middleware>` explains the middleware contract, and the
  {ref}`Throttler <throttler>` and {ref}`Cache <cache>` features describe
  throttling and Dogpile caching.
- The {ref}`Python API <python-api>` reference lists OPS service methods and
  identifier models, and the [generated API reference](apidocs/index.rst)
  documents every module, class, and method.
- {ref}`Examples <examples>` include separate pages for published data,
  images, family, legal, number, register, and error handling.
- {ref}`Contributing <contributing>` covers development setup, checks, release
  steps, and the documentation build.
- The [changelog](changelog.md) and [contributors](contributors.md) pages track
  project history and contributors.

## License and acknowledgements

The project is licensed under the Apache License 2.0, see the [LICENSE] file
for details.

This project would not have been possible without the work by the authors and
contributors to the EPO OPS API documentation and the Python requests
ecosystem, turtles all the way down. Kudos.

```{toctree}
:caption: Handbook
:maxdepth: 1
:hidden:
start/index
concept/index
feature/index
example/index
apidocs/index
```

```{toctree}
:caption: Project
:maxdepth: 1
:hidden:
contribute/index
changelog
contributors
```

[apache license]: http://www.apache.org/licenses/LICENSE-2.0
[epo]: http://epo.org
[LICENSE]: https://github.com/ip-tools/python-epo-ops-client/blob/main/LICENSE
[ops]: https://www.epo.org/searching-for-patents/data/web-services/ops.html
