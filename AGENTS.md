# Agent Guidelines

## General

Read and follow the vendored [`general` agent skill](.agents/skills/general/SKILL.md)
before working in this repository. It is synced from
[`metagestalt/glim`](https://github.com/metagestalt/glim/blob/main/skills/general/SKILL.md).

The rest of this file is specific to this repository and takes precedence over
the skill. Record project conventions here, and change the skill upstream.

## Project

python-epo-ops-client is an Apache-2.0 Python client library for the European
Patent Office's Open Patent Services (OPS) API v3.2. It formats OPS requests,
handles OAuth token authentication and renewal, enforces throttling, and offers
optional Dogpile caching through a `Client` object and a stack of middlewares.
These guidelines apply to the whole repository.

### Commands

Set up the environment as `docs/contribute/sandbox.md` describes. Use the
Makefile targets instead of ad-hoc invocations: `make help` lists them, and
`docs/contribute/index.md` explains the everyday ones. Live runs need OPS
credentials; see [Tests](#tests).

Run a single test module with pytest:

```sh
pytest tests/test_utils.py
pytest tests/test_models.py
```

No module calls live OPS unless you ask for it with a flag, even when `.env`
holds credentials.

### Repository layout

```
epo_ops/api.py                    Client and OPS service request methods
epo_ops/models.py                 Docdb, Epodoc, Original, AccessToken, and Request models
epo_ops/exceptions.py             Custom query and OPS quota exceptions
epo_ops/validator.py              Request argument validation behind Client.validate
epo_ops/utils.py                  Shared helpers
epo_ops/__version__.py            Package version loaded via importlib.metadata
epo_ops/middlewares/middleware.py Middleware base class
epo_ops/middlewares/cache/dogpile/ Optional Dogpile cache middleware
epo_ops/middlewares/throttle/     Throttler middleware, throttle helpers, and SQLite storage
tests/                            Pytest suite and shared fixtures
tests/helpers/                    Test helper functions and factories
.agents/skills/                   Vendored agent skills
docs/                             Sphinx documentation: handbook pages and contributor guides
.github/workflows/                Test, live canary, docs, and release workflows
CHANGELOG.md                      Release notes
```

- `epo_ops.api.Client` exposes methods for OPS services such as `family`,
  `image`, `legal`, `number`, `published_data`, `published_data_search`,
  `register`, and `register_search`. New services follow the existing method
  and request-helper patterns in `api.py`.
- Each `Client` service method validates its arguments through
  `self.validate.<check>` before it sends a request. New service methods do the
  same, and new checks go in `epo_ops/validator.py`.
- Requests and responses pass through `client.middlewares` in order for requests
  and reverse order for responses. Each middleware subclasses
  `middlewares.Middleware` and implements `process_request` and
  `process_response`.
- `Throttler` uses a `Storage` backend to track the OPS one-minute rolling
  throttle window; `SQLite` in `epo_ops.middlewares.throttle.storages` is the
  provided storage backend.
- `Dogpile` is an optional cache middleware. Keep cache keys accounting for
  the HTTP method, query parameters, and request headers such as `Accept`; do
  not add HTTP 400 or 403 to `http_status_codes` because expired-token and quota
  errors must not be cached.
- Custom query errors and quota exceptions live in `epo_ops.exceptions`. Query
  errors subclass `InvalidInput`, a `ValueError`, and quota exceptions subclass
  `requests.HTTPError`. `raise_for_status` defaults to true and can be disabled
  on the client.
- Package metadata and dependencies live in `pyproject.toml`, with dynamic
  versioning handled by `versioningit`.
- The CI matrix in `.github/workflows/main.yml` runs the full suite on Python
  3.8 and 3.11 to 3.15 on Linux, and Python 3.15 on Windows. Every lane replays
  recorded OPS responses and gets no OPS credentials. No CI lane tests Python
  3.6. Only the Python 3.8 and 3.15 lanes upload coverage.
- `.github/workflows/live-canary.yml` runs the `live_canary` tests against live
  OPS every week. `docs/contribute/live-canary.md` explains how to handle a
  failure.

### Guidelines

- **Request model.** Use the models in `epo_ops.models` for document
  identifiers, access tokens, and request objects.
- **Middleware contract.** Preserve middleware request ordering and reverse
  response ordering when adding or modifying middlewares.
- **Errors.** Raise the existing exceptions from `epo_ops.exceptions` for query
  errors and OPS quota conditions. A new query error subclasses `InvalidInput`
  and is raised before any request is sent, never as a bare `ValueError`.
  Preserve `requests.HTTPError` behavior for failed HTTP responses.
- **Public API changes.** Update every in-repo consumer, README sections, and
  affected documentation.
- **Python compatibility.** Avoid syntax and APIs newer than Python 3.6, the
  oldest version declared in `pyproject.toml` classifiers. CI does not catch
  violations, because no lane runs Python 3.6.
- **Code style.** Match the surrounding code. Use dataclasses only once the
  oldest supported Python has them (3.7 and later); until then use plain
  classes, as the existing models do.
- **Environment.** Work in the activated `.venv` with `make install-develop`,
  as `docs/contribute/sandbox.md` describes, instead of `uv run`.
- **Commits.** Scopes name the touched area, such as `api`, `models`,
  `middleware`, `throttle`, `cache`, `docs`, or `project`. Release commits are
  the exception to conventional commits: they use `Release vX.Y.Z`. Keep the PR
  number that GitHub appends to a squash commit's subject.
- **Changelog.** Add entries under `## [Unreleased]` in `CHANGELOG.md`, in the
  matching Keep a Changelog category (`Added`, `Changed`, `Deprecated`,
  `Removed`, `Fixed`, or `Security`). Use concise past-tense bullets without an
  area prefix or sorting. Link related GitHub issues, and credit external
  contributors with a `Thanks, @handle.` note.

### Tests

- Tests are flat `tests/test_*.py` modules, except `tests/middlewares/`, which
  mirrors `epo_ops/middlewares/`. Shared fixtures live in `tests/conftest.py`
  and helpers in `tests/helpers/`.
- `pytest` replays recorded OPS responses and blocks the network, even when OPS
  credentials are set. Tests that replay use the `default_client` fixture and the
  `vcr` marker. Their recording files live in `tests/cassettes/`.
- `--disable-recording` (`make test-live`) and `--record-mode=rewrite`
  (`make record T=<selection>`) call live OPS and spend quota. Only these runs
  read `OPS_KEY` and `OPS_SECRET`, from the environment or `.env`. Run them only
  when the user asks for it.
- Never edit a recording file by hand. `tests/helpers/recording.py` holds the
  rules that keep credentials, private headers, and OPS data out of these public
  files, and `tests/test_recording.py` checks every file.
- Mark a test `live_canary` when only live OPS can prove what it checks.
- Tests of library behavior stub HTTP with `responses`. Use the
  `offline_client` or `offline_cached_client` fixtures, which carry dummy
  credentials, or build a `Client("key", "secret")` when the test needs its own
  middlewares or options. Tests of models and helpers need no `Client`. Prefer
  these tests for new behavior.
- Request-validation tests in `tests/test_client_validation.py` make no network
  call. For input that must be rejected, use that module's `client` fixture,
  which fails the test if a request is made. For input that must be accepted,
  use the shared `recording_client` fixture, which records the request instead
  of sending it.
- Do not hard-code credentials in tests.
- `pyproject.toml` configures pytest with coverage reporting. `make test` reruns
  the last failed tests, or the full suite when none failed; use `make test-ci`
  or plain `pytest` for the full suite.
- Keep tests deterministic. Record a test again when its request, its keep list,
  or OPS itself changes. See `docs/contribute/sandbox.md`.

### Documentation

- Documentation is MyST Markdown built with Sphinx under `docs/`, plus
  `README.md`. The `docs` extra installs the Sphinx toolchain; build with
  `make docs-html`.
- Update `README.md` and the affected handbook pages for user-facing API,
  feature, and configuration changes.
- Update `docs/contribute/sandbox.md` for environment or test setup changes,
  `docs/contribute/index.md` for contribution workflow changes, and
  `docs/contribute/release.md` for release process changes.
- Do not hand-edit generated build artifacts under `dist/`, `build/`, or
  `docs/_build/`.

### Secrets

- Never commit `.env` files, OPS credentials, or other secrets. `.env` is
  gitignored; use `example.env` as a blueprint.
- The sample credentials in `docs/contribute/sandbox.md` are invalidated
  examples; do not replace them with real credentials.
- CI on pull requests uses no OPS credentials.

### Before Finishing

- Run `make lint` and the relevant tests. Use `make check-ci` when the changed
  surface warrants a full lint and test pass.
- Do not default to the full suite or repeat a passing check. When a change needs
  a new recording and you cannot record it, report that.
