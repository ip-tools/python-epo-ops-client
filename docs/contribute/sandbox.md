(development-sandbox)=

# Development sandbox

This page describes how to set up `python-epo-ops-client` for local
development and how to run the test suite. To learn how to fork the project and
submit changes in a pull request, see the {ref}`contributing guidelines
<contributing>`.

## Sandbox setup

1. Acquire the sources:

   ```shell
   git clone https://github.com/ip-tools/python-epo-ops-client
   cd python-epo-ops-client
   ```

2. Create and activate a Python virtual environment:

   ```shell
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the required Python packages into the development sandbox:

   ```shell
   make install-develop
   ```

## Software tests

### OPS account setup

Running the software tests requires a working OPS account.

1. [Sign up for an OPS user login with EPO][ops registration].
2. Create an app in the OPS Console, which provides a corresponding pair of
   authentication credentials: the OPS application key and its secret.

### Prerequisites

Before running the software tests, define the `OPS_KEY` and `OPS_SECRET`
environment variables.

You can define them interactively using `export VARNAME=VALUE`, or store them
in an `.env` file in the directory you run the tests from. See `example.env`
for a blueprint.

```shell
export OPS_KEY=NKdGMmedZBGLRxTrUwCZMQCYp7Ak5a0u
export OPS_SECRET=v3vARPu7DFPEDB8i
```

_Note that the OPS credentials shown here have been invalidated for
demonstration purposes._

### Basics

```shell
make check
```

The software tests need a working internet connection to access the OPS
service.

### Advanced usage

Run either the linter or the software tests exclusively with `make lint` and
`make test-ci`. To focus on specific parts of the code base, run a subset of
the software tests with pytest:

Run all tests in a specific module:

```shell
pytest tests/test_utils.py
```

Run all tests containing "api":

```shell
pytest -k api
```

See {ref}`Release <release>` for the release checklist.

[ops registration]: https://developers.epo.org/user/register
