# Change Log

## In progress

- Added sanity checks so invalid requests fail with descriptive exceptions
  before being sent to OPS. This covers reference types, input formats,
  endpoints, constituents, search ranges, CQL queries, and image requests.
  In particular, `Original` input is now rejected outside the number service
  (see [#84](https://github.com/ip-tools/python-epo-ops-client/issues/84)),
  and endpoint names such as `description` are rejected as constituents
  with a hint to use the `endpoint` argument instead (see
  [discussion #56](https://github.com/ip-tools/python-epo-ops-client/discussions/56)).
- **Breaking changes:** the client used to send the following calls to OPS.
  They now raise `epo_ops.exceptions.InvalidInput`, or one of its subclasses,
  before any request is made:
  - `Original` input to `family()`, `legal()`, `published_data()`, and
    `register()`.
  - `Docdb` input to `register()`, which accepts only `Epodoc`.
  - A list of documents passed to `family()`, `legal()`, `number()`, or
    `register()`. Only `published_data()` accepts bulk input.
  - A multiple-document `Docdb` passed to `family()`, `legal()`, or
    `number()`, because these services accept only one document per request.
    A `Docdb` built from a one-item list is still accepted.
  - Bulk `published_data()` input that mixes document formats, or that holds
    more than 100 documents.
  - Numeric strings as search range bounds or image page numbers, such as
    `published_data_search(cql, "1", "25")`. Pass integers instead.
  - Reference types, endpoints, and constituents outside the documented
    lists, and constituents on a `published_data()` endpoint other than
    `biblio` or `equivalents`. The `full cycle` constituent spelling, previously
    listed in the `published_data()` docstring, is rejected; use `full-cycle`.
- Search ranges and image page numbers accept integer-compatible types.
- Added the `epo_ops.exceptions.InvalidInput` base class, a `ValueError`
  subclass. `InvalidDate`, `MissingRequiredValue`, and
  `InvalidNumberConversion` now inherit from it, as do the new
  `InvalidReferenceType`, `InvalidEndpoint`, `InvalidConstituent`, and
  `InvalidRange`. Catch `InvalidInput` to handle every request validation
  error. Existing `except ValueError` code keeps working.
- `published_data(endpoint=None)` now requests the `biblio` endpoint. Before,
  the `None` was dropped and the URL had no endpoint segment.

## 4.5.0 (2026-12-22)

- Added `ThrottlingControlQuotaExceeded`, raised when OPS rejects a request
  with `X-Rejection-Reason: ThrottlingControlQuota`. It subclasses
  `requests.HTTPError`, so existing `except HTTPError` code keeps working. See
  [#212](https://github.com/ip-tools/python-epo-ops-client/issues/212).

- Added a Sphinx documentation site on Read the Docs, linked as the
  Documentation project URL.

## 4.4.0 (2026-12-15)

- Fixed the Dogpile cache middleware: the cache key now includes query
  parameters and the `Accept` header, so different image pages and formats are
  no longer served from the same cache entry. Cached 4xx responses are served
  from the cache again, which regressed after
  [#24](https://github.com/ip-tools/python-epo-ops-client/issues/24). This
  applies to every code in `http_status_codes`, so do not configure 400 or 403.
  Thanks, @dbolser.

## 4.3.0 (2026-12-09)

- Added support for multiple documents to the `Docdb` model. See
  [#29](https://github.com/ip-tools/python-epo-ops-client/issues/29) for more
  info. Thanks, @sv9388.

## 4.2.4 (2026-12-07)

- Permitted installation of `python-dateutil` up to 4.*

## 4.2.3 (2026-10-19)

- Verified support for Python 3.15

## 4.2.2 (2026-05-17)

- Verify support for Python 3.14
- Made `raise_for_status` configurable. Thanks, @ofipify.

## 4.2.1 (2025-09-09)

- Made network timeout configurable. Thanks, @ofipify.

## 4.2.0 (2025-07-26)

- Added support for the "legal" service endpoint, providing legal status
  information for patents as documented in chapter 3.5 of the OPS v3.2
  documentation. Thanks, @MartiONE.

## 4.1.0 (2024-01-25)

- Configure HTTP client to use a network timeout of 10 seconds
- Verify support for Python 3.10, 3.11, and 3.12
- Project: Use `versioningit` for versioning
- Tests: Remove dependency on Apiary Mock Server API

## 4.0.0 (2021-09-19)

- Upgrade dependencies
- Drop support for Python 2.7 and Python 3.5
- Add support for Python 3.9

## 3.1.3 (2020-09-23)

- Upgrade dependencies

## 3.1.2 (2020-07-04)

- Upgrade dependencies

## 3.1.1 (2019-10-28)

- GET instead of POST for family services, thanks to [amotl][]. See
  [#33](https://github.com/ip-tools/python-epo-ops-client/issues/33) for more
  info.

## 3.1.0 (2019-10-27)

- Add support for bulk retrieval, thanks to [mmath][]

## 3.0.0 (2019-10-27)

- Drop support for PyPy, Python 3.4 (probably still works)
- Add support for Python 3.7, 3.8
- Invalid and expired tokens are now treated the same, since OPS doesn't
  distinguish between the two use cases.

## 2.3.2 (2018-01-15)

- Bug fix: Cache 4xx results as well, thanks to [amotl][]

## 2.3.1 (2017-11-10)

- Bug fix: explicitly declare content-type during request

## 2.3.0 (2017-10-22)

- Drop support for Python 2.6
- Officially support Python 3.6
- Update to latest dependencies
- Add image retrieval service, thanks to [rfaga][]

## 2.2.0 (2017-03-30)

- EPO OPS v3.2 compatibility, thanks to [eltermann][]

## 2.1.0 (2016-02-21)

- Add number service, thanks to [eltermann][]

## 2.0.0 (2015-12-11)

- Dropping support for Python 3.3 (although it probably still works).
- Update to latest dependencies, no new features.

## 1.0.0 (2015-09-20)

- Allow no middleware to be specified
- Minor tweaks to development infrastructure, no new features.
- This has been working for a while now, let's call it 1.0!

## 0.1.9 (2015-07-21)

- No new features, just updating third party dependencies

## 0.1.8 (2015-01-24)

- No new features, just updating third party dependencies

## 0.1.7 (2015-01-24)

- Created default Dogpile DBM path if it doesn't exist

## 0.1.6 (2014-12-12)

- Fixed bug with how service URL is constructed

## 0.1.5 (2014-10-17)

- Added support for register retrieval and search

## 0.1.4 (2014-10-10)

- Verified PyPy3 support
- Updated various dependency pacakges

## 0.1.3 (2014-05-21)

- Python 3.4 compatibility
- Updated `requests` dependency to 2.3.0

## 0.1.2 (2014-03-04)

- Python 2.6 and 3.3 compatibility

## 0.1.1 (2014-03-01)

- Allow configuration of which HTTP responses (based on status code) to cache

## 0.1.0 (2014-02-20)

- Introduced dogpile.cache for caching http200 resopnses
- Introduced the concept of middleware

## 0.0.1 (2014-01-21)

- Initial release

[amotl]: https://github.com/amotl
[eltermann]: https://github.com/eltermann
[mmath]: https://github.com/mmath
[rfaga]: https://github.com/rfaga
