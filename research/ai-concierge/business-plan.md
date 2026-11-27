# AI Concierge for Land Investors: a solo business plan

**Status:** draft v1, 2026-10-11, complete against all ten source episodes. Built from ten *Build With AI* episodes (see `podcast-playbook.md`)
and the systems already running in this repo.
**Owner:** Dan, operating alone, with the land business staying the primary income.
**Goal of this document:** a plan one person can start this week, with the first paying client inside
30 days and $6K to $10K a month of mostly recurring revenue inside 90 days, without a team, content
machine, or cold outreach.

---

## 1. The thesis in one paragraph

Corey Ganim's AI Concierge model is done-with-you consulting for non-technical owners: an intake form,
two 45-minute screen-share calls a month, async access between calls, and a client page that logs every
skill built, priced at $1,000 to $2,500 a month. He sells it to any local small business. The version
that fits you is narrower and stronger: sell it to **other land investors**, because you already run a
land business on exactly the AI operating system they wish they had. The command center, the voice
corpus, the DREAMS quality gate, the marketplace poster, the PATLive-to-CRM intake, the call tracker, and
the comps finder are not slides about what AI could do. They are a working business they can watch over
your shoulder. Nobody has to be convinced you understand their processes. You run the same ones.

## 2. Why this niche and not "local businesses"

| Corey's default | Your version | Why it is better for you |
| --- | --- | --- |
| Any non-technical SMB in his city | Land investors and small rural-land operators anywhere in the US | You can describe their Monday morning better than they can. Credibility is instant. |
| Local meetups at coworking spaces | The online communities land investors already live in, plus a monthly virtual screen-share session | The niche is national and already gathered. No venue, no travel. |
| Generic AI tools (email triage, scheduling) | Prescriptions pulled from your own stack: ad generation grounded in sold ads, independent copy judge, posting agent, lead intake to CRM, call attribution | Specific beats generic. The "what comes after quick wins" slide is literally things you have built. |
| Trust built from zero in person | Trust from shared vocabulary (APNs, mailers, Letter Ref, PATLive scripts, Investment Dominator quirks, Land.com caps) | Shared vocabulary is the fastest trust there is. |

The ideal client, adapted from the podcast's filter: a land investor or small rural-land brokerage with
one to ten people (owner plus VAs or a partner), roughly $500K to $5M in annual revenue or at least two
or three deals a month, non-technical, already paying for tools (a CRM, an answering service, a dialer,
mail house, listing sites) and already annoyed at how much of the week is manual. Solo beginners doing
one deal a quarter cannot pay for the retainer; help them for free only when they can refer you to
someone who can.

Second-ring targets once the first ring is working: title and closing companies you already work with,
rural real-estate agents and small brokerages, land-adjacent service businesses (surveyors, well and
septic contractors, HOA managers). Same offer, same ladder, prescriptions adjusted.

## 3. The offer ladder

Three rungs, each one sells the next. Prices are the podcast's rules applied to your position: your
proof is stronger than a beginner's, so start above the floor.

### Rung 1: Free Land Ops Mini Assessment (15 minutes plus a 10-minute follow-up)

- One conversation to find the single process that eats the most of their week.
- Between calls, rank their top three AI opportunities, pick the easiest one with real impact.
- Follow-up call: one prescription, one action plan. Roadmap only. Build nothing, install nothing.
- Close with two asks: the paid assessment, and a referral or testimonial either way.

### Rung 2: Land Business AI Assessment, $999, paid before the call

- 45-to-60-minute recorded discovery call using one standard question bank (section 5).
- Report: executive summary, impact-versus-effort matrix, three to seven prescriptions each tied to one
  of three outcomes (make more money, save time, raise quality), monthly tool cost, setup time, hours
  returned, a four-day quick-wins plan, a "what comes after quick wins" page, and a financial impact page
  computed from the hours and hourly value the owner stated on the call.
- 30-minute review call. The upsell to Rung 3 happens here, pointed at the major-projects page.
- Target: two hours of your time, about $500 an hour.

