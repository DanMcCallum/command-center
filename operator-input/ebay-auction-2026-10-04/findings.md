# eBay auctions closed 2026-10-04: two Elko County lots, both won at $0.01

Compiled 2026-10-05 from Seller Hub orders (Awaiting payment), the two message threads, and the ad copy in the repo.

## The two orders

| | Order 110 | Order 111 |
|---|---|---|
| Buyer | Tyler Barnas | Bryan ODonohue |
| eBay username | tybar-6248 | odon9586 |
| Item | 287613287883 | 287613288598 |
| Property | 2.27 ac, Elko County NV (Homestead Corner) | 0.12 ac, Montello, Elko County NV (Sage Basin, relisted after mpro_1306 went quiet) |
| APN | 011108042 | 015-101-059 |
| Repo task | task-1789343722480-fd524b | task-1783741999340-sfsooi |
| Closed | Oct 4, 7:36 pm PDT | Oct 4, 7:37 pm PDT |
| Winning bid | $0.01 | $0.01 |
| Doc fee (per listing) | $299 | $249 |
| Due within 72 hours | $299.01 by Oct 7, 7:36 pm PDT | $249.01 by Oct 7, 7:37 pm PDT |
| Advertised terms | $150/mo x 45 | $75/mo x 24 |

## Contact history

- tybar-6248: no messages from the buyer. The pre-auction explainer (`draft-message-tybar.txt`) WAS sent, 2026-10-05 2:05 PM, in two parts because of the 2000-character cap. Cash vs terms not stated.
- odon9586 (Bryan): full pre-auction thread Oct 1 to Oct 4 on the 0.12 ac listing. First property he has tried to buy; wants a personal escape. Confirmed he wants to finance, pay extra when he can, and pay it off in under a year (10% early-payoff discount applies). Asked about ACH (told yes). Was told the doc fee plus winning bid is due up front and the first $75 payment is due November 3. Some of the seller-side replies in that thread are terse one-liners ("Isn't die", "So it will be due November 3rd") and may be eBay.ai auto-answers rather than operator-typed; the thread banner says eBay.ai is enabled. The numbers given to him ($1,800 financed total, $1,620 with the 10% early payoff) match the listing.

## Drafts 2026-10-05

- `draft-message-odon9586-won.txt`: congratulations, recap of $249.01 up front by Oct 7 and $75 x 24 from Nov 3, asks for deed name(s), physical mailing address for the county's deed copy, and email for the contract packet and payment request.
- `draft-message-tybar-won.txt`: same structure for the 2.27 ac lot, $299.01 up front by Oct 7, $150 x 45 or full $5,500 cash, asks cash vs terms plus the same three items.

Both bodies are under 1,400 characters (eBay cap is 2,000 and it truncates silently).

## Update 2026-10-05 evening: Bryan hit eBay's payment page

Bryan replied 8:03 PM: "I'm having an issue going into the payment page". Replied 8:10 PM (`draft-message-odon9586-payment.txt`): eBay does not take real estate payments so there is no page to get through, the payment form comes by email through GeekPay.io with the contract, and nothing is due until that email arrives. Operator confirmed the same evening that GeekPay.io is the primary rail for all payments, that ACH specifically runs through GeekPay via Actum, and that Zelle/PayPal/Venmo/Cash App/wire are still accepted if a buyer prefers them; seller-terms.md corrected to match (it had said the GeekPay rail was closed). Bryan asked for ACH, so his payment form is the GeekPay/Actum ACH form.

## Update 2026-10-05: Bryan sent his info, purchase package drafted

Bryan replied (eBay, ~8:40 PM): deed name Bryan Jay O'Donohue, 41 Throckmorton St, Freehold, NJ 07728, email mrbryanjodonohue@gmail.com. He will handle payment "tomorrow" (Oct 6).

`Purchase Package Agreement - Bryan ODonohue.docx` (this folder) was built from the operator's Fox package (`Purchase Package Agreement.docx` at repo root) by editing the XML directly. Changes: buyer name/address throughout (letter, note, land contract, PSA, notices table, receipt, ACH form); seller address to 440 N Barranca Ave #3883, Covina, CA 91723 (operator typed "Barranaca" and "Covin", corrected to the real street and city for zip 91723); parcel 015-101-078, SPORTSMAN'S LODGE TRAILER ESTATES: L178, as supplied by the operator; purchase price $1,800.01 = $0.01 down + $1,800 financed at 0%, 24 x $75 (same structure as the Fox package, and matches what Bryan was told in the thread); doc fee $249 unchanged; letter/executed/receipt dates Oct 6, 2026, closing on or before Oct 7, 2026, first payment Nov 3, 2026; guarantee 90 to 30 days to match the listing and seller-terms.md; "check or credit card" wording changed to ACH through GeekPay. The LLC is still described as a Utah LLC. Not rendered to PDF (no LibreOffice on this box); XML validated and text read back.

FLAG: the eBay listing Bryan won (item 287613288598) shows APN 015-101-059, but the operator supplied 015-101-078 / L178 for the contract. Confirm which lot is being deeded before sending.

## Update 2026-10-09

- Tyler Barnas (tybar-6248, order 110, Homestead Corner, APN 011108042) never replied to the pre-auction note or the congratulations message and did not pay by Oct 7. Operator is cancelling the sale. The same parcel drew a Land.com inquiry on 2026-10-09; see `../landcom-inquiry-2026-10-09/`.

## Still open

- Both congratulation messages SENT 2026-10-05 (odon9586 8:01 PM, tybar-6248 8:02 PM), operator-approved, verified complete in the live threads. Edits before sending: "just closed" instead of "last night" (still evening in most US time zones), and Tyler's $5,500 is framed as a discounted cash price against the $6,750 financed total. Now waiting on both buyers for deed name(s), physical mailing address for the county's deed copy, and email for the contract packet and payment request; Tyler also owes a cash-or-terms answer.
- Interest-rate decision from `../ebay-sales-2026-09-20/findings.md` still unresolved and applies to both contracts.
- Legal descriptions for both APNs still need confirming against the assessor before a contract goes out.
- Olsen's order 108 on Sage Basin is no longer in Awaiting payment; one of the Oct 1 "You successfully canceled an order" emails is presumably it. Worth confirming so he is not also under the impression the lot is his.
