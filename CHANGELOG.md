# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Added sanity checks so invalid requests fail with descriptive exceptions
  before being sent to OPS. This covers reference types, input formats,
  endpoints, constituents, search ranges, CQL queries, and image requests.
  In particular, `Original` input is now rejected outside the number service
  (see [#84](https://github.com/ip-tools/python-epo-ops-client/issues/84)),
  and endpoint names such as `description` are rejected as constituents
  with a hint to use the `endpoint` argument instead (see
  [discussion #56](https://github.com/ip-tools/python-epo-ops-client/discussions/56)).
  This can be a potentially breaking change that needs adjustments in
  consumers of this package; see
  [PatZilla pull request #302](https://github.com/ip-tools/patzilla/pull/302)
  for an example.
- Added the `epo_ops.exceptions.InvalidInput` base class, a `ValueError`
  subclass. `InvalidDate`, `MissingRequiredValue`, and
  `InvalidNumberConversion` now inherit from it, as do the new
  `InvalidReferenceType`, `InvalidEndpoint`, `InvalidConstituent`, and
  `InvalidRange`. Catch `InvalidInput` to handle every request validation
  error. Existing `except ValueError` code keeps working.
- Accepted integer-compatible types for search ranges and image page numbers.
- Added auto-generated API reference documentation using `sphinx-autodoc2`,
  backed by concise docstrings for the public API.
- Added the `sphinx-llm` Sphinx addon to publish Markdown versions of pages
  and `llms.txt` and `llms-full.txt` indexes for LLM consumption.
- Documented forward citation searches, multi-page PDF downloads, and custom
  throttle and Dogpile cache paths. See
  [#149](https://github.com/ip-tools/python-epo-ops-client/discussions/149),
  [#110](https://github.com/ip-tools/python-epo-ops-client/discussions/110),
  and [#57](https://github.com/ip-tools/python-epo-ops-client/discussions/57).
- Added the European Ring logo as the documentation sidebar icon, OpenGraph
  preview banner, and favicon. See
  [#239](https://github.com/ip-tools/python-epo-ops-client/issues/239).

### Changed

- **Breaking changes:** rejected the following calls before any request is
  made. They now raise `epo_ops.exceptions.InvalidInput`, or one of its
  subclasses. The client used to send them to OPS, except where noted:
  - `Original` input to `family()`, `legal()`, `published_data()`, and
    `register()`.
  - `Docdb` input to `register()`, which accepts only `Epodoc`.
  - A list of documents passed to `family()`, `legal()`, `number()`, or
    `register()`. Only `published_data()` accepts bulk input. Before, only
    `legal()` and `register()` sent the list; `family()` raised
    `AttributeError` and `number()` raised `KeyError`.
  - A multiple-document `Docdb` passed to `family()`, `legal()`, or
    `number()`, because these services accept only one document per request.
    A `Docdb` built from a one-item list is still accepted.
  - Bulk `published_data()` input that mixes document formats, or that holds
    more than 100 documents.
  - Numeric strings as search range bounds or image page numbers, such as
    `published_data_search(cql, "1", "25")`. Pass integers instead.
  - Search ranges that start below 1, end before they start, hold more than 100
    results, or use other non-integer bounds such as `1.0`.
  - Image page numbers that are below 1, `None`, or another non-integer, and
    empty image paths.
  - Empty, blank, `None`, or `bytes` CQL queries.
  - `constituents` that are not a list or tuple, such as a set, a generator, or
    an empty string.
  - Reference types, endpoints, and constituents outside the documented
    lists, and constituents on a `published_data()` endpoint other than
    `biblio` or `equivalents`. The `full cycle` constituent spelling, previously
    listed in the `published_data()` docstring, is rejected; use `full-cycle`.
- Changed `published_data(endpoint=None)` to request the `biblio` endpoint.
  Before, the `None` was dropped and the URL had no endpoint segment.
- **Possible breaking changes:** used `platformdirs` for the default `SQLite`
  throttle storage and `Dogpile` cache paths, and a `portalocker`-based file
  lock for the `Dogpile` DBM backend, so the default client works on Windows.

  Existing files under `/var/tmp/python-epo-ops-client/` are no longer read by
  default; pass `db_path=` to `SQLite` for
  `/var/tmp/python-epo-ops-client/throttle_history.db`, or a `Dogpile` region
  configured with `/var/tmp/python-epo-ops-client/cache.dbm`, to keep the old
  location. The defaults require a writable home directory, such as for
  service accounts and containers; pass `db_path=` to `SQLite` or `region=` to
  `Dogpile` to use another location. See
  [#57](https://github.com/ip-tools/python-epo-ops-client/discussions/57) and
  [#226](https://github.com/ip-tools/python-epo-ops-client/issues/226).
- Raised the minimum supported `dogpile.cache` version to 1.1 so cache regions
  expose their serializer setting.
- Permitted `portalocker` 3 and 4. On Windows, the package now requests the
  `win32` extra, which the `Dogpile` file lock needs since `portalocker` 4. See
  [#256](https://github.com/ip-tools/python-epo-ops-client/issues/256).

### Fixed

- Fixed the retry after an expired access token. It dropped the search range
  and the image format, and sent `family` requests as POST instead of GET.
  The client now retries once, instead of without a limit.
- Fixed the Throttler: the SQLite storage keeps a black-status record until
  its `Retry-After` interval ends, instead of pruning it after one minute, so
  later requests and processes wait out OPS blocks longer than one minute.
  Before a wait longer than 60 seconds, it logs a warning. Thanks, @dbolser.
- Fixed the Dogpile cache middleware: cached responses no longer carry the
  `Authorization` header with the OPS access token, and the cache key includes
  the HTTP method. Delete cache files written by earlier versions to drop
  stored tokens; see the
  [middleware documentation](https://python-epo-ops-client.readthedocs.io/concept/middlewares.html#dogpile-cache)
  for default cache paths. Thanks, @dbolser.
- Fixed a `DeprecationWarning` on Python 3.12 and later when the `SQLite`
  throttle storage saves a timestamp. Existing databases stay readable. See
  [#253](https://github.com/ip-tools/python-epo-ops-client/issues/253).

## [4.5.0] - 2026-12-22

### Added

- Added `ThrottlingControlQuotaExceeded`, raised when OPS rejects a request
  with `X-Rejection-Reason: ThrottlingControlQuota`. It subclasses
  `requests.HTTPError`, so existing `except HTTPError` code keeps working. See
  [#212](https://github.com/ip-tools/python-epo-ops-client/issues/212).
- Added a Sphinx documentation site on Read the Docs, linked as the
  Documentation project URL.

## [4.4.0] - 2026-12-15

### Fixed

- Fixed the Dogpile cache middleware: the cache key now includes query
  parameters and the `Accept` header, so different image pages and formats are
  no longer served from the same cache entry. Cached 4xx responses are served
  from the cache again, which regressed after
  [#24](https://github.com/ip-tools/python-epo-ops-client/issues/24). This
  applies to every code in `http_status_codes`, so do not configure 400 or 403.
  Thanks, @dbolser.

## [4.3.0] - 2026-12-09

### Added

- Added support for multiple documents to the `Docdb` model. See
  [#29](https://github.com/ip-tools/python-epo-ops-client/issues/29) for more
  info. Thanks, @sv9388.

## [4.2.4] - 2026-12-07

### Changed

- Permitted installation of `python-dateutil` up to 4.*

## [4.2.3] - 2026-10-19

### Added

- Verified support for Python 3.15

## [4.2.2] - 2026-05-17

### Added

- Verify support for Python 3.14
- Made `raise_for_status` configurable. Thanks, @ofipify.

## [4.2.1] - 2025-09-09

### Added

- Made network timeout configurable. Thanks, @ofipify.

## [4.2.0] - 2025-07-26

### Added

- Added support for the "legal" service endpoint, providing legal status
  information for patents as documented in chapter 3.5 of the OPS v3.2
  documentation. Thanks, @MartiONE.

## [4.1.0] - 2024-01-25

### Added

- Verify support for Python 3.10, 3.11, and 3.12

### Changed

- Configure HTTP client to use a network timeout of 10 seconds
- Project: Use `versioningit` for versioning

### Removed

- Tests: Remove dependency on Apiary Mock Server API

## [4.0.0] - 2021-09-19

### Added

- Add support for Python 3.9

### Changed

- Upgrade dependencies

### Removed

- Drop support for Python 2.7 and Python 3.5

## [3.1.3] - 2020-09-23

### Changed

- Upgrade dependencies

## [3.1.2] - 2020-07-04

### Changed

- Upgrade dependencies

## [3.1.1] - 2019-10-28

### Fixed

- GET instead of POST for family services, thanks to [amotl][]. See
  [#33](https://github.com/ip-tools/python-epo-ops-client/issues/33) for more
  info.

## [3.1.0] - 2019-10-27

### Added

- Add support for bulk retrieval, thanks to [mmath][]

## [3.0.0] - 2019-10-27

### Added

- Add support for Python 3.7, 3.8

### Changed

- Invalid and expired tokens are now treated the same, since OPS doesn't
  distinguish between the two use cases.

### Removed

- Drop support for PyPy, Python 3.4 (probably still works)

## [2.3.2] - 2018-01-15

### Fixed

- Bug fix: Cache 4xx results as well, thanks to [amotl][]

## [2.3.1] - 2017-11-10

### Fixed

- Bug fix: explicitly declare content-type during request

## [2.3.0] - 2017-10-22

### Added

- Officially support Python 3.6
- Add image retrieval service, thanks to [rfaga][]

### Changed

- Update to latest dependencies

### Removed

- Drop support for Python 2.6

## [2.2.0] - 2017-03-30

### Changed

- EPO OPS v3.2 compatibility, thanks to [eltermann][]

## [2.1.0] - 2016-02-21

### Added

- Add number service, thanks to [eltermann][]

## [2.0.0] - 2015-12-11

### Changed

- Update to latest dependencies, no new features.

### Removed

- Dropping support for Python 3.3 (although it probably still works).

## [1.0.0] - 2015-09-20

### Added

- Allow no middleware to be specified

### Changed

- Minor tweaks to development infrastructure, no new features.
- This has been working for a while now, let's call it 1.0!

## [0.1.9] - 2015-07-21

### Changed

- No new features, just updating third party dependencies

## [0.1.8] - 2015-01-24

### Changed

- No new features, just updating third party dependencies

## [0.1.7] - 2015-01-24

### Fixed

- Created default Dogpile DBM path if it doesn't exist

## [0.1.6] - 2014-12-12

### Fixed

- Fixed bug with how service URL is constructed

## [0.1.5] - 2014-10-17

### Added

- Added support for register retrieval and search

## [0.1.4] - 2014-10-10

### Added

- Verified PyPy3 support

### Changed

- Updated various dependency pacakges

## [0.1.3] - 2014-05-21

### Added

- Python 3.4 compatibility

### Changed

- Updated `requests` dependency to 2.3.0

## [0.1.2] - 2014-03-04

### Added

- Python 2.6 and 3.3 compatibility

## [0.1.1] - 2014-03-01

### Added

- Allow configuration of which HTTP responses (based on status code) to cache

## [0.1.0] - 2014-02-20

### Added

- Introduced dogpile.cache for caching http200 resopnses
- Introduced the concept of middleware

## [0.0.1] - 2014-01-21

### Added

- Initial release

[amotl]: https://github.com/amotl
[eltermann]: https://github.com/eltermann
[mmath]: https://github.com/mmath
[rfaga]: https://github.com/rfaga

[Unreleased]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.5.0...HEAD
[4.5.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.4.0...v4.5.0
[4.4.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.3.0...v4.4.0
[4.3.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.2.4...v4.3.0
[4.2.4]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.2.3...v4.2.4
[4.2.3]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.2.2...v4.2.3
[4.2.2]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.2.1...v4.2.2
[4.2.1]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.2.0...v4.2.1
[4.2.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.1.0...v4.2.0
[4.1.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v4.0.0...v4.1.0
[4.0.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v3.1.3...v4.0.0
[3.1.3]: https://github.com/ip-tools/python-epo-ops-client/compare/v3.1.2...v3.1.3
[3.1.2]: https://github.com/ip-tools/python-epo-ops-client/compare/v3.1.1...v3.1.2
[3.1.1]: https://github.com/ip-tools/python-epo-ops-client/compare/v3.1.0...v3.1.1
[3.1.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v3.0.0...v3.1.0
[3.0.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v2.3.2...v3.0.0
[2.3.2]: https://github.com/ip-tools/python-epo-ops-client/compare/v2.3.1...v2.3.2
[2.3.1]: https://github.com/ip-tools/python-epo-ops-client/compare/v2.3.0...v2.3.1
[2.3.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.9...v1.0.0
[0.1.9]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/ip-tools/python-epo-ops-client/compare/v0.0.1...v0.1.0
[0.0.1]: https://github.com/ip-tools/python-epo-ops-client/releases/tag/v0.0.1