### Rung 3: AI Concierge for Land Investors, $1,500 a month to start

- Mandatory intake form before call one. No form, no call.
- Two 45-minute screen-share working calls a month, in the client's own Claude account. You direct,
  they click. They own every skill and context file.
- Call one is onboarding only: context files (about the business, brand voice, buyer voice, working
  preferences), connectors to their CRM and email, global instructions, a light check of what connected
  tools can see, two scheduled tasks. Say up front that nothing gets automated on call one.
- Every call after that runs Audit, Optimize, Automate on one process from their intake form.
- Async channel (Voxer or a dedicated Slack or text line, your pick) with a 12-business-hour reply
  promise. Expect low volume, answer fast.
- Client page (Notion) with quick links, engagement overview, open action items, and a call log whose
  most important line is "tools and skills built on this call." Updated within 24 hours of each call.
- Pricing rules: never below $1,000. Raise new-client pricing $250 to $500 after every close. Weekly
  cadence costs double. Extra ad-hoc calls are billed. Cap at four clients for the first six months and
  say so in the pitch; your land business is the reason for the cap and also the proof behind the offer.

### Rung 4, later, only when pulled: the install

Two or three concierge clients will eventually ask for your actual system rather than lessons. The
`land-ad-pipeline` repo was built for exactly that: an operator-agnostic install where nothing about you
ships in the code. Price it as a project ($3K to $5K setup plus the concierge retainer for operating it)
and do not offer it before month four. It is a different business (support, hosting, marketplace
sessions on their machines) and it will eat the margin that makes Rung 3 work if you start there.

## 4. What you are actually selling: a process catalogue

The podcast's AOA framework needs raw material: the client's manual processes. You already know the
land investor's list. Each row below is a process you have audited, optimized, and automated for
yourself; on a concierge call you walk the client through building their own version in their own
account.

| Process the client does by hand | What you built for yourself | Concierge call outcome |
| --- | --- | --- |
| Reading answering-service emails and typing seller details into the CRM | PATLive intake to Investment Dominator, comments plus Record Notes, every 5 minutes | A skill or scheduled task that parses their intake emails into their CRM, with a human check on unmatched refs |
| Writing six versions of the same land ad for six marketplaces | Ad Builder grounded in sold-ad corpus and a cleaned voice corpus, per-platform caps from config | Context files for their voice and their sold ads, then one ad-generation skill |
| Wondering if the ad is any good | DREAMS gate: an independent judge scoring headline and description separately, 9/10 to pass | A review skill with a fixed rubric so the owner stops being the only critic |
| Posting listings by hand on Land.com, Landmodo, Land Century, ParcelView, eBay | Playwright poster agent, publish jobs, review gate before anything goes live | Posting checklists and templates first; the agent itself is a Rung 4 conversation |
| Missed calls and unlogged ad responses | Call tracker with call pops, CRM write-back, nickname attribution | Call-note skill, missed-call follow-up task, attribution by property nickname |
| Pulling comps parcel by parcel | Comp finder over the county parcel layer | A comps workflow with the public data sources you already mapped |
| Filling closing packages and authorization letters | Scripted closing-package fill | Document-fill skill from a template plus a deal record |
| Cleaning call transcripts into a usable voice | clean-voice workflow | Same workflow, their calls |

The report's "what comes after quick wins" page should name these as major projects. That page is the
bridge from a $999 assessment to a retainer.

## 5. Fulfillment system, mapped onto the command center

Corey runs his back office on Claude skills. Yours already exists: a task queue, a Claude worker, and a
needs-review bin. Add one task family and three workflows and the concierge practice runs on the same
loop as the ads.

