(contributing)=

# Contributing

:::{div} sd-text-muted
Set up a development checkout, run checks, and submit changes.
:::

Contributions are welcome and credit is given to all contributors. Report bugs
or propose features in the [issue tracker][Issues], or prepare a patch from a
development checkout.

## Development environment

Fork the repository on GitHub, then clone your fork and install the package
into a virtual environment with the development, documentation, and test
extras:

```shell
git clone git@github.com:<your-name>/python-epo-ops-client.git
cd python-epo-ops-client
python3 -m venv .venv
source .venv/bin/activate
make install-develop
```

Create a branch for local development:

```shell
git switch -c <branchname>
```

See the {ref}`development sandbox <development-sandbox>` for OPS account setup,
recording OPS responses, and running tests against the live OPS service.

## Checks

Use the Makefile targets instead of ad-hoc commands:

```shell
make help             # list available targets
make check            # run lint and tests
make lint             # run ruff checks and formatting checks
make format           # format pyproject.toml and Python code
make test             # rerun last failed tests (full suite if none)
make test-ci          # run the full pytest suite with coverage
make test-live        # run the live canary tests against live OPS
make record T=<test>  # record OPS responses for a test
make docs-html        # build documentation with warnings as errors
make docs-linkcheck   # check external documentation links
make docs-autobuild   # rebuild and serve documentation on change
```

Run a single test or module with pytest:

```shell
pytest tests/test_utils.py
pytest tests/test_api.py -k api
```

The test suite replays recorded OPS responses. It needs no OPS account and no
internet connection. A new test that calls OPS needs a recording file. If you
have no OPS account, a maintainer records it for you.

`make test` runs `pytest --lf`, which reruns previously failed tests
when pytest has recorded failures. When pytest has no recorded failures,
including on a fresh checkout or after all failures pass, it runs the full
suite. Use `make test-ci` or plain `pytest` to always run the full suite.

## Documentation

The documentation uses MyST Markdown and Sphinx. Build it locally with
`make docs-html`, check external links with `make docs-linkcheck`,
and serve a live preview with `make docs-autobuild`. Add user-visible changes
to the `[Unreleased]` section of `CHANGELOG.md` under the matching Keep a
Changelog category.

Documentation pages live under `docs/`:

- `docs/start/` covers installation, OPS credentials, quickstart, and the
  Python API.
- `docs/apidocs/` is generated at build time by `sphinx-autodoc2` and should
  not be edited or committed.
- `docs/concept/` explains the request lifecycle and middleware.
- `docs/feature/` presents the throttler and cache features.
- `docs/example/` contains per-topic code examples for the client methods.
- `docs/contribute/` covers development, sandbox, live canary, and release
  instructions.
- `docs/changelog.md` and `docs/contributors.md` track project history.

See the [contributors](../contributors.md) page for the people behind
python-epo-ops-client.

## Pull request guidelines

When your changes are ready, commit them and push your branch to your fork:

```shell
git add .
git commit -m "A detailed description of your changes."
git push origin <branchname>
```

Submit a pull request through the GitHub website. Before submitting a pull
request, check that it meets these guidelines:

1. The pull request includes tests for behavior changes.
2. If the pull request adds functionality, update the documentation.
3. User-visible changes are recorded in `CHANGELOG.md`.

```{toctree}
:maxdepth: 1
:hidden:
sandbox
live-canary
release
```

[Issues]: https://github.com/ip-tools/python-epo-ops-client/issues
