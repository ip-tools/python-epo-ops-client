"""Check the script that reports the live canary runs."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

GITHUB = Path(__file__).parent.parent / ".github"
SCRIPT = GITHUB / "scripts" / "report-live-canary.sh"
WORKFLOW = GITHUB / "workflows" / "live-canary.yml"

# Answers the lookups with what `--jq` would print, and logs what is posted.
GH_STUB = """#!/usr/bin/env bash
case "$*" in
  *"/runs/7/jobs"*) answer="$JOBS_ANSWER" ;;
  *"/live-canary.yml/runs"*) answer="$RUNS_ANSWER" ;;
  "issue "*) echo "$1 $2" >> "$POSTED"; exit ;;
  *) answer="" ;;
esac
if [ "$answer" = "error" ]; then exit 1; fi
echo "$answer"
"""


@pytest.fixture
def report_inconclusive_run(tmp_path):
    """Run the script with a stand-in for `gh`, after an inconclusive run."""

    def run(runs, jobs):
        gh = tmp_path / "gh"
        gh.write_text(GH_STUB)
        gh.chmod(0o755)
        posted = tmp_path / "posted"
        posted.write_text("")
        env = dict(
            os.environ,
            PATH=str(tmp_path) + os.pathsep + os.environ["PATH"],
            GITHUB_REPOSITORY="owner/repo",
            OUTCOME="inconclusive",
            RUN_URL="https://example.org/run",
            RUNS_ANSWER=runs,
            JOBS_ANSWER=jobs,
            POSTED=str(posted),
        )
        status = subprocess.call([str(SCRIPT)], env=env)  # noqa: S603
        return status, posted.read_text()

    return run


@pytest.mark.skipif(sys.platform == "win32", reason="The script runs on Linux")
@pytest.mark.parametrize(
    "runs, jobs, status, posted",
    [
        ("7", "success", 0, "issue create\n"),
        ("7", "skipped", 0, ""),
        ("", "", 0, ""),
        ("error", "", 1, ""),
        ("7", "error", 1, ""),
    ],
)
def test_reports_second_inconclusive_run(
    report_inconclusive_run, runs, jobs, status, posted
):
    assert report_inconclusive_run(runs, jobs) == (status, posted)


def test_script_and_workflow_name_the_same_step():
    workflow = yaml.safe_load(WORKFLOW.read_text())
    steps = {step["name"] for step in workflow["jobs"]["canary"]["steps"]}
    name = "Mark run as inconclusive"

    assert name in steps
    assert '"{0}"'.format(name) in SCRIPT.read_text()
