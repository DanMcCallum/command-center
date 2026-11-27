# Skills

Reusable prompt fragments loaded by slash commands at runtime.

## `anti-slop.md`

Writing-quality enforcer. Catches AI-tells and weak phrasing. Loaded by `generate-ad` after the first draft, and used to self-critique + rewrite once before the output is finalized.

## `land-discovery-questions.md`

The fixed twelve-question script for the paid Land Business AI Assessment call (AI concierge practice, $999 rung). Loaded by the assessment-report workflow once it exists; until then, read it before the call.

## DREAMS review skills (in `.claude/skills/`, not here)

Claude Code skills, invoked by name in a session: `dreams-ad-review` (land listings) and `dreams-item-ad-review` (retail products: BuyWander lots on Facebook Marketplace, KSL and eBay; scores D R E A M S per headline and description, writes `dreams-review.md` in the task's output dir).
