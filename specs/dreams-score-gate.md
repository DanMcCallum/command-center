# PRD: DREAMS Score Gate (independent judge, headline and description scored separately)

**Status:** Implemented (2026-10-09)
**Date:** 2026-10-09
**Supersedes:** [dreams-validation.md](dreams-validation.md) (the inline self-audit with Pass/Weak/Missing verdicts)

## Introduction

The 2026-07 DREAMS loop had the generator grade its own copy. On 2026-10-09 the latest Fairplay ad carried an all-Pass `dreams-review.md`, yet an independent judge scored its seven headlines 6 to 8 out of 10 and its descriptions 7 to 8. Self-grading does not find what the writer cannot see in their own copy, and the headline, which decides whether the description is ever read, was graded as a footnote to it.

This feature replaces the self-audit with an **independent judge session**: a fresh, tool-less `claude -p` run per platform that sees only the DREAMS rubric, the platform's caps and buyer profile, and the copy. It scores the **headline and the description separately, 1 to 10 each**, with per-category scores and coaching suggestions. **Both must score 9 or higher** on every platform. Anything under 9 is rejected and sent back for revision with the judge's suggestions, first inside the generator's own session, then (as a safety net) by the worker, which re-queues the task as a `REVISION REQUESTED`.

Decisions locked with the operator (from the goal statement):
- The headline is scored on its own, through the DREAMS framework, and needs 9 or higher.
- Scoring happens in a separate Claude session, not in the generator's head.
- Headline and description are scored separately; if either is under 9 the ad is rejected and regenerated with the suggestions.

Assumptions made in the build (the operator can change any of them by editing one constant):
- Threshold 9/10, judge model `opus`, generator-side limit of 4 gate runs per session, worker-side limit of 2 regenerations before the failure is surfaced as `[DREAMS GATE FAILED]` in `needs_review`. The task is never dropped or completed silently.

## Goals

- No ad reaches `needs_review` as "passing" unless an independent judge scored every headline and every description at 9 or higher.
- The judge's suggestions, not the generator's own opinion, drive each revision; only failing parts are rewritten.
- The operator sees numeric scores per platform and per part, plus what remained unresolved, without opening the notes file.
- The gate is cheap enough to run every time (about a dollar and a minute for seven platforms) and testable offline (no API spend) with a stub judge.

## User Stories

### US-001: Standalone scorer
**Description:** As the operator, I want one command that scores one platform's ad file the way a seasoned land seller would, independently of whoever wrote it.

`workers/dreams-score.sh <platform_key> <ad-file.md> [--out <json>]`

**Acceptance Criteria:**
- [x] Extracts `## HEADLINE` and `## DESCRIPTION` bodies exactly as `workers/posting/parse-ad-output.ts` does (body runs to the next heading), strips the trailing `(Property: Nickname)` tag, and refuses files with a missing or empty section (exit 2).
- [x] Builds the judge prompt from `workers/dreams-judge-prompt.md` (scale, headline adaptation of the six categories, coaching rules), the rubric body of `.claude/skills/dreams-ad-review/SKILL.md`, and the platform's `headline_max`, `description_max`, `format`, and `buyer_profile` from `config/ad-platforms.json`.
- [x] Runs `claude -p --tools "" --output-format json --json-schema <schema>` in a fresh session (model `DREAMS_JUDGE_MODEL`, default `opus`; timeout `DREAMS_JUDGE_TIMEOUT`, default 300 s) and reads `.structured_output`.
- [x] Emits JSON with `headline` and `description` objects (`score`, `categories` D R E A M S, `strengths`, `weaknesses`, `suggestions`, `chars`, `pass`), `biggest_opportunity`, `threshold`, `pass`, judge model, session id, and cost.
- [x] Exit 0 when both parts reach `DREAMS_THRESHOLD` (default 9), 1 when either is under, 2 when it could not score.

### US-002: Gate over an output directory
**Description:** As the generator or the worker, I want one call that scores every platform in an output directory in parallel and tells me pass or fail.

`workers/dreams-gate.sh <output_dir> [platform_key ...]` and `workers/dreams-gate.sh --feedback <output_dir>`

**Acceptance Criteria:**
- [x] With no platform list, scores every `<key>.md` in the directory that has a `## HEADLINE` section and a config entry (so `README.md`, `dreams-review.md`, `photo-shot-list.md` are skipped).
- [x] Runs scorers in parallel (`DREAMS_MAX_PARALLEL`, default 8), merges into `<output_dir>/dreams-scores.json` (`scored_at`, `judge_model`, `threshold`, `platforms`, `errors`, `pass`, `failing`).
- [x] A platform subset re-run replaces only those platforms' scores; the rest keep their previous scores, so the generator re-scores only what it changed.
- [x] Prints a markdown table (Platform, Headline x/10, Description x/10, PASS/FAIL) and a `RESULT:` line; exit 0 all pass, 1 any fail, 2 any error or nothing to score.
- [x] `--feedback` prints the regeneration brief from the scores file: failing platforms only, failing parts only, each with score, per-category scores, weaknesses, and the judge's suggestions.

### US-003: Generator uses the gate (workflow Step 6 rewrite)
**Description:** As the operator, I want the generator to loop on the independent judge's verdict instead of its own.

Edit `~/.claude/commands/generate-ad.md` (backup: `workers/workspace/notes/generate-ad.md.bak-2026-10-09`).

