(contributing)=

# Contributing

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
pip install --use-pep517 --prefer-binary --editable='.[develop,docs,test]'
```

Create a branch for local development:

```shell
git switch -c <branchname>
```

See the {ref}`development sandbox <development-sandbox>` for OPS account setup,
recording OPS responses, and running tests against the live OPS service.

## Checks

Use the `poe` tasks instead of ad-hoc commands:

```shell
poe -h                # list available tasks
poe check             # run lint and tests
poe lint              # run ruff checks and formatting checks
poe format            # format pyproject.toml and Python code
poe test              # rerun last failed tests (full suite if none)
poe test-ci           # run the full pytest suite with coverage
poe test-live         # run the live canary tests against live OPS
poe record <test>     # record OPS responses for a test
poe docs-html         # build documentation with warnings as errors
poe docs-linkcheck    # check external documentation links
poe docs-autobuild    # rebuild and serve documentation on change
```

Run a single test or module with pytest:

```shell
pytest tests/test_utils.py
pytest tests/test_api.py -k api
```

The test suite replays recorded OPS responses. It needs no OPS account and no
internet connection. A new test that calls OPS needs a recording file. If you
have no OPS account, a maintainer records it for you.

`poe test` runs `pytest --lf`, which reruns previously failed tests
when pytest has recorded failures. When pytest has no recorded failures,
including on a fresh checkout or after all failures pass, it runs the full
suite. Use `poe test-ci` or plain `pytest` to always run the full suite.

## Documentation

The documentation uses MyST Markdown and Sphinx. Build it locally with
`poe docs-html`, check external links with `poe docs-linkcheck`,
and serve a live preview with `poe docs-autobuild`. Add user-visible changes
to the `[Unreleased]` section of `CHANGELOG.md` under the matching Keep a
Changelog category.

Documentation pages live under `docs/`:

- `docs/start/` covers installation, quickstart, and the Python API.
- `docs/apidocs/` is generated at build time by `sphinx-autodoc2` and should
  not be edited or committed.
- `docs/concept/` explains the request lifecycle and middlewares.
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
