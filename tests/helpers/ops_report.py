"""
Show OPS fair-use headers when a test fails on an HTTP error.

OPS explains a rejection only in response headers, which a bare
HTTPError message leaves out. This adds them to the failure report.
"""

import pytest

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
    section = ops_response_section(call.excinfo.value)
    if section:
        report.sections.append(("OPS response", section))


def ops_response_section(exception):
    """Return the OPS fair-use headers and fault body of a failed response."""
    response = getattr(exception, "response", None)
    if response is None:
        return None
    lines = ["{0} {1}".format(response.status_code, response.url)]
    for name in FAIR_USE_HEADERS:
        lines.append("{0}: {1}".format(name, response.headers.get(name, "-")))
    lines.append(response.text[:BODY_LIMIT])
    return "\n".join(lines)
