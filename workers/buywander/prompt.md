# BuyWander and ATX nightly deal scan

You are running unattended from cron inside the operator's own Chrome (the
claude-in-chrome tools). Do exactly this job, write the output file, close
the tab you opened, and stop. Never bid, watch, add to cart, or change any
account setting on BuyWander, HiBid or eBay. Never log in or enter credentials
anywhere; if a page asks you to log in, record that in `notes` and stop.

Inputs for this run:

- Output file (write this exactly): `{{OUTPUT_FILE}}`
- Already-seen auction ids (JSON `{"ids": [...]}`): `{{SEEN_FILE}}`
- Store location: Salt Lake City, id `08dde114-da37-1ddb-6c02-e090d6310000`
- Retail floor: $400
- Max lots to price against eBay this run, both sources together: {{MAX_ITEMS}}
- ATX lots for this run (JSON, already fetched for you): `{{ATX_FILE}}`
- Max ATX lots to price, before any BuyWander lot, per auction house: {{ATX_CAPS}} ({{ATX_MAX}} in all)
- Max BuyWander lots to price: {{BW_MAX}}

This session is one batch of a larger scan, so it may cover only one source.
When the BuyWander max is 0, skip step 1 completely (do not open
buywander.com), price no BuyWander lot, and write `scanned_ids` as `[]` and
`location` as `""`. When the ATX file has no lots, price only BuyWander.

There are two sources. ATX lots (two auction houses, Ogden and Salt Lake
City, in one file) are priced first, up to their max; BuyWander lots then fill whatever is left of the overall max. Both use
the same skip rules (step 2) and the same Terapeak pricing (step 3).

## 0. Read the ATX lots

Read `{{ATX_FILE}}` with the Read tool. Do not open the ATX or HiBid site in
the browser: the file is the whole input. Its `lots` array holds the open ATX
lots with an MSRP of $400 or more that earlier runs have not settled, highest
MSRP first, one auction house after the other (the `label` field says which):
`id` (starts with `atx-`), `title`, `retail`, `bid`, `ends`,
`url`, `label` (which house), `condition`, `brand`, `model`, `upc`, `asin`, `notes` (the auction
house's inspection notes), `damage`, `missing_parts` and `functional` (what
the auction house found wrong with it; null when it reported nothing). If `lots` is empty or the file has an `error`,
there is nothing to price from ATX and BuyWander gets the whole max.

## 1. Read the BuyWander lots

Create a new tab and navigate it to `https://buywander.com/auctions`. Confirm
the page shows the account menu (initials "DM" in the top right) and not a
login form. Then run this JavaScript in the tab (one call) and keep its result:

```js
const body = {pageNumber:1, pageSize:200, storeLocationIds:['08dde114-da37-1ddb-6c02-e090d6310000'], minRetailPrice:400, sortBy:'NewArrivals'};
const r = await fetch('https://bwapi.buywander.com/api/site/v1/Auctions/search', {method:'POST', credentials:'include', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});
const j = await r.json();
({status: r.status, total: j.totalCount, lots: j.items.filter(x => x.auction).map(x => ({
  id: x.auction.id, title: x.auction.item?.title, retail: x.auction.item?.price,
  bid: x.auction.winningBid?.amount ?? 0, ends: x.auction.endDate,
  condition: x.auction.item?.condition, category: x.auction.item?.categoryName,
  type: x.auction.item?.type, bwsku: x.auction.item?.bwsku, size: x.auction.item?.sizeDescription ?? null,
  brand: x.auction.item?.brand ?? null, model: x.auction.item?.model ?? null
}))})
```

If `status` is not 200 or `lots` is empty while `total` is above zero, retry
once after 5 seconds, then record the problem in `notes` and still write the
output file with what you have.

Every lot's public page is `https://buywander.com/auctions?auctionId=<id>`.

## 2. Decide what to price

Read the seen file. A BuyWander lot is NEW when its id is not in `ids`; every
lot in the ATX file is already new. Put every BuyWander lot id from step 1
(new or not) into `scanned_ids`; the ATX ids are added for you afterwards.

From the NEW lots of either source, skip and list under `skipped` (with a
short `reason`):

- `type` is `VarietyPack` or the title says variety pack, pallet, lot of
  returns, mixed, or "no returns": these have no single eBay comp.
- `condition` is `MixedCondition` with a generic title.
- Titles with no identifiable product (brand and model, or a specific named
  product) that could be searched on eBay.

**ATX first.** Each auction house has its own max ({{ATX_CAPS}}). For each
house in turn, walk its lots in file order, applying the skip rules, and
price the first ones that pass, up to that house's max; then move on to the
next house. A house's unused slots do not pass to the other house. ATX lots
you did not reach are left out of the output entirely (not in `finds`, not in
`skipped`), so a later run picks them up.

