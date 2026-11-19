#!/usr/bin/env bash
# Landmodo "Deal of the Week" weekly submission, invoked by cron on Wednesdays.
#
# Landmodo's Platinum members may submit one property a week through an
# Airtable form embedded on the seller dashboard; the window opens Wednesday
# 00:00 Eastern and closes Friday 08:00 Eastern. This runs `claude -p --chrome`
# with prompt.md so Claude fills that form in the operator's own Chrome
# (already logged in to Landmodo) from the values in listing.json.
# See AGENTS.md ("Landmodo Deal of the Week").
#
# Usage: run.sh            cron entry point; exits quietly unless it is
#                          Wednesday 9am in America/Denver.
#        run.sh --now      run regardless of day and hour (still once a week).
#        run.sh --dry-run  fill the form but do not press Submit.
#        run.sh --force    with --now: submit even if this week is recorded.
set -euo pipefail

# Sessions this script spawns must not trigger the fronts SessionEnd hook.
export FRONTS_SKIP=1
# Cron's minimal PATH lacks ~/.local/bin where `claude` lives.
export PATH="$PATH:$HOME/.local/bin"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$HERE/../.." && pwd)"
RUN_HOUR="${LANDMODO_DOTW_RUN_HOUR:-9}"        # local hour in America/Denver
MODEL="${LANDMODO_DOTW_MODEL:-sonnet}"
TIMEOUT_SECONDS="${LANDMODO_DOTW_TIMEOUT:-900}"
LOCKFILE="${LOCKFILE:-/tmp/command-center-landmodo-dotw.lock}"
LISTING_FILE="${LANDMODO_DOTW_LISTING:-$HERE/listing.json}"
RUNS_DIR="$HERE/runs"
STATE_FILE="$RUNS_DIR/last-submitted-week"
KEEP_RUNS=14

log() { printf '[%s] %s\n' "$(date -Iseconds)" "$*"; }

NOW=0; DRY=0; FORCE=0
for arg in "$@"; do
  case "$arg" in
    --now) NOW=1 ;;
    --dry-run) DRY=1; NOW=1 ;;
    --force) FORCE=1 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

if [[ $NOW -eq 0 ]]; then
  # The crontab fires at both UTC hours that can be 9am Mountain.
  [[ "$(TZ=America/Denver date +%u)" == "3" ]] || exit 0
  [[ "$(TZ=America/Denver date +%H)" == "$(printf '%02d' "$RUN_HOUR")" ]] || exit 0
fi

exec 9>"$LOCKFILE"
if ! flock -n 9; then
  log "another submission is running (lock $LOCKFILE); skipping"
  exit 0
fi

read_env() {
  local name="$1"
  if [[ -n "${!name:-}" ]]; then printf '%s' "${!name}"; return; fi
  [[ -f "$PROJECT_ROOT/.env.local" ]] || return 0
  sed -n -E "s/^(export[[:space:]]+)?${name}=//p" "$PROJECT_ROOT/.env.local" | head -1 | sed -E "s/^([\"'])(.*)\1\$/\2/"
}

# Phone push through the operator's ntfy topic (the same one the BuyWander
# scan uses). The topic is a secret: never log it.
notify() {
  local title="$1" body="$2" topic server
  topic="$(read_env BUYWANDER_NTFY_TOPIC)"
  [[ -n "$topic" ]] || return 0
  server="$(read_env BUYWANDER_NTFY_SERVER)"; server="${server:-https://ntfy.sh}"
  curl -sS --max-time 20 -o /dev/null -H "Title: $title" --data-binary "$body" \
    "$server/$topic" 2>/dev/null || log "push failed"
}

mkdir -p "$RUNS_DIR"
if ! python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("enabled", True) else 3)' "$LISTING_FILE"; then
  log "listing file is disabled or unreadable ($LISTING_FILE); nothing to do"
  exit 0
fi

# Landmodo's week runs on Eastern time; one submission per ISO week.
week="$(TZ=America/New_York date +%G-W%V)"
if [[ $DRY -eq 0 && $FORCE -eq 0 && -f "$STATE_FILE" && "$(cat "$STATE_FILE")" == "$week" ]]; then
  log "already submitted for $week; skipping"
  exit 0
fi

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
run_dir="$RUNS_DIR/$stamp"
mkdir -p "$run_dir"
result_file="$run_dir/result.json"
prompt_file="$run_dir/prompt.md"
log_file="$run_dir/claude.log"
mode="submit"; [[ $DRY -eq 1 ]] && mode="dry-run"

sed -e "s|{{LISTING_FILE}}|$LISTING_FILE|g" \
    -e "s|{{RESULT_FILE}}|$result_file|g" \
    -e "s|{{MODE}}|$mode|g" \
    "$HERE/prompt.md" > "$prompt_file"

ALLOWED_TOOLS="Read,Write,mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__tabs_close_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find"

log "starting claude ($MODEL, $mode, week $week, timeout ${TIMEOUT_SECONDS}s)"
set +e
( cd "$run_dir" && timeout "$TIMEOUT_SECONDS" claude -p --chrome \
    --model "$MODEL" \
    --allowedTools "$ALLOWED_TOOLS" \
    --output-format json \
    "$(cat "$prompt_file")" > "$run_dir/claude.json" 2> "$log_file" )
status=$?
set -e
[[ $status -eq 0 ]] || log "claude exited $status; see $log_file"

result_status="failed"; detail="no result file written (claude exited $status)"
if [[ -s "$result_file" ]]; then
  result_status="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("status","failed"))' "$result_file" 2>/dev/null || echo failed)"
  detail="$(python3 -c 'import json,sys; print(str(json.load(open(sys.argv[1])).get("detail",""))[:300])' "$result_file" 2>/dev/null || echo "unreadable result file")"
fi
log "result: $result_status ($detail)"

case "$result_status" in
  submitted)
    echo "$week" > "$STATE_FILE"
    notify "Landmodo Deal of the Week submitted" "$detail"
    ;;
  dry_run) ;;
  awaiting_auth)
    notify "Landmodo Deal of the Week: log in needed" "Chrome is logged out of Landmodo. Log in, then run workers/landmodo-dotw/run.sh --now before Friday 6am Mountain."
    ;;
  *)
    notify "Landmodo Deal of the Week NOT submitted" "$result_status: $detail"
    ;;
esac

ls -1dt "$RUNS_DIR"/*/ 2>/dev/null | tail -n +$((KEEP_RUNS + 1)) | xargs -r rm -rf
[[ "$result_status" == "submitted" || "$result_status" == "dry_run" ]]
