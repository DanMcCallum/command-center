#!/usr/bin/env bash
# BuyWander and ATX nightly deal scan, invoked by cron at 5pm Mountain.
#
# Two sources: ATX Auctions on HiBid (Ogden and Salt Lake City, local pickup)
# is read over plain HTTP by atx.py and priced first, each house up to its own
# cap (BUYWANDER_ATX_OGDEN_MAX, default 20; BUYWANDER_ATX_SLC_MAX, default 10;
# 0 turns a house off); BuyWander fills the rest of BUYWANDER_MAX_ITEMS.
#
# Runs `claude -p --chrome` with workers/buywander/prompt.md so Claude reads
# BuyWander and eBay Terapeak sold data inside the operator's own Chrome (already
# logged in), then posts the resulting JSON to the dashboard, which stores it,
# updates the seen list and emails the finds. See AGENTS.md ("BuyWander").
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
MAX_ITEMS="${BUYWANDER_MAX_ITEMS:-40}"         # lots priced per run, all sources (30 ATX + 10 BuyWander)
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
atx_file="$run_dir/atx.json"
prompt_file="$run_dir/prompt.md"
log_file="$run_dir/claude.log"

log "fetching seen ids from $DASHBOARD_URL"
if ! curl -sS --fail --max-time 30 -H "Authorization: Bearer $AGENT_TOKEN" \
     "$DASHBOARD_URL/api/buywander/seen" -o "$seen_file"; then
  log "seen list unavailable; treating every lot as new"
  echo '{"ids":[]}' > "$seen_file"
fi

log "reading ATX lots"
python3 "$HERE/atx.py" fetch "$seen_file" "$atx_file" || true
if [[ ! -s "$atx_file" ]]; then
  echo '{"error":"not read","sources":[],"max_total":0,"scanned_ids":[],"lots":[]}' > "$atx_file"
fi
# ATX slots this run: the sum of the houses' caps, never more than the overall max.
ATX_MAX="$(python3 -c 'import json,sys; print(int(json.load(open(sys.argv[1])).get("max_total") or 0))' "$atx_file" 2>/dev/null || echo 0)"
if (( ATX_MAX > MAX_ITEMS )); then ATX_MAX="$MAX_ITEMS"; fi
BW_MAX=$(( MAX_ITEMS - ATX_MAX ))

ALLOWED_TOOLS="Read,Write,mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__tabs_close_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find"

# One Claude session per batch of at most BATCH_SIZE lots: Terapeak pages are
# large, and a single session for 40 lots ran out of room after 11.
mapfile -t batches < <(python3 "$HERE/atx.py" split "$atx_file" "$run_dir" "$BATCH_SIZE" "$BW_MAX")
log "pricing up to $MAX_ITEMS lots ($ATX_MAX ATX, $BW_MAX BuyWander) in ${#batches[@]} batches of up to $BATCH_SIZE ($MODEL, ${BATCH_TIMEOUT}s each)"
batch_outputs=()
for batch_file in "${batches[@]}"; do
  n="$(basename "$batch_file" .json)"; n="${n#batch-}"
  batch_out="$run_dir/output-$n.json"
  read -r b_atx b_bw b_caps < <(python3 -c 'import json,sys; b=json.load(open(sys.argv[1])); a=sum(s["max"] for s in b["sources"]); print(a, b["bw_max"], (",_".join("%s_%d" % (s["label"], s["max"]) for s in b["sources"]) or "none").replace(" ", "_"))' "$batch_file")
  b_caps="${b_caps//_/ }"
  sed -e "s|{{OUTPUT_FILE}}|$batch_out|g" \
      -e "s|{{SEEN_FILE}}|$seen_file|g" \
      -e "s|{{ATX_FILE}}|$batch_file|g" \
      -e "s|{{ATX_MAX}}|$b_atx|g" \
      -e "s|{{ATX_CAPS}}|$b_caps|g" \
      -e "s|{{BW_MAX}}|$b_bw|g" \
      -e "s|{{MAX_ITEMS}}|$(( b_atx + b_bw ))|g" \
      "$HERE/prompt.md" > "$run_dir/prompt-$n.md"
  log "batch $n: ATX $b_caps, BuyWander $b_bw"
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
      log "batch $n reports eBay blocked; skipping the remaining batches"
      break
    fi
  else
    log "batch $n wrote no usable output"
  fi
done

if (( ${#batch_outputs[@]} > 0 )); then
  python3 "$HERE/atx.py" merge "$out_file" "${batch_outputs[@]}"
fi

if [[ ! -s "$out_file" ]]; then
  log "no output file written ($out_file); nothing to post"
  exit 1
fi
if ! python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$out_file" 2>/dev/null; then
  log "output is not valid JSON: $out_file"
  exit 1
fi

# ATX facts (price, bid, end time, url, buyer cost) come from the fetch, not
# from what the model copied; this also writes the ATX max bid into the note.
if ! python3 "$HERE/atx.py" finalize "$out_file" "$atx_file"; then
  log "could not merge the ATX lots into the output; posting it as written"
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
