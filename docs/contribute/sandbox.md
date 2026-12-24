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
   pip install --use-pep517 --prefer-binary --editable='.[develop,docs,test]'
   ```

## Software tests

### OPS account setup

You need an OPS account only to call live OPS, which means to record a test or to
run tests live. Other test runs work without one.

1. [Sign up for an OPS user login with EPO][ops registration].
2. Create an app in the OPS Console, which provides a corresponding pair of
   authentication credentials: the OPS application key and its secret.

### Basics

```shell
poe check
```

The software tests replay recorded OPS responses. They need no OPS account and
no internet connection, and they never call OPS, even when you have defined OPS
credentials.

### Advanced usage

Run either the linter or the software tests exclusively with `poe lint` and
`poe test-ci`. To focus on specific parts of the code base, run a subset of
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

### Recorded OPS responses

Tests that use the `default_client` fixture replay OPS responses from a
recording file. The tools are [pytest-recording] and [VCR.py], and
the `test` extra installs both.

#### Define OPS credentials

Before you call live OPS, define the `OPS_KEY` and `OPS_SECRET` environment
variables.

You can define them interactively using `export VARNAME=VALUE`, or store them
in an `.env` file at the root of the repository. See `example.env` for a
blueprint.

```shell
export OPS_KEY=NKdGMmedZBGLRxTrUwCZMQCYp7Ak5a0u
export OPS_SECRET=v3vARPu7DFPEDB8i
```

_Note that the OPS credentials shown here have been invalidated for
demonstration purposes._

#### Record a test

No OPS account? Open the pull request without the recording file. Its test
fails until a maintainer records the file and pushes it.

1. Mark the test with `@pytest.mark.vcr`, and use the `default_client` fixture.

2. Define your OPS credentials, then record that one test. This calls live OPS
   and counts against your quota.

   ```shell
   poe record tests/test_api.py::test_family
   ```

   The recording file lands in `tests/cassettes/<module>/<test>.yaml`, and
   replaces an existing one. Arguments are passed to pytest, so any selection
   works. Running `poe record` without arguments records the full test suite,
   which calls live OPS for every recorded test, spends quota, and rewrites all
   recording files.

3. Check the recording file against the rules:

   ```shell
   pytest tests/test_recording.py
   ```

4. Read the file before you commit it. This repository is public.

A request that is missing from the recording file fails the test instead of
calling OPS.

#### Record a test again

Record a test again only for one of these reasons:

- The request that the test sends has changed.
- A keep list in `tests/helpers/recording.py` has changed for the service.
- OPS has changed. Then record every test of that service again.

Recording files do not expire.

#### Run tests against live OPS

```shell
poe test-live
```

This runs the tests marked `live_canary`: the ones that check what only live OPS
can prove. They send about 33 requests and count against your quota. To run
another selection live, pass the flag yourself:

```shell
pytest --disable-recording tests/test_api.py::test_family
```

CI runs the same tests once a week. See {ref}`Live canary <live-canary>`.

#### What a recording file keeps

The rules in `tests/helpers/recording.py` run before anything is written to
disk:

- **Credentials:** the `Authorization` and `Cookie` request headers are dropped,
  and the access token is redacted.
- **Response headers:** only those that the client or the tests read remain. OPS
  also sends your IP address, cookies, and your quota use.
- **Throttle status:** a fixed calm status replaces the real one, so a replayed
  test does not wait. Tests of the throttler make up their own limits.
- **XML bodies:** only the elements and attributes that the tests check remain,
  because the [OPS terms do not allow publishing OPS data][trimming decision].
- **Images:** a tiny placeholder replaces the image.
- **OPS error bodies:** these stay whole. A failed login is never recorded,
  because its body may hold your consumer key and email address.

The test itself still sees the full response while it records. If it passes then
but fails on replay, it probably checks something the rules removed.

#### When recording fails

Read the output of a failed recording run before you paste it into an issue or
pull request. A failed assertion can still print untrimmed OPS data.

The `vcrpy` log is silenced and tracebacks are short, because both can show your
credentials. The options `--showlocals` (`-l`), `--full-trace` and `--tb=long`
print them again, so never share output from a run that used one.

- **`No keep list for <URL>`:** the test calls a service without a rule. Add the
  service to `KEEP_LISTS` in `tests/helpers/recording.py`, with the elements and
  attributes the test checks. A more specific path goes before a general one.
- **`Only XML bodies can be trimmed`:** the test asks for another format, such as
  `Client(accept_type="json")`. The recording rules trim only XML. Stub the
  response with `responses` instead.
- **`Will not record a failed login`:** OPS rejected your credentials or blocked
  your account. Check `OPS_KEY` and `OPS_SECRET`, then record the test again.
- **`failed login`:** the file holds a rejected login. Delete the file, then
  record the test again.
- **`Authorization header` or `Cookie header`:** the file holds a request header
  that may contain credentials. Delete the file, then record the test again.
- **`untrimmed body` or `untrimmed headers`:** the file was edited by hand, or a
  keep list changed after the recording. Record the test again.

[ops registration]: https://developers.epo.org/user/register
[pytest-recording]: https://github.com/kiwicom/pytest-recording
[trimming decision]: https://github.com/ip-tools/python-epo-ops-client/issues/204
[vcr.py]: https://vcrpy.readthedocs.io/
