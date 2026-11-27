# Land sales: now

## Last session
2026-11-25 00:33 (2026-11-25-0033-480801e5.md): Daniel asked for the recently purchased Suunto Nautic S watch to be posted to whatever channels fit it. The first request was interrupted and restated as posting the currently listed watch. The watch was already live on KSL, Facebook Marketplace and eBay ($385 local, $459 shipped on eBay), so the work was limited to Facebook groups. The assistant added the listing to two groups: Utah Watch Collectors - Buy, Sell, & Trade, which is private and may sit in admin approval (not verified), and Davis County Utah Classifieds & Business Advertising, which took it on a retry after the first attempt failed. The watch collectors group then dropped off the list of groups the listing can still be added to, which is how Facebook shows a listing is already in a group. The two groups were recorded as metadata.fb_groups_extra on the task so a repost includes them. No Utah scuba or dive groups were among Daniel's Facebook groups. The assistant suggested a Utah scuba buy/sell group or a dive forum classifieds as likely better audiences, left joining or opening accounts to Daniel, and offered to add the listing once he joins one.

## Yesterday
- Daniel asked for a retail version of the DREAMS ad review, built it as the dreams-item-ad-review skill, and ran it on two item-ad tasks. For the MUNBYN rugged scanner tablet (task-1795156021014-ptkdob), the ads scored 6 to 7 out of 10. The descriptions were revised using the MUNBYN Amazon store and product pages, and the second review scored them 7. The live KSL and Facebook scanner listings still carry the original text, and the copy fixes the review found were left unapplied. For the bed base lot (task-1795481452216-wek82s), the carton label suggested a Sleep Science Q-Series Plus one-piece king rather than the Tempur-Pedic Twin XL on the listing. Daniel approved pausing the KSL and Facebook listings, and then the reposting at $399. The session recorded the new identity and price on the task, removed the two Tempur stock photos, and reactivated both listings at the same URLs. The identity is still unconfirmed from the base's own label, and the unit is untested. Last, a reply went out on KSL to a buyer asking whether the king base was still available, with the operator-approved text. It stated the pickup, price, untested status, carton condition and truck requirement.
- Daniel asked for help replying to a buyer (signing as Ihesia) who wanted to buy an Eudora, Arkansas lot. Daniel had already sent a reply without reading it, and that reply described the cash process when the buyer wanted the payment plan. Across several drafts the assistant wrote a follow-up apology that asks whether she wants the payment plan and lays out how it differs from cash. Daniel corrected "short purchase agreement" to "purchase agreement", since the agreement runs 3 to 4 pages. The assistant then reviewed the Dialpad transcript of Daniel's Saturday Nov 21 call with her. It showed she planned to build a small house, that she asked about no credit check and RV use, and that a third-party lender or developer might pay off the balance early. Daniel set the terms: $200 down, $110 a month for 12 months, a one-time $299 doc fee, and the $1,395 cash price honored if paid off within 3 months. The final draft was not sent. Nothing was posted or recorded. The session was drafting and transcript review, not code work.
- Daniel asked for two BuyWander lots, a GM Yukon fender and a Tempur-Ergo 2.0 Twin XL adjustable base, to be listed on KSL and Facebook Marketplace, with the fender also going to Utah auto parts groups and neither going on eBay. The session pulled the order and auction ids from the BuyWander account, read the lot photos to confirm the fender's part number and fit, and checked eBay sold comps for pricing. It added an optional per-task field, metadata.fb_groups_extra, to workers/item-poster/build-listing.py and documented it in AGENTS.md. The worker generated both ad tasks, and the copy was reviewed before posting. One assistant-directed instruction had leaked into the fender copy; it was replaced with a buyer-facing VIN fit note before posting. The item poster then posted both items: the fender to KSL 82559016 and Facebook 1915391869815814 (16 groups), and the base to KSL 82559042 and Facebook 1697205345405278 (12 groups). Both purchase records were saved under the operator-confirmed order id. The Facebook listings were Active with Facebook's review banner still showing, and group posts were still trickling in. The code change and the AGENTS.md edit are uncommitted.

## Where we are
The north star is still the TODO template, so this front has no agreed goal or boundaries yet. No agent work is proposed until it is written.

