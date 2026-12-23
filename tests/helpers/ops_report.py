"""
Explain test failures that OPS caused.

OPS explains a rejection only in response headers, which a bare
HTTPError message leaves out. This adds them to the failure report.

A throttle block says nothing about the code under test. When it caused
every failure, the exit status tells the live canary workflow so.
"""

import pytest

from epo_ops.exceptions import ThrottlingControlQuotaExceeded

from .recording import is_login

# EX_TEMPFAIL in sysexits.h. Pytest itself uses 0 to 5.
EXIT_OPS_BLOCKED = 75

FAIR_USE_HEADERS = (
    "X-Rejection-Reason",
    "X-Throttling-Control",
    "X-IndividualQuotaPerHour-Used",
    "X-RegisteredQuotaPerWeek-Used",
)
BODY_LIMIT = 500


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(call):
    outcome = yield
    report = outcome.get_result()
    if call.excinfo is None:
        return
    report.ops_blocked = is_ops_block(call.excinfo.value)
    section = ops_response_section(call.excinfo.value)
    if section:
        report.sections.append(("OPS response", section))


def pytest_sessionfinish(session, exitstatus):
    """
    Set exit status 75 when an OPS throttle block caused every failure.

    A used-up hourly or weekly quota doesn't count as a block.
    """
    if exitstatus != pytest.ExitCode.TESTS_FAILED:
        return
    stats = session.config.pluginmanager.get_plugin("terminalreporter").stats
    failures = stats.get("failed", []) + stats.get("error", [])
    if failures and all(
        getattr(report, "ops_blocked", False) for report in failures
    ):
        session.exitstatus = EXIT_OPS_BLOCKED


def is_ops_block(exception):
    """
    Tell whether an OPS throttle block caused the exception.

    The client raises a bare HTTPError for a failed login, so that case needs
    the response header.
    """
    if isinstance(exception, ThrottlingControlQuotaExceeded):
        return True
    response = getattr(exception, "response", None)
    if response is None:
        return False
    reason = response.headers.get("X-Rejection-Reason", "")
    return "throttlingcontrolquota" in reason.lower()


def ops_response_section(exception):
    """
    Return the OPS fair-use headers and fault body of a failed response.

    The body of a failed login may hold the consumer key and the developer's
    email address, and CI logs are public, so it is left out.
    """
    response = getattr(exception, "response", None)
    if response is None:
        return None
    lines = ["{0} {1}".format(response.status_code, response.url)]
    for name in FAIR_USE_HEADERS:
        lines.append("{0}: {1}".format(name, response.headers.get(name, "-")))
    if is_login(response.url):
        lines.append("Body left out: it may hold account details.")
    else:
        lines.append(response.text[:BODY_LIMIT])
    return "\n".join(lines)
