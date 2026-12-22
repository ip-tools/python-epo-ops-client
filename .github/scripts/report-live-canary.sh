#!/usr/bin/env bash
# Report a scheduled live canary run in one tracked issue.
#
# Needs OUTCOME (passed, failed or inconclusive), RUN_URL, GITHUB_REPOSITORY,
# and GH_TOKEN.
set -euo pipefail

TITLE="Live canary failed"
GUIDE="https://github.com/$GITHUB_REPOSITORY/blob/main/docs/contribute/live-canary.md"
BOT="github-actions[bot]"

main() {
  local message
  case "$OUTCOME" in
    passed)
      report_recovery
      return
      ;;
    inconclusive)
      if ! previous_run_was_inconclusive; then
        echo "First inconclusive run in a row. Nothing to report."
        return
      fi
      message="OPS throttling blocked two scheduled runs in a row, so nothing checked live OPS."
      ;;
    *)
      message="The scheduled live canary run failed."
      ;;
  esac
  report_problem "$message"
}

report_problem() {
  local body issue
  body="$1

- Run: $RUN_URL
- What to do: $GUIDE"
  issue=$(open_issue)
  if [ -n "$issue" ]; then
    gh issue comment "$issue" --repo "$GITHUB_REPOSITORY" --body "$body"
  else
    gh issue create --repo "$GITHUB_REPOSITORY" --title "$TITLE" --body "$body"
  fi
}

# Comment once per recovery. A maintainer closes the issue.
report_recovery() {
  local issue last_comment
  issue=$(open_issue)
  if [ -z "$issue" ]; then
    echo "Passed, and no issue is open. Nothing to report."
    return
  fi
  last_comment=$(gh api --paginate "repos/$GITHUB_REPOSITORY/issues/$issue/comments" \
    --jq ".[] | select(.user.login == \"$BOT\") | .body | split(\"\n\")[0]" | tail -n 1)
  if [[ "$last_comment" != "Passing again"* ]]; then
    gh issue comment "$issue" --repo "$GITHUB_REPOSITORY" \
      --body "Passing again: $RUN_URL"
  fi
}

open_issue() {
  gh api --method GET "repos/$GITHUB_REPOSITORY/issues" \
    -f state=open -f creator="$BOT" -f per_page=100 \
    --jq "[.[] | select(.title == \"$TITLE\" and (has(\"pull_request\") | not))][0].number // empty"
}

previous_run_was_inconclusive() {
  local run marked
  # The current run is still in progress, so the newest completed one is the
  # previous one.
  run=$(gh api --method GET \
    "repos/$GITHUB_REPOSITORY/actions/workflows/live-canary.yml/runs" \
    -f event=schedule -f status=completed -f per_page=1 \
    --jq '.workflow_runs[0].id // empty')
  [ -n "$run" ] || return 1
  marked=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run/jobs" \
    --jq '.jobs[].steps[] | select(.name == "Mark run as inconclusive").conclusion')
  [ "$marked" = "success" ]
}

main
