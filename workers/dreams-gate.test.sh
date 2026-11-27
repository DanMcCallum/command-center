#!/usr/bin/env bash
# Offline tests for workers/dreams-score.sh and workers/dreams-gate.sh.
# A stub `claude` on PATH answers every judge call with scores taken from
# STUB_HEADLINE_SCORE / STUB_DESCRIPTION_SCORE, so no API calls are made.
#
#   workers/dreams-gate.test.sh
set -euo pipefail

WORKERS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$WORKERS_DIR/.." && pwd)"
SAMPLE_DIR="$PROJECT_ROOT/workers/workspace/outputs/task-1790275652160-rlxk9l"

TMP=$(mktemp -d /tmp/dreams-gate-test-XXXXXX)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/bin" "$TMP/out"

# --- Stub claude --------------------------------------------------------------
cat > "$TMP/bin/claude" <<'STUB'
#!/usr/bin/env bash
# Stub judge. Records the prompt it was given, answers with fixed scores.
PROMPT=$(cat)
printf '%s' "$PROMPT" > "${STUB_PROMPT_CAPTURE:-/dev/null}"
H="${STUB_HEADLINE_SCORE:-9}"; D="${STUB_DESCRIPTION_SCORE:-9}"
if [[ "${STUB_FAIL:-0}" == "1" ]]; then echo "stub: simulated judge failure" >&2; exit 1; fi
cat <<EOF
{"type":"result","subtype":"success","is_error":false,"session_id":"stub-session","total_cost_usd":0.01,
 "result":"{}",
 "structured_output":{
   "headline":{"score":$H,"categories":{"D":$H,"R":$H,"E":$H,"A":$H,"M":$H,"S":$H},
     "strengths":["stub strength"],"weaknesses":["stub headline weakness"],"suggestions":["stub headline suggestion"]},
   "description":{"score":$D,"categories":{"D":$D,"R":$D,"E":$D,"A":$D,"M":$D,"S":$D},
     "strengths":["stub strength"],"weaknesses":["stub description weakness"],"suggestions":["stub description suggestion"]},
   "biggest_opportunity":"stub opportunity"}}
EOF
STUB
chmod +x "$TMP/bin/claude"
export PATH="$TMP/bin:$PATH"

PASS=0; FAIL=0
check() {  # check <name> <condition...>
  local name="$1"; shift
  if "$@"; then PASS=$((PASS+1)); echo "ok   $name"; else FAIL=$((FAIL+1)); echo "FAIL $name"; fi
}

cp "$SAMPLE_DIR"/landmodo.md "$SAMPLE_DIR"/land_com.md "$SAMPLE_DIR"/README.md "$TMP/out/"

# 1. Scorer extracts the right copy and strips the nickname tag ---------------
export STUB_PROMPT_CAPTURE="$TMP/prompt.txt"
code=0; STUB_HEADLINE_SCORE=9 STUB_DESCRIPTION_SCORE=9 \
  "$WORKERS_DIR/dreams-score.sh" landmodo "$TMP/out/landmodo.md" --out "$TMP/landmodo.json" >/dev/null || code=$?
check "scorer exits 0 on a pass" test "$code" -eq 0
check "prompt carries the rubric" grep -q "Destination Vision" "$TMP/prompt.txt"
check "prompt carries the platform cap" grep -q "Headline cap: 60 characters" "$TMP/prompt.txt"
check "prompt carries the headline" grep -q "1 Ac Fairplay CO. Wooded Ridge" "$TMP/prompt.txt"
check "prompt carries the description body" grep -q "Picture a wooded acre" "$TMP/prompt.txt"
check "nickname tag is stripped before grading" bash -c '! grep -q "(Property: Timber Park)" "$1"' _ "$TMP/prompt.txt"
check "prompt excludes the Why-this-angle section" bash -c '! grep -q "First-time buyer angle" "$1"' _ "$TMP/prompt.txt"
check "scorer output has pass=true" bash -c 'jq -e ".pass == true and .headline.pass and .description.pass" "$1" >/dev/null' _ "$TMP/landmodo.json"
unset STUB_PROMPT_CAPTURE

# 2. Headline and description are gated independently --------------------------
code=0; STUB_HEADLINE_SCORE=8 STUB_DESCRIPTION_SCORE=10 \
  "$WORKERS_DIR/dreams-score.sh" landmodo "$TMP/out/landmodo.md" --out "$TMP/h8.json" >/dev/null || code=$?
check "headline 8 fails the gate even with description 10" test "$code" -eq 1
check "headline part marked fail, description pass" bash -c 'jq -e ".headline.pass == false and .description.pass == true" "$1" >/dev/null' _ "$TMP/h8.json"
code=0; STUB_HEADLINE_SCORE=10 STUB_DESCRIPTION_SCORE=8 \
  "$WORKERS_DIR/dreams-score.sh" landmodo "$TMP/out/landmodo.md" >/dev/null || code=$?
