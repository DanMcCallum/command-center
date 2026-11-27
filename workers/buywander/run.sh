#!/usr/bin/env bash
# BuyWander and ATX nightly deal scan, invoked by cron at 5pm Mountain.
#
# Three pools of lots, all read over plain HTTP by atx.py, priced in this
# order, each in batches until its target number of lots have passed the
# dashboard's rules (or six lots have been searched for each one wanted):
#   ATX Auctions Ogden (HiBid)        BUYWANDER_ATX_OGDEN_TARGET  10
#   BuyWander, Salt Lake store        BUYWANDER_BW_TARGET          5
#   ATX Auctions Utah, Salt Lake      BUYWANDER_ATX_SLC_TARGET     5
# A target of 0 turns that pool off.
#
# Each batch is a `claude -p --chrome` session with workers/buywander/prompt.md
# that prices the lots against eBay Terapeak sold data inside the operator's
# own Chrome (already logged in). The merged result is posted to the
# dashboard, which stores it, updates the seen list and pushes the finds to
# the operator's phone. See AGENTS.md ("BuyWander nightly deal scan").
#
# Usage: run.sh            cron entry point; exits quietly unless it is 5pm
#                          in America/Denver (the crontab fires at both UTC
#                          hours that can be 17:00 Mountain).
#        run.sh --now      run regardless of the hour.
#        run.sh --dry-run  run Claude but do not post; print the JSON.
set -euo pipefail

# Sessions this script spawns must not trigger the fronts SessionEnd hook.
export FRONTS_SKIP=1
# Cron's minimal PATH lacks ~/.local/bin where `claude` lives.
export PATH="$PATH:$HOME/.local/bin"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$HERE/../.." && pwd)"
DASHBOARD_URL="${DASHBOARD_URL:-http://localhost:3000}"
RUN_HOUR="${BUYWANDER_RUN_HOUR:-17}"          # local hour in America/Denver
MODEL="${BUYWANDER_MODEL:-sonnet}"
BATCH_SIZE="${BUYWANDER_BATCH_SIZE:-10}"       # lots per Claude session
BATCH_TIMEOUT="${BUYWANDER_TIMEOUT:-900}"     # seconds per session
LOCKFILE="${LOCKFILE:-/tmp/command-center-buywander.lock}"
RUNS_DIR="$HERE/runs"
KEEP_RUNS=14

log() { printf '[%s] %s\n' "$(date -Iseconds)" "$*"; }

FORCE=0; DRY=0
for arg in "$@"; do
  case "$arg" in
    --now) FORCE=1 ;;
    --dry-run) DRY=1; FORCE=1 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

if [[ $FORCE -eq 0 ]]; then
  local_hour="$(TZ=America/Denver date +%H)"
  if [[ "$local_hour" != "$(printf '%02d' "$RUN_HOUR")" ]]; then
    exit 0   # the other UTC firing of the day; not 5pm Mountain
  fi
fi

exec 9>"$LOCKFILE"
if ! flock -n 9; then
  log "another scan is running (lock $LOCKFILE); skipping"
  exit 0
fi

# Shared secrets live in the project-root .env.local; nothing auto-loads it.
read_env() {
  local name="$1"
  if [[ -n "${!name:-}" ]]; then printf '%s' "${!name}"; return; fi
  [[ -f "$PROJECT_ROOT/.env.local" ]] || return 0
  sed -n -E "s/^(export[[:space:]]+)?${name}=//p" "$PROJECT_ROOT/.env.local" | head -1 | sed -E "s/^([\"'])(.*)\1\$/\2/"
}
AGENT_TOKEN="$(read_env AGENT_TOKEN)"
if [[ -z "$AGENT_TOKEN" ]]; then
  log "AGENT_TOKEN is not set; cannot talk to the dashboard"
  exit 1
