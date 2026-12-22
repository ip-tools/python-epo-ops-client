import pytest

from .helpers.ops_report import EXIT_OPS_BLOCKED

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


BLOCKED_TEST = """
from epo_ops.exceptions import ThrottlingControlQuotaExceeded


def test_blocked():
    raise ThrottlingControlQuotaExceeded("blocked")
"""


@pytest.mark.parametrize(
    "other_test, status",
    [
        ("def test_passes(): pass", EXIT_OPS_BLOCKED),
        ("def test_fails(): assert False", pytest.ExitCode.TESTS_FAILED),
        (
            "def test_quota():\n"
            "    from epo_ops.exceptions import RegisteredQuotaPerWeekExceeded\n"
            "    raise RegisteredQuotaPerWeekExceeded",
            pytest.ExitCode.TESTS_FAILED,
        ),
    ],
)
def test_exit_status_tells_a_block_from_a_failure(pytester, other_test, status):
    pytester.makeconftest(
        "from tests.helpers.ops_report import "
        "pytest_runtest_makereport, pytest_sessionfinish"
    )
    pytester.makepyfile(BLOCKED_TEST + "\n\n" + other_test)

    assert pytester.runpytest("-p", "no:cacheprovider").ret == status