check "description 8 fails the gate even with headline 10" test "$code" -eq 1
code=0; DREAMS_THRESHOLD=8 STUB_HEADLINE_SCORE=8 STUB_DESCRIPTION_SCORE=8 \
  "$WORKERS_DIR/dreams-score.sh" landmodo "$TMP/out/landmodo.md" >/dev/null || code=$?
check "threshold is configurable" test "$code" -eq 0

# 3. Scorer error paths ---------------------------------------------------------
code=0; "$WORKERS_DIR/dreams-score.sh" landmodo "$TMP/out/README.md" >/dev/null 2>&1 || code=$?
check "file without HEADLINE section exits 2" test "$code" -eq 2
code=0; "$WORKERS_DIR/dreams-score.sh" not_a_platform "$TMP/out/landmodo.md" >/dev/null 2>&1 || code=$?
check "unknown platform exits 2" test "$code" -eq 2
code=0; STUB_FAIL=1 "$WORKERS_DIR/dreams-score.sh" landmodo "$TMP/out/landmodo.md" >/dev/null 2>&1 || code=$?
check "judge failure exits 2" test "$code" -eq 2

# 4. Gate: discovery, merge, subset re-run, feedback ----------------------------
code=0; STUB_HEADLINE_SCORE=7 STUB_DESCRIPTION_SCORE=9 \
  "$WORKERS_DIR/dreams-gate.sh" "$TMP/out" > "$TMP/gate1.txt" || code=$?
check "gate exits 1 when a headline fails" test "$code" -eq 1
check "gate scored only the platform files (not README)" bash -c 'jq -e "(.platforms | keys) == [\"land_com\",\"landmodo\"]" "$1" >/dev/null' _ "$TMP/out/dreams-scores.json"
check "gate lists both platforms as failing" bash -c 'jq -e ".failing == [\"land_com\",\"landmodo\"] and .pass == false" "$1" >/dev/null' _ "$TMP/out/dreams-scores.json"
check "gate prints a table row per platform" bash -c 'test "$(grep -c "^| land" "$1")" -eq 2' _ "$TMP/gate1.txt"
check "gate prints RESULT: FAIL" grep -q "RESULT: FAIL (land_com, landmodo)" "$TMP/gate1.txt"

code=0; STUB_HEADLINE_SCORE=9 STUB_DESCRIPTION_SCORE=9 \
  "$WORKERS_DIR/dreams-gate.sh" "$TMP/out" landmodo > "$TMP/gate2.txt" || code=$?
check "subset re-run still fails while land_com is unscored-fail" test "$code" -eq 1
check "subset re-run updated landmodo only" bash -c 'jq -e ".platforms.landmodo.pass == true and .platforms.land_com.pass == false and .failing == [\"land_com\"]" "$1" >/dev/null' _ "$TMP/out/dreams-scores.json"

"$WORKERS_DIR/dreams-gate.sh" --feedback "$TMP/out" > "$TMP/feedback.txt"
check "feedback names only the failing platform" bash -c 'grep -q "^## land_com" "$1" && ! grep -q "^## landmodo" "$1"' _ "$TMP/feedback.txt"
check "feedback carries the judge suggestion" grep -q "Fix: stub headline suggestion" "$TMP/feedback.txt"
check "feedback omits the passing description part" bash -c '! grep -q "Description scored" "$1"' _ "$TMP/feedback.txt"

code=0; STUB_HEADLINE_SCORE=9 STUB_DESCRIPTION_SCORE=9 \
  "$WORKERS_DIR/dreams-gate.sh" "$TMP/out" land_com > "$TMP/gate3.txt" || code=$?
check "gate exits 0 once every part passes" test "$code" -eq 0
check "gate prints RESULT: PASS" grep -q "RESULT: PASS" "$TMP/gate3.txt"
check "scores file pass=true with empty failing list" bash -c 'jq -e ".pass == true and .failing == []" "$1" >/dev/null' _ "$TMP/out/dreams-scores.json"

code=0; STUB_FAIL=1 "$WORKERS_DIR/dreams-gate.sh" "$TMP/out" landmodo > "$TMP/gate4.txt" 2>&1 || code=$?
check "gate exits 2 when the judge errors" test "$code" -eq 2
check "gate records the error per platform" bash -c 'jq -e ".errors[0].platform == \"landmodo\" and .pass == false" "$1" >/dev/null' _ "$TMP/out/dreams-scores.json"

code=0; "$WORKERS_DIR/dreams-gate.sh" "$TMP" >/dev/null 2>&1 || code=$?
check "gate exits 2 with nothing to score" test "$code" -eq 2

echo
echo "passed $PASS, failed $FAIL"
[[ $FAIL -eq 0 ]]