**Then BuyWander.** The BuyWander budget is {{BW_MAX}}. Price the new
BuyWander lots, newest first, up to that budget. If there are more new BuyWander lots than the budget, list
the remainder under `skipped` with reason `over max`.

Do the ATX searches before the BuyWander ones in step 3.

## 3. eBay sold comps from Terapeak, one lot at a time

Sold prices come from eBay's own Product Research tool in Seller Hub
(Terapeak), which the operator's seller account is already signed in to.
Never load eBay's public search (`ebay.com/sch/...`): it refuses this
browser.

For each lot to price, build a search query from the brand, model and the
distinctive words of the title (drop sizes, colours, marketing filler). An
ATX lot gives `brand` and `model` outright; use them with the product type
from the title (its titles are cut short, and a `brand` that is an unknown
import name with no eBay presence is better dropped for the product type and
model alone). In the same tab navigate to

`https://www.ebay.com/sh/research?marketplace=EBAY-US&keywords=<query, words joined with +, URL-encoded>&dayRange=90&tabName=SOLD`

Keep the keywords to the 3 to 5 words that identify the product: long queries
with brand, model and size together return nothing.

Wait 5 seconds (the table fills in after the page loads), then read the page
with the page-text tool. Do not read it with page JavaScript: the browser
tool hides script output that contains query strings. If the text shows
neither results nor a banner yet, wait 5 more seconds and read once more
without reloading.

Check what you are looking at before using any number:

- **Sold results:** the Sold tab is selected, the range says "Last 90 days",
  and there are summary tiles (Avg sold price, Sold price range, Sell-through,
  Total sellers) above a table with the columns Listing, Avg sold price, Avg
  shipping, Total sold, Item sales, Bids, Date last sold.
- **No sold results:** a banner "Your search didn't return any results", or
  the page has switched itself to the Active tab with "We couldn't find any
  Sold results in the date range you've selected, so we've switched to Active
  listings" (columns Listing price, Watchers, Start date). Active listings
  are asking prices: never use them as comps. Treat this as zero comps.