1. **Intake form.** JotForm or Tally, one form, required fields. Sections: business basics and deal
   volume; hours in versus on the business; the three biggest weekly time sinks and the one they would
   pay most to never do again; one or two repeatable processes in each of acquisition (mail, intake,
   offers), due diligence, disposition (ads, posting, buyer follow-up), closing, and bookkeeping; tool
   stack (CRM, dialer, answering service, mail house, listing sites, AI tools already paid for); team and
   who uses AI today; what they would do with ten reclaimed hours; what winning looks like in 90 days.
   Form submissions land in a private `clients/<slug>/intake.md` (gitignored like `voice/raw`).
2. **Discovery question bank.** One standard script for land investors, twelve questions, each asking
   for a number or an example, easiest first, uncomfortable last ("how many mailer responses went
   unanswered last month?", "what is an hour of your time worth?"). Save as
   `skills/land-discovery-questions.md`.
3. **`/assessment-report` workflow.** Input: call transcript (Dialpad export via the existing
   `voice/fetch-dialpad.sh`, or a Zoom or Fathom transcript pasted in). Output in the task's output dir:
   pain points with the owner's own numbers, researched prescriptions, impact and effort scores, the
   financial impact math, and a report in Markdown ready to drop into the slide template. Lands in
   needs-review; you edit, then present.
4. **`/concierge-post-call` workflow.** Input: call transcript. Output: three takeaways, action items for
   both sides, the "built on this call" list, a recap email draft in your voice, and a Notion-ready call
   log block. Review gate on, then paste and send. Target: under five minutes of admin per call.
5. **`/mini-assessment-prep`.** Input: the 15-minute call notes. Output: the ranked top three, the one
   prescription with a one-paragraph action plan, and the follow-up text.
6. **Client page.** Notion template with the sections from section 3. Mirror the call log into
   `clients/<slug>/calls/` so the worker can read history on the next call.
7. **Knowledge base for the practice.** The *Build With AI* transcripts from `bwai-transcripts` plus
   `podcast-playbook.md` become a `skills/concierge-playbook.md` the workflows load, the same way
   `anti-slop.md` is loaded today.

Everything above is small: three workflow files, one skill file, one gitignored directory, no dashboard
changes to start. A "Clients" tab in the dashboard is a nice-to-have for month three.

## 6. How to get clients: the 90-day plan

The podcast's answer, repeated across episodes: no content, no cold outreach, no ads. Warm list, one
text, free mini assessment, referral on every no. Adapted for a national niche.

### Week 1: assets and list

- **Proof asset.** Record a ten-minute screen share of your own operation: a property goes into the Ad
  Builder, ads come out in your voice, the DREAMS judge scores them, a publish job posts to a marketplace,
  a PATLive email becomes a CRM note. No jargon, no code on screen. This video is your meetup talk, your
  mini-assessment opener, and your proposal attachment.
- **List of fifty.** Land investors you know from masterminds, Facebook groups, podcasts you have been on
  or listened to, people you have bought from or sold to, your title company contacts, your mail house
  rep, your answering-service rep, local REIA members. Spreadsheet: name, how you know them, deal volume
  guess, qualified yes or no.
- **Text script.** Short, personal, one ask. In your words, roughly: you have spent the year running your
  land business on Claude and the time savings are real; you are opening one more free 15-minute "land
  ops" assessment this month; you will find one process that is eating their week and prescribe one fix;
  worst case they learn something; are they in. Send ten in week one.
- **Referral reply.** Every no, no-reply, and finished assessment gets the same ask: two land investors
  who want help with AI.

### Weeks 2 to 4: run the ladder

- Hold the mini assessments. Deliver the one prescription. Offer the $999 assessment and ask for the
  referral in the same message.
- Target by day 30: twenty texts sent, eight to ten mini assessments, two to three paid assessments,
  one concierge client at $1,500.

### Month 2: the recurring session

- Start a monthly one-hour virtual "AI for Land Investors" screen-share session. Fixed date (last
  Thursday), free, registration link so you capture contacts. Fifteen to twenty minutes of teaching one
  concrete thing (how a skill turns a mailer response into a CRM note), then open screen-share Q&A, then a
  60-second call to action for the paid assessment. Text every attendee within 24 hours.
- **Co-host with an audience owner.** A land-investing group admin, a podcast host, a course community
  leader, or the vendor rep whose users are your buyers. You bring the material and the demo, they
  bring the people. One partner with a few thousand members fills the room.
- Post the value-first question (what is the one task you wish AI handled in your land business?) in
  five to ten land-investing groups, event link in the comments.
- **Referral partners (the podcast's S tier).** The vendors and professionals who already serve land
  investors and get asked about AI every week: your Investment Dominator contact, the PATLive and mail
  house reps, the title and closing companies you work with, land-investing course communities, a land
  CPA. The offer to them: "when your customer asks about AI, send them to me; I will keep you in the loop
  on every one and give you ten percent of anything that closes." They mostly do it to have an answer.
  Over-communicate on every referred lead or the referrals stop.
- **Borrowed audiences.** Guest on land-investing podcasts and YouTube channels and offer a 45-minute
  workshop inside someone else's paid community. The pitch to the host is content for them, the demo is
  the proof video, the call to action is the free mini assessment.

### Month 3: compound

- Two to four concierge clients. Every review call ends with the retainer pitch; every retainer call
  ends with a referral ask. Raise the price on the next new client after each close.
- First case study written from a client's Notion ledger (with permission): hours returned, what was
  built, in their words.
- Decide on second-ring targets (title companies, agents) based on who the referrals turn out to be.

### Time budget alongside the land business

| Activity | Hours per week |
| --- | --- |
| Outreach texts, referral asks, follow-ups | 2 |
| Mini assessments (two a week) | 1 |
| Paid assessment (one every two weeks, two hours each) | 1 |
| Concierge calls at four clients (eight calls a month) | 1.5 |
| Post-call admin with the workflows | 0.5 |
| Monthly session plus prep, averaged | 1 |
| **Total** | **about 7** |

## 7. How to approach people and what to say

You said this is the part you do not know. The podcast's answer is unglamorous: lead with their
process, not with AI, and let the offer be small enough to say yes to.

- **Open with a question about their week, not a pitch.** "What is the one thing in your land business
  you would pay to never do again?" is the whole opener. Everyone has an answer and it is the start of
  the mini assessment.
- **Position as the technical translator, not the AI guy.** They do not need another top-ten-tools list.
  They need someone to say "this specific thing you do every Tuesday can be a scheduled task, here is how
  I do mine."
- **Show, do not explain.** Ten minutes of your own command center answers every "does this really
  work" before it is asked. Nobody else pitching AI to land investors can screen-share a live business.
- **Make the first yes free and bounded.** Fifteen minutes, one prescription, no build. The boundary is
  what makes the paid offer the natural next step rather than a bait and switch.
- **Quantify in their words.** On every call: how many hours, how many deals, what is your hour worth.
  The ROI page writes itself and cannot be argued with.
- **The retainer pitch is a sentence.** "The report tells you what. If you want someone beside you
  twice a month while you build it in your own account, that is what I do for a few land investors at a
  time; I have room for one more right now." Then the cap, the price, the start date.
- **Pitch the people who already pay you attention first.** Corey's first concierge clients were
  existing contacts who leaned in when he described what he was doing. Yours are the investors who have
  already asked how you post to seven sites in an hour.
- **Objections you will hear, and the honest answer** (adapted from episode 172 to a land investor):
  - *"Can't I just use Claude myself?"* You can, the same way you could do your own closing documents.
    You pay a title company because they know the steps and you do not want to learn them. Same here.
  - *"I tried ChatGPT and it wrote garbage ads."* So did mine, until the ads were grounded in sold
    listings and my own call transcripts and a second model judged them. Tools are not the problem;
    skipping the audit is.
  - *"My county / my niche is different."* Every land business runs on mail, intake, due diligence,
    offers, listing, buyer follow-up, and closing. We map yours; we do not install a template.
  - *"Too expensive."* Ask what their hour is worth and how many hours the process costs. If the retainer
    buys back five hours a week, doing nothing is the expensive option.
  - *"No time right now."* Not having time is the thing being fixed. That is the whole engagement.
  - *"I don't want to replace my VA."* We automate tasks, not roles. The VA stops copy-typing PATLive
    emails and starts doing the work you actually hired them for.
  - *"Let me think about it."* Fine, and every week of waiting is another week of the same manual hours.
    The first step costs under a thousand dollars and tells you where the leverage is.

### The one-page proposal

Send after the review call, not before the mini assessment. Sections: the outcome they named on the
intake form; cadence (two 45-minute calls a month, async channel, client page updated within 24 hours);
what they own (everything, in their accounts); what is out of scope (ad-hoc calls, custom builds, done-
for-you); price and the cap; start date and the intake form link. Invoice via Stripe before call one.

## 8. The numbers

| Milestone | Recurring | One-time | Monthly total |
| --- | --- | --- | --- |
| Day 30: 1 concierge at $1,500, 2 assessments | $1,500 | $2,000 | $3,500 |
| Day 60: 2 concierge (1,500 and 1,750), 2 assessments | $3,250 | $2,000 | $5,250 |
| Day 90: 4 concierge (1,500, 1,750, 2,000, 2,250), 2 assessments | $7,500 | $2,000 | $9,500 |
| Month 6: 4 concierge after one raise cycle, plus 2 assessments | $8,500 | $2,000 | $10,500 |

Costs: Claude subscription, Notion, JotForm or Tally, Voxer (free tier), Stripe fees, an AI note taker
if you move off Dialpad for client calls. Under $150 a month. Referral-partner payouts at ten percent come out of
the first month only, so they do not change the recurring picture. The podcast's funnel ratios (ten texts to
one retainer) assume a generic warm list; a vertical list with a live demo should convert better, but
plan on his numbers and treat anything better as upside.

## 9. Guardrails

- **Never share your own marketplace sessions, CRM keys, or tokens.** `workers/posting/auth/*.json` and
  the root `.env.local` stay yours. Clients log in to their own accounts on their own machines.
- **Client owns everything.** Skills, context files, scheduled tasks all live in the client's Claude
  account. This is the podcast's rule and also what keeps you out of hosting and support.
- **Standardize.** One intake form, one question bank, one report template, one client-page template,
  one ecosystem (Claude plus whatever CRM they already have). Custom stacks per client are how the
  margin dies.
- **Scope is two calls.** Extra calls are billed. Weekly is double. Say it in the proposal.
- **Qualify before the free call.** Deal volume or revenue or a team. A hobbyist gets a referral ask,
  not an assessment.
- **Competitive overlap.** Be transparent if a prospect buys in the same counties you do. Most will not;
  if one does, decide case by case rather than pretending it is not a question.
- **The land business stays primary.** The cap of four exists so that the proof behind the offer keeps
  running. If the practice outgrows that, that is a different plan.

## 10. First seven days, as a checklist

- [ ] Record the ten-minute proof video.
- [ ] Build the list of fifty; mark the qualified ones.
- [ ] Write the text in your own words; send ten.
- [ ] Set up the intake form (copy the sections in section 5).
- [ ] Draft `skills/land-discovery-questions.md` (twelve questions).
- [ ] Create `clients/` (gitignored) and the three workflow files as stubs.
- [ ] Set up Stripe product "Land Business AI Assessment, $999" and a Notion client-page template.
- [ ] Pick the async channel and write the 12-business-hour promise into the proposal template.
- [ ] Book the first mini assessment.
- [ ] Write to two referral partners (a vendor rep and a title contact) with the ten-percent offer.

## Sources

Episodes 194, 214, 176 (the offer and fulfillment), 195, 190, 217 (the ladder and the assessment),
192 (the meetup method), 201, 169, 172 (client acquisition and objections). Local transcripts in
`~/claude-accessible/dev/bwai-transcripts/transcripts/`, notes in `podcast-playbook.md`.