fi

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
run_dir="$RUNS_DIR/$stamp"
mkdir -p "$run_dir"
seen_file="$run_dir/seen.json"
out_file="$run_dir/output.json"
ogden_file="$run_dir/atx_ogden.json"
slc_file="$run_dir/atx_slc.json"
bw_file="$run_dir/bw.json"
pool_files=("$ogden_file" "$bw_file" "$slc_file")
log_file="$run_dir/claude.log"

log "fetching seen ids from $DASHBOARD_URL"
if ! curl -sS --fail --max-time 30 -H "Authorization: Bearer $AGENT_TOKEN" \
     "$DASHBOARD_URL/api/buywander/seen" -o "$seen_file"; then
  log "seen list unavailable; treating every lot as new"
  echo '{"ids":[]}' > "$seen_file"
fi

log "reading the auction sites"
python3 "$HERE/atx.py" fetch "$seen_file" "$run_dir" || true
python3 "$HERE/atx.py" bwfetch "$seen_file" "$bw_file" || true
for f in "${pool_files[@]}"; do
  [[ -s "$f" ]] || echo '{"error":"not read","sources":[],"target":0,"search_max":0,"scanned_ids":[],"lots":[]}' > "$f"
done

ALLOWED_TOOLS="Read,Write,mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__tabs_close_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find"

batch_outputs=()
blocked=0
batch_no=0

# One Claude session per batch of at most BATCH_SIZE lots: Terapeak pages are
# large, and a single session for 40 lots ran out of room after 11.
run_batch() {  # run_batch <batch.json> <lot count> <where from>; appends to batch_outputs, sets blocked
  local batch_file="$1" count="$2" from="$3" n batch_out status
  batch_no=$(( batch_no + 1 ))
  n="$(printf '%02d' "$batch_no")"
  batch_out="$run_dir/output-$n.json"
  sed -e "s|{{OUTPUT_FILE}}|$batch_out|g" \
      -e "s|{{BATCH_FILE}}|$batch_file|g" \
      -e "s|{{LOT_COUNT}}|$count|g" \
      -e "s|{{LOT_SOURCES}}|$from|g" \
      "$HERE/prompt.md" > "$run_dir/prompt-$n.md"
  log "batch $n: $count lots from $from"
  set +e
  ( cd "$run_dir" && timeout "$BATCH_TIMEOUT" claude -p --chrome \
      --model "$MODEL" \
      --allowedTools "$ALLOWED_TOOLS" \
      --output-format json \
      "$(cat "$run_dir/prompt-$n.md")" > "$run_dir/claude-$n.json" 2>> "$log_file" )
  status=$?
  set -e
  if [[ $status -ne 0 ]]; then
    log "batch $n: claude exited $status; see $log_file"
  fi
  if [[ -s "$run_dir/claude-$n.json" ]]; then
    python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("claude:", d.get("subtype"), "turns", d.get("num_turns"), "cost $%.2f" % (d.get("total_cost_usd") or 0)); r=d.get("result") or ""; print("reply:", r.strip().splitlines()[-1] if r.strip() else "")' "$run_dir/claude-$n.json" 2>/dev/null || true
  fi
  if [[ -s "$batch_out" ]] && python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$batch_out" 2>/dev/null; then
    batch_outputs+=("$batch_out")
    # eBay refusing searches will refuse the next batch too; stop and let a later run retry.
    if grep -qi 'ebay blocked' "$batch_out"; then
      log "batch $n reports eBay blocked; no more batches this run"
      blocked=1
    fi
  else
    log "batch $n wrote no usable output"
  fi
}

# Builds the scan output from every batch so far (facts from the fetched pools).
build_output() {  # build_output <file>
  python3 "$HERE/atx.py" merge "$1" "${batch_outputs[@]}" && python3 "$HERE/atx.py" finalize "$1" "${pool_files[@]}" >/dev/null
}

