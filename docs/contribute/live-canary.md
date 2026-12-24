(live-canary)=

# Live canary

:::{div} sd-text-muted
Run the weekly live OPS checks and handle failures.
:::

The live canary runs tests against live OPS, to notice when OPS changes. Other
CI runs replay {ref}`recorded OPS responses <development-sandbox>`, so they
cannot notice. The workflow is `live-canary.yml`. No pull request or release
waits for it.

It runs the tests marked `live_canary` every Wednesday at 02:17 UTC. EPO asks
robots to run between 19:00 and 07:00 GMT.

## Run it by hand

On the [Actions page][actions], open _Live canary_ and select _Run workflow_.
Select the full suite option to run every test live, not only the marked ones.
A manual run reports only in its own result.

## Outcomes

- **Passed:** if the tracked issue is open, the run comments "Passing again"
  there. Close the issue by hand.
- **Failed:** a scheduled run opens the issue "Live canary failed", or comments
  on it when it is already open.
- **Inconclusive:** OPS throttling caused every failure. The run waits 10
  minutes and retries the blocked tests once before it gives up. The issue hears
  about it only after two inconclusive scheduled runs in a row. A manual run
  shows as failed.

## Handle a failure

The public log leaves out the values of failed assertions, because they can hold
OPS data. It also shortens tracebacks, because the full ones can hold the OPS
credentials. To see both, run the failed test live on your machine, and don't
post the output:

```shell
pytest --disable-recording tests/test_api.py::test_family
```

Then find the cause:

- **OPS changed:** adapt the client or the test. Then
  {ref}`record every test of that service again <development-sandbox>`, on your
  machine. CI never records.
- **Our code has a bug:** fix it. The recordings stay as they are.
- **OPS had an outage, or the account used up its quota:** run the live canary
  by hand later. The weekly quota resets on Monday at 00:00 GMT.
- **OPS blocked two runs in a row:** run the live canary by hand at another
  time.

[actions]: https://github.com/ip-tools/python-epo-ops-client/actions