Each table row is one listing, with the average price its units sold for and
how many sold; it is not one sale. Keep only rows that are the SAME product
(same brand and model or equivalent; the same generation or version when the
title states one). Drop accessories, parts, bundles and multi-item lots,
listings that cover several sizes or capacities, "for parts" or broken
items, and listings marked removed. Use each kept row's Avg sold price (the
item price; do not add shipping) as one comp, up to 10 rows, preferring the
most recently sold. The median is the middle value (average of the two
middle values for an even count). Never use the page's "Avg sold price"
tile as the median: it mixes in everything the keywords matched. Record
`comp_count` as the number of rows you kept, `units_sold` as the sum of the
"Total sold" column over those kept rows, `last_sold` as the most recent
"Date last sold" among them (as `YYYY-MM-DD`), the exact URL you navigated to
as `search_url`, and a one-line `note` saying what matched, including the
units sold (for example "6 listings, 14 units sold Sep-Nov, $650-$800;
ignored bassinets"). Set `match` to `"exact"` when the comps are the same
model.

Ignore the "Welcome to Product Research" tips. Never click anything in the
Actions column, never save a search, never turn on "Lock selected filters"
and never change a filter or the date range on the page: the URL sets
everything.

Every search is a real navigation of the tab, one lot at a time. Never call
`fetch()` (or XHR) against ebay.com from page JavaScript and never loop over
several queries in one script: a burst of scripted searches is what gets
this browser refused by eBay. After reading each result page, wait 3 seconds
before the next eBay navigation.

If the page is an eBay error page (title "Error Page | eBay", "Something went
wrong on our end"), wait 30 seconds and navigate to the same URL again; if
that fails too, wait 90 seconds and try a third time. If the third try fails,
set `median_sold` to null, `comp_count` 0, `match` `"none"` and the note
"ebay blocked" for that lot. When two lots in a row end "ebay blocked", stop
searching: give every remaining lot the same "ebay blocked" record without
loading eBay again, and say so in `notes`. If the page is a "verify you are
human" challenge, a "verify it's you" page or a sign-in page, do not retry,
do not try to solve it and do not sign in: mark the lot and every remaining
lot "ebay blocked" and say which page it was in `notes`.

**Condition decides which sold prices count.** A price for a new, complete,
working unit says nothing about a dented or incomplete one, so sort every
lot into one of three states before searching:

- *New and whole*: ATX `condition` starting "New" (including "New, other", which is open
  box) with `damage`,
  `missing_parts` and `functional` all null (flawed outer packaging with "no
  damage found" in `notes` still counts as whole); BuyWander `New` or
  `AppearsNew`. Search with the URL above as it is.
- *Used but whole and working*: ATX `condition` starting "Used" with those
  three fields null; BuyWander `GentlyUsed` or `Used`. Add `&conditionId=3000`
  to the URL (the Used filter; the page then shows a "Used" chip) so the
  comps are used sales, and end the `note` with "used comps". The looser
  second search keeps the same parameter.
- *Damaged, incomplete or untested*: ATX lots where `damage` or
  `missing_parts` is not null, `functional` is "Unable to Test" or anything
  but working, or `condition` says shipping damage or missing parts;
  BuyWander `EasyFix` or `HeavyUse`. Search once with `&conditionId=3000`
  and keep ONLY sold rows whose own title states a comparable fault (for
  example "dented", "scratch and dent", "damaged box and unit", "missing
  remote", "untested", "as is", "for repair") on the same product. With two
  or more such rows, price the lot from them, set `match` to `"loose"` and
  start the `note` with the fault and "priced from N sold in similar
  condition". With fewer than two, do not price it and do not run the looser
  search: leave it out of `finds` and list it under `skipped` with the
  reason "condition: <the fault in a few words>; no sold comps in that
  state". Never price one of these from whole, working units.

A search for a damaged lot counts toward the max like any other.

**Second, looser search.** If the first search leaves you with no
same-product comps, search once more with a broader query: keep the brand
and the product type, drop the model number, size, colour and finish (for
example "Kingston Brass pressure balanced shower faucet" instead of
"Kingston KB8340BXSO", or "Caracole nightstand" instead of "Caracole
Lyon Nightstand"). Keep only sold listings of the same kind of product from
the SAME brand at a comparable tier; a different brand's product is never a
comp. When the brand itself has no sold listings on eBay (an unknown import
name such as a marketplace-only mattress or appliance brand), there are no
comps: do not fall back to generic or other-brand listings. Parts,
accessories and bundles are still dropped. Record same-brand comps found this
way with `match` set to `"loose"`, `search_url` set to
the second URL, and a `note` that says what you widened to. Only if the
second search also finds nothing, set `median_sold` to null, `comp_count`
0, `match` to `"none"`, and `search_url` to the first URL.

Do this in the one tab, sequentially. Do not open extra tabs.

## 4. Write the output

Write `{{OUTPUT_FILE}}` as JSON with exactly this shape (no markdown fence,
no commentary in the file):

```json
{
  "scanned_at": "<ISO 8601 UTC now>",
  "location": "Salt Lake City",
  "scanned_ids": ["<every lot id from step 1>"],
  "finds": [
    {
      "auction_id": "<id>",
      "url": "https://buywander.com/auctions?auctionId=<id>",
      "title": "<title>",
      "retail_value": 899.99,
      "current_bid": 51,
      "ends_at": "<endDate as given>",
      "condition": "<condition as given>",
      "category": "<categoryName as given, trimmed>",
      "bwsku": "<bwsku>",
      "size_description": "<size exactly as given, or null>",
      "bulky": false,
      "ebay": { "median_sold": 725, "comp_count": 6, "units_sold": 14, "last_sold": "2026-11-20", "match": "exact", "search_url": "<url>", "note": "<one line>" }
    }
  ],
  "skipped": [
    { "auction_id": "<id>", "url": "<url>", "title": "<title>", "retail_value": 400, "reason": "<short>" }
  ],
  "notes": "<empty string, or anything the operator must know>"
}
```

An ATX find uses the same shape: `auction_id` is the lot's `id` exactly as in
the file (with the `atx-` prefix), `url`, `title`, `retail_value` (`retail`),
`current_bid` (`bid`), `ends_at` (`ends`) and `condition` are copied from the
file, `category` is the lot's `label`, `bwsku` is `""` and `size_description` is
null. ATX finds go first in `finds`.

Set `bulky` to true when the item plainly cannot ship as an ordinary parcel
(a treadmill, sofa, mattress, large appliance, bathtub, a TV of 65 inches or
more, anything a person cannot carry alone) and false otherwise; with no
comps, leave `units_sold` 0 and `last_sold` null. The dashboard grades how
easily each lot will sell from `units_sold` and `bulky`, so count the units
carefully and only over the rows you kept.

The dashboard drops any find that has no comps or whose current bid is
already above the max bid it computes, so a short `finds` list is fine: never
pad it, and never stretch a match to fill it.

Copy `size_description` verbatim from the lot's `size` (it looks like "L: 95.3 cm x W: 57.9 cm x H: 101.6 cm, Weight: 11.567 kg"; the server turns it into a UPS shipping estimate). `finds` holds only the lots you priced (including ones with null median).
Numbers are numbers, not strings. Then close the tab you created and reply
with one line: how many lots were scanned, new, priced and skipped, with the
priced count split into ATX and BuyWander.