# How many lots of one pool pass the dashboard's rules so far (comps, bid under
# the max bid, profit over the floor). The dashboard scores them, stores nothing.
approved_count() {  # approved_count <source key>; BuyWander finds carry no source
  local partial="$run_dir/partial.json" answer
  (( ${#batch_outputs[@]} > 0 )) || { echo 0; return; }
  build_output "$partial" >/dev/null 2>&1 || { echo 0; return; }
  if answer="$(curl -sS --fail --max-time 60 -H "Authorization: Bearer $AGENT_TOKEN" -H "Content-Type: application/json" \
       --data-binary "@$partial" "$DASHBOARD_URL/api/buywander/screen" 2>/dev/null)"; then
    python3 -c 'import json,sys; print(sum(1 for a in json.loads(sys.argv[1]).get("approved", []) if (a.get("source") or "buywander") == sys.argv[2]))' "$answer" "$1"
  else
    # Dashboard cannot say: count every lot that found comps, which ends the search sooner, never later.
    python3 -c 'import json,sys; print(sum(1 for f in json.load(open(sys.argv[1]))["finds"] if (f.get("source") or "buywander") == sys.argv[2] and f["ebay"].get("median_sold")))' "$partial" "$1"
  fi
}

# Keep pricing a pool's lots, in its order, until its target are approved,
# the lots run out, or its search limit is reached.
run_pool() {  # run_pool <source key> <pool.json> <name>
  local kind="$1" pool="$2" name="$3" target search_max total offset=0 approved=0 count batch_file got from
  read -r target search_max total < <(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(int(d.get("target") or 0), int(d.get("search_max") or 0), len(d.get("lots", [])))' "$pool" 2>/dev/null || echo "0 0 0")
  log "$name: want $target approved lots; $total new lots to draw on, at most $search_max searched"
  while (( approved < target && offset < total && offset < search_max && blocked == 0 )); do
    # About one lot in four passes, so look up three for each one still wanted.
    count=$(( (target - approved) * 3 ))
    (( count > BATCH_SIZE )) && count="$BATCH_SIZE"
    (( count > search_max - offset )) && count=$(( search_max - offset ))
    batch_file="$run_dir/batch-$(printf '%02d' $(( batch_no + 1 ))).json"
    read -r got from < <(python3 "$HERE/atx.py" batch "$pool" "$offset" "$count" "$batch_file")
    (( got > 0 )) || break
    run_batch "$batch_file" "$got" "$from"
    offset=$(( offset + got ))
    approved="$(approved_count "$kind")"
    log "$name: $approved of $target approved after $offset lots"
  done
}

run_pool atx_ogden "$ogden_file" "ATX Ogden"
run_pool buywander "$bw_file" "BuyWander"
run_pool atx_slc "$slc_file" "ATX Salt Lake"

if (( ${#batch_outputs[@]} > 0 )); then
  build_output "$out_file" || log "could not build the output"
fi

if [[ ! -s "$out_file" ]]; then
  log "no output file written ($out_file); nothing to post"
  exit 1
fi
if ! python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$out_file" 2>/dev/null; then
  log "output is not valid JSON: $out_file"
  exit 1
fi

if [[ $DRY -eq 1 ]]; then
  log "dry run; not posting. Output:"
  cat "$out_file"
  exit 0
fi

log "posting to $DASHBOARD_URL/api/buywander/runs"
response="$(curl -sS --max-time 120 -w '\n%{http_code}' \
  -H "Authorization: Bearer $AGENT_TOKEN" -H "Content-Type: application/json" \
  --data-binary "@$out_file" "$DASHBOARD_URL/api/buywander/runs")"
code="${response##*$'\n'}"
body="${response%$'\n'*}"
if [[ "$code" != "201" ]]; then
  log "dashboard answered $code: $body"
  exit 1
fi
python3 -c 'import json,sys; d=json.loads(sys.argv[1]); n=d.get("notify",{}); print("stored run", d.get("id"), "finds", len(d.get("finds",[])), "new", d.get("new_count"), "| push:", "sent" if n.get("sent") else ("not sent" + (": "+n["error"] if n.get("error") else " (no priced finds)")))' "$body"

# Keep the last few run directories for debugging.
ls -1dt "$RUNS_DIR"/*/ 2>/dev/null | tail -n +$((KEEP_RUNS + 1)) | xargs -r rm -rf
log "done"