**Acceptance Criteria:**
- [x] Step 6 replaced: write the real platform files first (tag included; the judge strips it), run `workers/dreams-gate.sh "$OUTPUT_DIR"`, read `dreams-scores.json`, revise **only failing parts** (a failing headline does not touch a passing description and vice versa) from the judge's suggestions in the operator's voice, re-run the gate for revised platforms only, repeat until pass or 4 gate runs.
- [x] Conditional suggestions ("if the lot has legal access, say so") may only be acted on when the metadata holds the fact; otherwise logged as unresolvable. Precedence: judge suggestions override anti-slop, voice, and headline-craft style rules; caps, the length window, no invented facts, nickname-tag rules, and no em dashes are absolute.
- [x] Judge errors (exit 2) are retried once per platform and then logged; the platform counts as not passing.
- [x] After 4 failing runs: keep the highest-scoring version of each failing part, prefix the README title and `claudeNotes` with `[DREAMS GATE FAILED]`, list each failing part in `dreams-review.md`.
- [x] Output: README Variants table has `DREAMS headline` and `DREAMS description` score columns; each platform file's `## DREAMS` line carries both scores; `dreams-review.md` carries the gate statement, runs used (`N/4`), result, per-platform scores with per-category numbers, `## Gate failures`, `## Run history`; `notes.md` logs each run as `## DREAMS gate: run <N>` with what was changed and why.
- [x] Steps 3, 3L and 4b updated so the nickname tag is written on every file write (the judge strips it) instead of "only after the final cycle".

### US-004: Worker safety net (reject and re-queue)
**Description:** As the operator, I want a finished ad re-scored by a judge the generator did not control, and sent back automatically when it fails.

Edit `workers/run-worker.sh`.

**Acceptance Criteria:**
- [x] After a successful run of a task whose `slashCommand` is in `DREAMS_GATE_COMMANDS` (default `generate-ad`), the worker runs `workers/dreams-gate.sh "$OUTPUT_DIR"` (timeout `DREAMS_GATE_TIMEOUT`, default 240 s).
- [x] Pass: `claudeNotes` is prefixed `[DREAMS gate PASS]`, task goes to `needs_review` as before.
- [x] Fail with regenerations left (`DREAMS_GATE_MAX_REGENERATIONS`, default 2): task is set back to `pending` with `claudeNotes = "[REVISION REQUESTED] [DREAMS gate attempt N/M] " + feedback`, keeping `completionFile`. The existing revision path feeds that block to the same Claude session (`--resume`) on the next cron run; the attempt counter is parsed from the note at worker start, so no task field was added.
- [x] Fail with none left: task goes to `needs_review` with `claudeNotes` prefixed `[DREAMS GATE FAILED after M regenerations]` plus the gate table.
- [x] Gate error (exit 2) or missing script: fail open to `needs_review` with a `[DREAMS gate could not run ...]` or `[DREAMS gate skipped ...]` prefix, never a silent pass.
- [x] Verified end to end against a `next dev -p 3001` dashboard with a stub `claude` (fail, fail, surfaced failure, then pass), temp task deleted afterwards.

### US-005: Offline tests and docs
**Acceptance Criteria:**
- [x] `workers/dreams-gate.test.sh`: 31 checks with a stub `claude` on PATH (extraction, tag stripping, independent headline/description gating, configurable threshold, error exits, discovery, merge, subset re-run, feedback, pass, judge error, empty directory). No API calls.
- [x] `specs/specs.md` feature-log entry; `specs/readme.md` section 5.5 and section 7 updated; `AGENTS.md` note; this PRD; `dreams-validation.md` header marked superseded.

## Non-Goals

- No dashboard UI for scores. `dreams-scores.json` and `dreams-review.md` are the surface; a future dashboard column can read the JSON.
- No change to the posting pipeline. `parse-ad-output.ts` already ignores the `## DREAMS` section.
- No change to the rubric file `SKILL.md`. The headline adaptation of the six categories lives in `workers/dreams-judge-prompt.md`.
- No automatic loop beyond the worker's two regenerations. A third failure is a human decision.

## Technical Considerations

- **Judge isolation:** `--tools ""` so the judge cannot read notes, metadata, or the corpus; the prompt is piped on stdin (a `--tools ""` flag swallows a positional prompt). Structured output comes back in `.structured_output` of the `--output-format json` result.
- **PATH:** the scripts append `~/.local/bin` (where `claude` lives) instead of prepending, so a stub `claude` earlier on PATH wins in tests and cron's bare PATH still works.
- **Variance:** the same copy can move a point between judge runs. The generator-side loop and the worker-side re-score are deliberately separate sessions; expect occasional disagreement near the threshold, which is the reason for the two worker regenerations instead of one.
- **Cost and time:** a seven-platform gate run was 50 s and about $1.12 with the opus judge on 2026-10-09. Worst case per task: 4 generator runs plus 1 worker run, times up to 3 worker cycles.
- **Calibration note:** on 2026-10-09 the live Fairplay ad (task-1790275652160-rlxk9l) scored headlines 6 to 8 and descriptions 7 to 8 under the opus judge; haiku scored the same landmodo headline 4. Keep the judge on opus.
- **Lock budget:** the worker-side gate runs inside the cron lock after the generator's 30-minute `timeout`. Its default 4-minute ceiling keeps `TIMEOUT_SECONDS` plus the gate under the 35-minute stale-lock threshold, so a parallel cron run cannot reclaim the lock mid-gate. A generator that hits its full 30 minutes exits 124 and never reaches the gate.
