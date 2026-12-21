FAILING_TEST = """
import requests
from requests.structures import CaseInsensitiveDict


def test_rejected():
    response = requests.Response()
    response.status_code = 403
    response.url = "https://ops.epo.org/3.2/rest-services/published-data/search"
    response.headers = CaseInsensitiveDict({
        "X-Rejection-Reason": "ThrottlingControlQuota",
        "X-Throttling-Control": "busy (search=black:0)",
    })
    response._content = b"<fault><code>CLIENT.RobotDetected</code></fault>"
    response.raise_for_status()


def test_plain_failure():
    assert False
"""


def test_failure_report_shows_ops_headers(pytester):
    pytester.makeconftest(
        "from tests.helpers.ops_report import pytest_runtest_makereport"
    )
    pytester.makepyfile(FAILING_TEST)

    result = pytester.runpytest("-p", "no:cacheprovider")

    result.assert_outcomes(failed=2)
    result.stdout.fnmatch_lines(
        [
            "*OPS response*",
            "403 https://ops.epo.org/3.2/rest-services/published-data/search",
            "X-Rejection-Reason: ThrottlingControlQuota",
            "X-Throttling-Control: busy (search=black:0)",
            "X-RegisteredQuotaPerWeek-Used: -",
            "<fault><code>CLIENT.RobotDetected</code></fault>",
        ]
    )
    assert result.stdout.str().count("OPS response") == 1
