# [DREAMS GATE FAILED] Ad for elko-nv-2.27ac-ag-residential

## Property
2.27 acres in Elko County, Nevada, zoned Agricultural/Residential, APN 011108042. Asking $5,500 cash, or owner financing at $150 a month for 45 months ($6,750 total on terms) plus a $299 doc fee. Target buyer is an off-gridder. The task metadata carried no access, terrain, utility, or comp data, so every variant is built from the facts above plus sold comps pulled from the Elko County corpus in `knowledge-base/ads/`.

## Nickname
Homestead Corner (reused from registry; assigned 2026-09-14 on the first pass, never regenerated)

## Top corpus matches
1. `02-somerset-dr-montello-nv-89830-elko-county.md`: same county, identical 2.27 acres, $4,699, sold March 2025, and the farm/homestead angle that maps straight onto Agricultural/Residential zoning.
2. `05-cottonwood-st-montello-nv-89830-elko-county.md`: same county, identical 2.27 acres, $4,799, sold January 2025, the widest feature overlap in the corpus (RV, camping, farm life, ranch use).
3. `19-montello-nv-89830-elko-county.md`: same county, identical 2.27 acres, $7,488, sold April 2025, and the closest price comp above ours.
4. `08-montello-nv-89830-elko-county.md`: same county, 2.27 acres, $7,800, sold May 2025, and the corpus entry that proves the below-market comp framing closes at this size.
5. `13-montello-nv-89830-elko-county.md`: 2.28 acres, $8,760, sold October 2024, tagged off-grid, which is the buyer hint on this listing and the top of the recent price range.

## Selling angles
1. Agricultural/Residential zoning names the use, so a buyer knows a home site or farm use is already allowed before sending money. Buyer: off-grid homesteaders.
2. $5,500 sits under the $6,500 midpoint of eight sold 2.27 acre Elko County lots, four of which closed in 2025. Buyer: deal-hunters and comparison shoppers.
3. $2,422 an acre against a $2,863 an acre median for the same comps is a spread you can resell into. Buyer: investors and flippers.
4. Forty five payments of $150 with no bank, no loan officer, and the full $1,250 cost of the terms stated up front. Buyer: first-time buyers who cannot or will not use a lender.
5. 98,881 square feet gives room for a solar setup, water storage, and a building spot with distance to the next parcel. Buyer: off-gridders.
6. A warranty deed rather than the quitclaim most cheap land moves on, plus a 30-day money-back guarantee. Buyer: mainstream eBay bidders who have never bought raw land.

## Variants
| Platform | Headline chars | Description chars | DREAMS headline | DREAMS description |
|---|---|---|---|---|
| landmodo | 59/60 | 1498/1500 | 7/10 FAIL | 8/10 FAIL |
| land_century | 99/100 | 1481/1500 | 8/10 FAIL | 8/10 FAIL |
| landflip | 99/100 | 1462/1500 | 8/10 FAIL | 7/10 FAIL |
| land_com | 74/75 | 1901/2000 | 7/10 FAIL | 8/10 FAIL |
| land_listings | 99/100 | 1460/1500 | 7/10 FAIL | 7/10 FAIL |
| landhub | 94/100 | 1425/1500 | 8/10 FAIL | 7/10 FAIL |
| ebay | 73/80 | 12354/40000 | 7/10 FAIL | 7/10 FAIL |

**DREAMS gate failed on the worker's last automatic send-back (2 of 2): no part reached 9/10 in 13 scorings across five gate sessions.** Final best scores per platform are above; the per-part breakdown and the judge's remaining suggestions are in `dreams-review.md`. The judge consistently capped Destination Vision and Eliminate Objections because the metadata has no access, utilities, terrain, views, distance to town, taxes, coordinates, or down payment figure. Supplying those is the path to 9; more rewriting without them plateaued at 7 to 8.

Each platform file holds the highest-scoring version of each part across the four runs, so the `dreams-scores.json` in this folder (run 4's raw scores) does not match the files exactly for every part. The worker's own re-run of the gate scores the files as they are now.

Inputs that changed since the previous revision and are reflected here: Land.com's caps are now 75/2000 (headline cut from 96 to 73 characters, description expanded); Land Century has no title field, so its headline is written as a lead line; seller-terms now names GeekPay as the primary payment rail, with ACH always through GeekPay, and the eBay payment blocks follow it.

eBay is long-form (Step 3L): its description is judged on template completeness, not the 90 to 100% window. Blocks B, N, and S are absent because the area-sheet facts they need sit in its confirmation section. The eBay comp list is limited to 2025 and 2026 sales per the operator's earlier instruction; the six land-site variants still cite the eight same-size sales from 2021 to 2025.
