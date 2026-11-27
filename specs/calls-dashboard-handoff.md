# Goal: move the followupdominator dashboard into the command center

You are picking up a Ralph loop in `~/claude/command-center` (the Next.js command center, on `main`). The sibling repo `~/claude/followupdominator` is a Python/FastAPI call-tracking service (Dialpad webhook in, Investment Dominator CRM tasks out) that today also serves its own operator dashboard at `https://calls.ownaloha.land` behind a shared password. The goal is to **re-home that operator dashboard inside the command center** so the operator uses one UI behind Cloudflare Access, while the Python service keeps doing what only it can do: receive the Dialpad webhook, run its durable queue and seven background loops, and talk to Investment Dominator.

Read first, in this order: `specs/readme.md` and `specs/specs.md` (command center core and feature log), `AGENTS.md` (repo rules), `specs/fronts.md` (the most recent feature, same shape you will follow), then in followupdominator `README.md`, `design_patterns.md` (sections 4, 7, 11, 12), `DEPLOY.md`, `hardening_todo.md`, and `app/dashboard.py` and `app/webhook_receiver.py` end to end.

## Target architecture (decided, do not relitigate)

1. **followupdominator exposes a JSON API** under `/api/v1/*`, guarded by a bearer token (`CALLS_API_TOKEN` in `.credentials/dashboard.env`, hex, 32 bytes). Every piece of data or action the HTML dashboard uses today gets an endpoint. The existing HTML pages stay untouched and keep working until cutover; the new API reuses the same service functions (`DashboardDeps`, `CallLookupService`, the note choke point in `/notes`), never duplicates logic.
2. **The command center gets a `/calls` section.** Next.js server routes under `dashboard/app/api/calls/*` proxy to the Python API on `http://127.0.0.1:8100` with the token read via `readProjectEnvVar('CALLS_API_TOKEN')` (root `.env.local`; mirror the same value in both repos). The token never reaches a client component. Pages are client components that fetch those routes, like `/fronts` does.
3. **Call pops stay real-time.** `GET /api/calls/events` in the command center is a streaming route handler that re-emits the Python SSE stream (`/events`) with heartbeats, and the `/calls` page reconnects and re-fetches `/calls/recent` on every (re)connect, exactly as the Python client does now (design_patterns.md section 11). This must work through the Cloudflare tunnel at `dashboard.ownaloha.land`; it is the riskiest piece, so it is built and measured early (US order below).
4. **Cutover is a config flip, not a code deletion.** When the operator signs off, nginx stops routing anything but `/webhook/dialpad` and `/healthz` on `calls.ownaloha.land` (a prepared config in `deploy/`; applying it needs sudo, so it is an operator step). The Python HTML dashboard is removed in a later loop, not this one.

## Hard rules

- **Port 3000 is production.** Develop against `npx next dev -p 3001` started with `DASHBOARD_URL=http://localhost:3001`; never restart 3000 yourself. Rebuild and restart of 3000 is an operator step (`npm run build`, then `fuser -k 3000/tcp` and relaunch `dashboard/start.sh`).
- **The Python service on 8100 is production.** Run your own copy on another port for development: `scripts/run_receiver_dev.py` (has `/dev/replay` to inject synthetic Dialpad events) or `scripts/run_service.py 8101` against a copied database. To restart the real one after a deploy: find the pid of `.venv/bin/python .../run_service.py` (never kill by pattern, never kill the bash parent), `kill <pid>`, wait for 8100 to free, relaunch with the exact `@reboot` crontab line (`crontab -l | grep run_service`). Restarting it is an operator-approved step; ask before doing it.
- **Investment Dominator writes are live.** The only record you may write to during testing is the labeled `[API TEST]` property 5693 (see `api_reference_investment_dominator.md` and command-center `AGENTS.md`). Every write is read back and diffed. Never create a task against a real contact.
- **Never run `git clean` in followupdominator.** The production SQLite database and `.credentials/` live inside the working tree.
- **Do not touch** `/webhook/dialpad`, the event worker, the outbox, the sweeper, or the sync job. `/healthz` stays public (an external uptime monitor pings it).
- **All command-center task writes go through `/api/tasks`.** No direct edits to `dashboard/data/*.json`.
- Secrets never appear in logs, test fixtures, commit messages, or API responses. Phone numbers and names from the real database never go into fixtures; synthesize them.
- Commit per story by explicit paths in each repo (the command-center tree has unrelated uncommitted operator files; leave them alone). End each commit message with `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>`.
- No em dashes anywhere.

## Ralph loop mechanics

The loop is a plain bash `while` loop that spawns a fresh `claude -p` per iteration with this file as the prompt (no plugin; the Ralph definition hook in `~/.claude/hooks/` is the only Ralph tooling on this box). Each iteration starts with an empty context, so the PRD and the progress log are the only memory.

