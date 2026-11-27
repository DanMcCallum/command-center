# Land ad pipeline: now

## Last session
2026-10-19 01:35 (2026-10-19-0135-103200e5.md): Daniel asked for a plan and an unattended Ralph loop to move the land-ad-pipeline dashboard onto the investor's own Mac, Windows, or Linux machine, and to post ads through Claude in Chrome instead of the Playwright Node poster, still triggered from the Command Center Publish buttons. The session wrote PRD-08 (local Command Center across three OSes) and PRD-09 (publishing through Claude in Chrome), recorded two future to-dos in docs/TODO.md (automatic posting, and a step-by-step posting log in the dashboard), and rewrote PRD/PROMPT.md for phase 2. It then started a background Ralph driver with up to 20 iterations, one story per fresh claude -p run that commits when done. At the last report, seven of eleven stories were committed: US-070 Node workflow runner, US-071 Node worker with bash reduced to wrappers, US-072 built-in scheduler and platform-aware setup:server, US-073 cross-platform audit, US-080 Chrome posting recipes for Landmodo and Land.com, US-081 publish-ad workflow and --job mode, and US-082 the run-publish.mjs runner. Iteration 8 had just started on US-083 (dashboard chrome mode and Publish button spawn). Still open: US-083 through US-086 (stage scripts, docs and legacy agent, fresh-clone verification), the driver monitors still armed, the Windows absolute-path allowlist rule unverified on a real Windows machine, and Windows behaviour covered only by tests with an injected platform. A tool allowlist written in the PRD (a scoped Write rule) did not work on this CLI version and was replaced with an Edit scope, verified with a haiku smoke run.

## Yesterday
(no sessions yesterday)

## Where we are
- The north star has not been written yet. It still has its TODO marker, so no agent work will be proposed until it is.
- Session 2026-10-19 (in ~/claude/land-ad-pipeline): wrote PRD-08 (local Command Center on macOS, Windows and Linux) and PRD-09 (publishing through Claude in Chrome, still started from the Publish buttons). Recorded automatic posting and a step-by-step posting log as future to-dos in docs/TODO.md. Started a Ralph loop capped at 20 iterations, one story per run.
- At the last report, 7 of 11 stories were committed (US-070 to US-073 and US-080 to US-082). Iteration 8 (US-083, dashboard chrome mode and Publish button spawn) was running.
- Still open: US-083 to US-086. Windows has only been checked with tests that fake the platform. The absolute-path allowlist rule has not been checked on Windows. The goal mentioned Tailscale, but the plan builds a dashboard that runs locally on the investor's machine. Nobody discussed that mismatch.
- Unknown: whether the Ralph loop has finished and how many stories are committed now.

## Next for Daniel
- Write fronts/land-ad-pipeline/north-star.md (see the open question below).
- Check how the Ralph driver ended (US-083 to US-086) in ~/claude/land-ad-pipeline.

## Candidate agent work
(none until the north star is written)

## Open questions
- Please write the north star for this front. These prompts may help: (1) Who is the land-ad-pipeline for: you, an outside investor running it on their own Mac, Windows or Linux machine, or both? How does it relate to the command-center posters? (2) What finished state would you recognize: for example, a fresh clone on a Windows laptop that publishes to Landmodo and Land.com through Claude in Chrome from the Publish button, by a certain date? Should remote access (Tailscale) be part of that, or only a local dashboard? (3) What must an agent never touch: live marketplace accounts, real listings, the command-center production dashboard on port 3000, pushing to the private GitHub repo?

## Answers from Daniel
(none yet)
