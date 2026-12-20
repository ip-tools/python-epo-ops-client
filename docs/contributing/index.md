(contributing)=

# Contributing

Contributions are welcome and credit is given to all contributors. Report bugs
or propose features in the [issue tracker][Issues], pick an item from the
[backlog](../backlog.md), or prepare a patch from a development checkout.

## Development environment

Clone the repository and install the package into a virtual environment with
the development, documentation, and test extras:

```shell
git clone https://github.com/ip-tools/python-epo-ops-client
cd python-epo-ops-client
python3 -m venv .venv
source .venv/bin/activate
make install-develop
```

See the {ref}`development sandbox <development-sandbox>` for OPS account setup,
test credentials, and running tests against the live OPS service.

## Checks

Use the Makefile targets instead of ad-hoc commands:

```shell
make help             # list available targets
make check            # run lint and tests
make lint             # run ruff checks and formatting checks
make format           # format pyproject.toml and Python code
make test             # rerun last failed tests (full suite if none)
make test-ci          # run the full pytest suite with coverage
make docs-html        # build documentation with warnings as errors
make docs-linkcheck   # check external documentation links
make docs-autobuild   # rebuild and serve documentation on change
```

Run a single test or module with pytest:

```shell
pytest tests/test_utils.py
pytest tests/test_api.py -k api
```

The test suite calls the live EPO OPS service and needs `OPS_KEY` and
`OPS_SECRET` credentials plus an internet connection for credential-dependent
tests. `make test` runs `pytest --lf`, which reruns previously failed tests
when pytest has recorded failures. When pytest has no recorded failures,
including on a fresh checkout or after all failures pass, it runs the full
suite. Use `make test-ci` or plain `pytest` to always run the full suite.

## Documentation

The documentation uses MyST Markdown and Sphinx. Build it locally with
`make docs-html`, check prose and external links with `make docs-linkcheck`,
and serve a live preview with `make docs-autobuild`. Add user-visible changes
to the in-progress section of `CHANGELOG.md`.

Documentation pages live under `docs/`:

- `docs/start/` covers installation, quickstart, and the Python API.
- `docs/concept/` explains the request lifecycle and middlewares.
- `docs/contributing/` covers development, sandbox, and release instructions.
- `docs/changelog.md`, `docs/contributors.md`, and `docs/backlog.md` track
  project history and planning.

See the [contributors](../contributors.md) page for the people behind
python-epo-ops-client.

## Pull request guidelines

Before submitting a pull request, check that it meets these guidelines:

1. The pull request includes tests for behavior changes.
2. If the pull request adds functionality, update the documentation and the
   feature list in `README.md`.
3. User-visible changes are recorded in `CHANGELOG.md`.

```{toctree}
:maxdepth: 1
:hidden:
sandbox
release
```

[Issues]: https://github.com/ip-tools/python-epo-ops-client/issues