- Write the PRD first as `specs/calls-dashboard.md` (`**Status:** Draft`, Introduction / Goals / User Stories with verifiable acceptance criteria / Non-Goals / Technical Considerations), using the story list below as the skeleton and refining it from what you find in the code. Each story must fit one context window and be ordered so nothing depends on a later story.
- Log every iteration to `progress-calls-dashboard.txt` at the command-center root (what was implemented, what was verified, learnings). Append-only.
- Each iteration: read the PRD and the progress log, pick the first unchecked story, implement it, run its tests, check the boxes, log, commit, exit. One story per iteration.
- Runner (operator starts it from the command-center root, in tmux):

  ```bash
  for i in $(seq 1 30); do
    grep -q "CALLS DASHBOARD COMPLETE" progress-calls-dashboard.txt 2>/dev/null && break
    FRONTS_SKIP=1 claude -p --model opus --dangerously-skip-permissions \
      "$(cat specs/calls-dashboard-handoff.md)" >> workers/logs/calls-loop.log 2>&1
  done
  ```

  `FRONTS_SKIP=1` keeps the loop's own sessions out of the fronts pipeline. The loop ends when an iteration appends the line `CALLS DASHBOARD COMPLETE` to the progress log, or after 30 iterations.
- Write `CALLS DASHBOARD COMPLETE` only when every story's boxes are checked except the explicitly operator-owned ones (nginx apply, production restarts, the manual test session).
- When blocked on something only the operator can answer (a credential, a sudo step, a design question the PRD does not settle), write the question at the top of the progress log under `## Questions for Daniel`, mark the story blocked, and move to the next story that does not depend on it.

## Story skeleton (refine, do not shrink)

**Phase A: recon and contract**
- US-001 Inventory the HTML dashboard: for every route in `app/dashboard.py` and the JSON routes in `webhook_receiver.py`, record inputs, the data it renders, the service calls it makes, and what writes to Investment Dominator. Output: `specs/calls-dashboard-inventory.md` (table) plus the PRD's Technical Considerations. Note which pages are read-only and which are the write choke points (`/notes`, `/attribute`, `/dial`, `/agents`).
- US-002 API token: `CALLS_API_TOKEN` read from `dashboard.env` in `app/config.py`, a `require_api_token(request)` dependency with constant-time comparison, 503 when unset (fail closed, mirror command-center `agent-auth.ts`). Tests: missing, wrong, right.

**Phase B: Python JSON API (one story per endpoint group, each with pytest coverage, each hermetic)**
- US-003 `GET /api/v1/calls/recent` and `GET /api/v1/events` (token via header or `?token=` for EventSource), same payloads as today.
- US-004 `GET /api/v1/contacts`, `/api/v1/properties`, `/api/v1/record/{table}/{id}`, `/api/v1/search?q=`.
- US-005 `GET /api/v1/tasks`, `GET /api/v1/ops` (the ops strip data as JSON), `GET /api/v1/agents`.
- US-006 Writes: `POST /api/v1/notes` (same idempotent `client_uuid` path as the form), `POST /api/v1/attribute`, `POST /api/v1/dial`, `POST /api/v1/agents`, `POST /api/v1/agents/delete`. Each returns the resulting record and the Investment Dominator outcome. Tests use the existing fake ID client from the test suite.
- US-007 OpenAPI stays disabled; add `docs/api-v1.md` in followupdominator documenting every endpoint with example payloads (this is what the command center is built against).

**Phase C: command center plumbing**
- US-008 `dashboard/lib/calls-client.ts`: typed server-side client (token, base URL, timeouts, error mapping), `dashboard/lib/calls-types.ts`, unit tests for the mappers with fixture payloads copied from `docs/api-v1.md`.
- US-009 Proxy routes under `dashboard/app/api/calls/*` for every endpoint; 502 with a plain message when the Python service is down; never forward the token to the browser.
- US-010 SSE relay `dashboard/app/api/calls/events/route.ts` (streaming Response, 15 s heartbeat, aborts upstream on client disconnect). Measure end-to-end pop latency through the tunnel with a synthetic event (see testing) before building any page that depends on it.

**Phase D: pages (each with "Verify changes work in browser" against 3001)**
- US-011 Nav item `Calls`; `/calls` page: recent calls list plus live pop panel fed by the SSE relay, reconnect and re-fetch behavior, ops strip at the top (color-coded like the Python one).
- US-012 Note form on the pop and on record detail (`/calls/record/[table]/[id]`): contact id, property id, note, status, follow-up date; shows the Investment Dominator task id that came back.
- US-013 `/calls/contacts`, `/calls/properties`, `/calls/tasks`, `/calls/search`.
- US-014 `/calls/attribute` (unknown caller to property nickname) and `/calls/dial` (pre-tag an outbound call).
- US-015 `/calls/agents` and `/calls/ops` drill-down.
- US-016 Link both ways: a task created from a call shows the call; the front `buyer-followup` registry description and cwdHints mention the calls section (one line in `config/fronts.json`).