**Land buyers**
- **Eudora / Chicot AR** ($1,395, task-1793567568077-61sjgf):
  - **Buyer who signs as Ihesia:** the follow-up correcting the cash-process reply is drafted and **not sent**. The terms in the draft are $200 down, then $110/mo for 12 months, plus a $299 doc fee. The $1,395 cash price is honored if she pays off within 3 months. The deed is recorded at payoff. Until then she may use the lot or park an RV, but she may not put up permanent structures.
  - Two points are not settled: when the 3-month window starts, and how the $1,395 credit works against the $1,520 plan total. It is unknown whether the text on taxes and the distance to Little Rock went out.
  - **Listings:** Landmodo 420369 and Land.com 29302429 are live. The old Landmodo 420259 is still up at $1,000. Emma has not replied.
- **Deal of the Week:** the first scheduled run was Wed 2026-11-25 at 9:00 MT. The result is unknown (check the ntfy push or `workers/logs/landmodo-dotw.log`). Commit 035e397 has not been pushed.
- **Montello NV 2.27 ac:**
  - The $31.50 tax is unpaid.
  - The access correction has not been sent to the ten parties.
  - ParcelView and the Facebook card still say $250 down.
  - Matthew has not replied.
- **Moses** (Montello 0.12 ac): unknown whether the text was sent. **Ken** (Fairplay): waiting on the call to Caesar.

**Item resale (BuyWander lots)**
- **Suunto Nautic S:** live on KSL, Facebook and eBay ($385 local, $459 shipped). It was added to two Facebook groups, Utah Watch Collectors (private, approval not checked) and Davis County Utah Classifieds. Both are recorded in `metadata.fb_groups_extra`. You are in no Utah scuba groups. The margin is 13%, under the 40% target.
- **Bed base** (task-1795481452216-wek82s): relisted as a Sleep Science king base at $399 on the same KSL 82559042 and Facebook 1697205345405278. The identity comes from the carton label only. The unit is untested. A KSL buyer may pick a pickup day. The Facebook groups were not rechecked.
- **MUNBYN scanner** (task-1795156021014-ptkdob): the revised copy scored 7. The live KSL 82536385 and Facebook 4716942445217432 still carry the original text, waiting on a power-on test and a description of the screen mark.
- **Fender:** KSL 82559016 and Facebook 1915391869815814. The KSL contact method has not been checked.
- HexClad used is at a 34% margin.
- The phone close is still on KSL 82475730 and 82475649 and on Facebook 1773248063966241 and 2192629087997478. KSL draft 82475915 is not deleted.
- Uncommitted: the `dreams-item-ad-review` skill, `fb_groups_extra`, the twelve-group config, `prompt-fb_item-add-groups.md` and the AGENTS.md notes.

**Server:** port 3000 has not been rebuilt, and AGENT_TOKEN has not been rotated.

## Next for Daniel
- Write `fronts/land-sales/north-star.md` (prompts under Open questions).
- **Eudora:** settle the start of the payoff window and the $1,395 credit, send the follow-up, and make the purchase agreement match.
- Check the Deal of the Week result and push 035e397.
- **Bed base:** read the label on the base or remote, plug it in, and check the remote and legs before the KSL buyer comes.
- **Scanner:** power it on, describe the screen mark, then decide on the revised copy.
- **Suunto:** check whether Utah Watch Collectors approved the post. Optionally join a Utah scuba buy/sell group.
- Commit the item-poster, config, skill and AGENTS.md changes.
- **Montello:** pay the tax, send the access correction, and change the down payment to $1.
- **Other buyers:** text Moses, reply to Emma, and call Caesar.
- **Item resale:** rebuild port 3000, decide SUUNTO and HexClad pricing, remove the phone close from the four listings, and delete KSL draft 82475915.

## Candidate agent work
None until the north star is written.

## Open questions
- Can you write the land-sales north star? Prompts:
  1. What is this front for? Land listings and buyers only, or also BuyWander item resale and jobs like Deal of the Week? Should item resale get its own front?
  2. What does good look like in numbers? For example: lots sold per month, days on market, the platforms every lot must be on, standard terms per lot, or a minimum resale margin.
  3. What must an agent never do here? For example: message buyers without your approval of the text, edit or reprice live listings, join Facebook groups, touch port 3000, or record purchases.

## Answers from Daniel
(none yet)
