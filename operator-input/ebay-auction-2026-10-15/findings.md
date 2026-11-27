# eBay auction closed 2026-10-15: Sage Basin (0.12 ac Montello) won at $1.25

Compiled 2026-10-17 from the item page, order details, and the message inbox.

| | Order 112 |
|---|---|
| Buyer | Shelly Tackett |
| eBay username | sellzam (7 feedback) |
| Item | 287636718681 (relisted Oct 8, 10:14 PM PDT, 7 days, 2 bids, 45 views) |
| Property | 0.12 ac, Montello, Elko County NV (Sage Basin), Cherry Wood St, 89835 |
| APN per listing | 015-101-059 |
| Repo task | task-1783741999340-sfsooi |
| Closed | Oct 15, 2026, 10:14 PM PDT |
| Winning bid | $1.25 |
| Doc fee (per listing) | $249 |
| Due within 72 hours | $250.25 by Oct 18, 10:14 PM PDT (terms) or $1,749 (cash) |
| Advertised terms | about $75/mo x 24, 10% off balance if paid within 12 months |

## Context

- Sage Basin's previous winner, odon9586 (Bryan ODonohue, order 111), backed out. The Oct 8 reply in his thread reads "Understood. Feel free to hit me up if your situation ever changes." Two "You successfully canceled this order" emails on Oct 11 are presumably orders 110 and 111. The lot was relisted the same night.
- sellzam has NEVER messaged. Under-10-feedback account won without the pre-screen, the known late-bid gap in knowledge-base/ebay/seller-terms.md. If she says the bid was accidental, cancel with reason "Buyer asked to cancel" and add her to Blocked bidders.
- Cash vs terms unknown.

## Draft 2026-10-17

- `draft-message-sellzam-won.txt`: congratulations, bid-is-the-down-payment recap, cash ($1,749) vs terms ($250.25 now, then $75 x 24), asks for deed name(s), physical mailing address, and email, states the Oct 18 10:14 PM Pacific deadline and offers more time since the message is going out two days after close. Body is 1,789 characters (eBay cap 2,000, silent truncation).

## Still open

- APN check: the listing says 015-101-059, but Bryan's purchase package was drawn on 015-101-078 / L178 at the operator's instruction. Confirm which lot is being deeded to Shelly before the contract goes out.
- Interest-rate decision from `../ebay-sales-2026-09-20/findings.md` still unresolved (the ad says the plan carries a finance charge, $75 x 24 = $1,800 against $1,498.75 financed).
- Legal description for 015-101-059 still unconfirmed against the assessor.

## Update 2026-10-18: Shelly replied, thinks $1,500 is due now

Shelly replied to the congratulations message: "I was not aware that my bid was a down payment. I thought I understand the terms. I do not have 1500 to pay for this property. My sincere apologies. Please advise..." Same misread as mpro_1306 in September: she sees the cash total as the only option.

`draft-message-sellzam-2.txt`: clarifies that $1,500 is the full price and the plan is $250.25 now then $75 x 24, asks whether that works, offers the paperwork path if yes and a clean cancellation ("will not count against you") if no. If she declines, cancel order 112 as "Buyer asked to cancel" and block sellzam.

## 2026-10-19: above-the-fold fix for the next relist

Operator confirmed the description is only visible after opening it inside the ad. Changes made in the repo (nothing live until the relist): new Sage Basin headline carrying "YOU BID THE DOWN PAYMENT - $1500, $75/MO", a $1 worked example at the top of BEFORE YOU BID, a terms card image as gallery photo 1 (`outputs/task-1783741999340-sfsooi/ebay-terms-card.png`, generator at `knowledge-base/ebay/make-terms-card.py`), and the template now requires all three on FINANCED listings plus a custom `Financing` item specific.

Recommended but not changed (operator decisions, seller-terms.md says always no-reserve): start the next auction at $99 instead of $0.01 so a bid costs real money, or move to eBay's classified ad format for real estate, which collects leads and produces no unpaid orders. eBay's Buyer Requirements cannot block a first bid by feedback count, so the pre-screen stays manual; a bid-watcher script (poll the bid history page on the operator's session, text through Dialpad when an under-10 account bids without messaging) is the automation candidate.