**Phase E: cutover readiness**
- US-017 `deploy/nginx-calls-cutover.conf` in followupdominator: `calls.ownaloha.land` serves only `/webhook/dialpad` and `/healthz`, everything else 404; plus the `--uninstall`-style revert. Documented operator steps in `DEPLOY.md`.
- US-018 Feature log entry in `specs/specs.md`, `specs/readme.md` repo map and pages table, `AGENTS.md` notes (dev Python port, token mirroring, test recipe), PRD status to Implemented. followupdominator `README.md` architecture paragraph updated.

## Automated tests (every story cites the ones it adds)

- **Python:** `.venv/bin/python -m pytest -q` stays green (265 today) and `.venv/bin/ruff check app scripts tests` clean. New API tests are hermetic: they use the suite's existing fake Investment Dominator client and a temp SQLite database, cover auth (401/503), payload shape, idempotent note submission (same `client_uuid` twice creates one task), and that the HTML routes are unchanged.
- **Command center unit:** `cd dashboard && npx tsc --noEmit` clean and `npm test` (node test runner, `lib/*.test.ts`) green. New tests cover the calls client mappers and error mapping with fixture payloads; the two pre-existing `ebay-html.test.ts` failures are known and unrelated.
- **End to end, automated:** `workers/calls-e2e/run.sh` (new) that: starts the Python dev runner on 8101 with the replay endpoint and a scratch database, starts `next dev -p 3001` with `CALLS_API_URL=http://127.0.0.1:8101` and the test token, then drives headless Chromium (Playwright from `workers/posting/node_modules`, browse to `http://localhost:3001`, never `127.0.0.1`) through: login-free load of `/calls`, inject a synthetic inbound call via `/dev/replay`, assert a pop appears within 5 s, submit a note on it and assert the fake ID client recorded one task with that note, search for the synthetic contact, open its record, run attribute and dial, and confirm `/calls/ops` renders. The script prints pass/fail per step, tears everything down, and leaves no files behind. Same style as the Fronts browser verification recorded in `progress-fronts.txt`.
- **SSE through the tunnel (semi-automated):** a script that opens `https://dashboard.ownaloha.land/api/calls/events` with a Cloudflare Access service token (operator provides it or runs the script from a logged-in browser), triggers a synthetic event on the production service through a token-guarded `POST /api/v1/dev/ping` that emits a harmless `ping` frame (no database write), and reports the latency. Target under 3 s; record the number in the progress log.

## Manual integration test (operator session, scripted in `specs/calls-dashboard-manual-test.md`)

Written by the loop in US-018, run by the operator before cutover, results pasted into the PRD:

1. Open `https://dashboard.ownaloha.land/calls` on a laptop and on a phone; Access login works, ops strip is green.
2. Place a real inbound call to the business line from a known contact's phone: pop appears within 2 s on both devices, with the right contact and property.
3. Log a note from the pop with status Completed and a follow-up date: the Investment Dominator task appears on that contact within a minute (check in ID), and the pop shows the task id.
4. Let a call ring out unanswered: the missed-call task is auto-created in ID (unchanged behavior) and the call shows in `/calls` recent list.
5. Call from an unknown number, speak a property nickname: use `/calls/attribute` to bridge it; the record view now shows the property.
6. Use `/calls/dial` to pre-tag an outbound call, place it from Dialpad, confirm the tag lands on the call record.
7. Search by partial name and by phone fragment; open a contact and a property record; open `/calls/tasks` and `/calls/agents`.
8. Kill the browser tab mid-stream, reopen: the page rebuilds from `/calls/recent` and pops resume (reconnect path).
9. Stop the Python service for 30 s (operator does this): `/calls` shows a clear "call service unreachable" state and recovers on its own when it is back; `/healthz` went 503 and back.
10. Compare each new page against the old one at `calls.ownaloha.land` side by side; list any missing field in the PRD before cutover.

## Non-goals for this loop

- Removing the Python HTML dashboard or its password login (next loop, after a week on the new UI).
- Changing the Dialpad webhook, the queue, the loops, Investment Dominator write rules, backups, or alerts.
- Multi-user auth; Cloudflare Access remains the gate.
- Moving the service off the direct port: the webhook and SSE still need 443 on `calls.ownaloha.land`.

## Definition of done

Every story checked, both test suites green, the automated e2e script passes on a clean run, the SSE tunnel latency is recorded, the manual test document exists, the cutover nginx config and its revert are in `deploy/`, docs updated in both repos, and `## Questions for Daniel` in the progress log is either empty or lists only operator steps. Then append `CALLS DASHBOARD COMPLETE` to the progress log.
