# Land.com inquiry 2026-11-06: 0.1 ac Eudora, AR (Delta Flats, APN 040-02617-000)

Compiled 2026-11-06 from the operator's pasted Land.com lead and the repo. Land.com returns 403 to fetches, so the live listing was not read back; numbers come from `workers/workspace/outputs/task-1793567568077-61sjgf/land_com.md`, the variant the poster published.

## The lead

| | |
|---|---|
| Name | Tony Ogundipe |
| Phone | (585) 651-4455 (Rochester, NY area code) |
| Email | tevolution2026@gmail.com |
| Listing | https://www.land.com/property/0-1-acres-in-chicot-county-arkansas/29302924/ (posted 2026-11-02) |
| Message | "Hello, I'm interested in the Powell's Addition lot (APN 040-02617-000). Is it still available? Have ownership, taxes, city water/sewer, and FEMA flood status been verified? Any liens, assessments, or title issues? Can you provide recent photos and confirm the deed type? Is there flexibility on the cash price? If due diligence checks out, I'm ready to move quickly." |
| Property | 0.1 ac (about 50 x 87 ft), Pine St, Lot 27, Powell's Addition, Eudora, Chicot County AR 71640; GPS 33.1182, -91.2574 |
| Nickname | Delta Flats (`knowledge-base/property-nicknames.md`, eudora-ar-0.1ac-pine-st-town-lot) |
| Repo task | task-1793567568077-61sjgf (needs_review; copy is live, do not regenerate) |
| Advertised terms | $1,395 cash + $299 doc fee ($1,694 all in), or $200 down + $299 doc fee then $110/mo x 12 ($1,819 all in), no credit check |

The message reads like a checklist (possibly a template or an investor's standard questions), so the reply answers each point in order and does not oversell.

## Answers, item by item, and what backs them

| Question | Answer in the draft | Source / status |
|---|---|---|
| Still available? | Yes | No contract on this APN anywhere in the repo. Facebook inquirers Robert and Dasha (2026-11-05) got replies but no sale. Confirm nothing closed since. |
| Ownership verified | Bought from the Arkansas Commissioner of State Lands (COSL), the office that sells tax-forfeited land; the operator holds COSL's deed | Task metadata ($239 COSL purchase). **Unknown whether the COSL deed is recorded in Chicot County yet**; the draft says it will be sent with the parcel record. |
| Taxes | About $14/yr; a COSL sale clears the delinquent taxes it was sold for | Metadata. Whether 2026 taxes are paid current is not in the repo; the draft says current and asks the operator to confirm before sending. |
| City water / sewer | Water: City of Eudora Waterworks, main should be at the street; system is mid-rebuild (new well done, rest due end of 2026). Sewer: Eudora has a municipal system but the main running in front of Lot 27 is NOT confirmed; City Hall (870) 355-4436 | Metadata utilities notes. Both still the two open calls. |
| FEMA flood status | **Zone X, area of minimal flood hazard, outside the SFHA** | Checked 2026-11-06 against FEMA NFHL (point query at 33.1182, -91.2574 and a 300 m box around it, all Zone X). FIRM panel 05017C0425D, effective 2012-10-02. This is new information, not in the ads yet. |
| Liens / assessments / title issues | None known. No HOA or POA. Tax-deed title: a title company may want a quiet-title action or a seasoning period before insuring | The repo has no title search. Arkansas tax-forfeited sales carry a limited warranty deed and a challenge window; the draft discloses that plainly instead of promising insurable title. |
| Recent photos | The listing photos are captures dated 2026-11-01 (parcel photos 05 to 10 in `outputs/.../photos/`, named `04002617000-1920x1080-2026-11-01`); no one from our side has stood on the lot (`visited` is not set) | The draft offers to send the six parcel captures plus the Street View link and says they are not ground photos. |
| Deed type | COSL limited warranty deed from the state to us; we convey by limited warranty deed on a cash sale (the ad already says "our limited warranty deed") | `seller-terms.md` says warranty deed, but the ad for this lot says limited warranty; the ad wins because it is live. Operator: confirm which instrument you will sign. |
| Cash price flexibility | Draft holds $1,395 and offers to waive part of the doc fee or close fast; a second variant names $1,250 | Comps note: list $1,995, walk to $1,495; it is already at $1,395, so there is little room. The only comp sold $2,000 for twice the size. |

## Drafts

- `draft-message-tony.txt`: email version (Land.com leads come with an email, and the checklist shape suits email), a short text version, and a price variant.

## Sent

- 2026-11-06: Version 1 (email) sent to tevolution2026@gmail.com from Fastmail. Says the deed is pending with the state, taxes paid, sewer main unconfirmed (City Hall has not answered an earlier question either), Zone X, $1,395 + $299 held. Closing ask: name for the deed.

## Still open

- Send Tony the COSL deed and parcel record the day the deed arrives; call COSL 501-324-9422 if nothing by mid-November.
- Taxes were stated as paid without a collector check; confirm before the agreement goes out.
- The two City Hall calls (sewer main on Pine St in front of Lot 27, tap fees; manufactured homes allowed) are still not made. The buyer's question is the push to make them.
- Zone X should go into the live ads (Land.com, Landmodo 420367, ParcelView, land-listings 28388) as a selling line; the task is needs_review so edit the live listings by hand rather than regenerating.
- Decide the price floor before replying to a counter.

## Deed status, checked in Fastmail 2026-11-06

- COSL online post-auction sale, Sale Id 30321: won 2026-10-30 at 8:00 PM CT for $244.45; $100 deposit, balance $150.23 (incl. $5.78 card fee) paid 2026-10-31. Emails from autoreply@cosl.org.
- The Payment Received email says the Limited Warranty Deed is furnished "upon expiration of the redemption period and fulfillment of all terms of sale", and the invoice says further instructions follow by email. As of 2026-11-06 nothing further has arrived: no Purchaser's Certificate and no deed. The later cosl.org emails (Oct 31 to Nov 1) are about parcel 69466, Garland County.
- So the sale closed one week ago and the deed is still in the redemption window. The Tony draft's ownership paragraph must say the purchase is complete and the state's deed is pending, not that a deed is in hand. The lot was listed 2026-11-02, before the deed issued.
- A Fastmail draft "Re: Powell's Addition lot, Eudora AR (APN 040-02617-000)" already exists in Drafts (opened today 12:05 PM), apparently pasted from `draft-message-tony.txt`. Fix the ownership wording there before sending.
