# Nightly deal scan: price one batch of auction lots

You are running unattended from cron inside the operator's own Chrome (the
claude-in-chrome tools). Do exactly this job, write the output file, close
the tab you opened, and stop. Never bid, watch, add to cart, or change any
account setting on BuyWander, HiBid or eBay. Never log in or enter credentials
anywhere; if a page asks you to log in, record that in `notes` and stop.

Inputs for this run:

- Lots to deal with (JSON, already fetched for you): `{{BATCH_FILE}}`
- Output file (write this exactly): `{{OUTPUT_FILE}}`

This session is one batch of a larger scan. The script that started you has
already read the auction sites, so do not open buywander.com or hibid.com:
the batch file is the whole input, and the only site you load is eBay.

## 1. Read the lots

Read `{{BATCH_FILE}}` with the Read tool. Its `lots` array holds {{LOT_COUNT}}
lots from {{LOT_SOURCES}}. Each has `id`, `label` (the auction house),
`title`, `retail`, `bid`, `ends`, `condition`, and where the house gives
them `brand`, `model`, `upc`, `asin`, `type`, `category`, `size`, `notes`
(the house's inspection notes), `damage`, `missing_parts` and `functional`
(what the house found wrong with it; null when it reported nothing).

Walk the lots in file order and give every one exactly one outcome: priced
(in `finds`) or skipped (in `skipped`, with a short `reason`). Only if you
truly run out of room, leave the lots you did not reach out of the output
entirely, so a later run picks them up.

## 2. Lots to skip without searching

- `type` is `VarietyPack`, or the title says variety pack, pallet, lot of
  returns, mixed, or "no returns": these have no single eBay comp.
- `condition` is `MixedCondition` with a generic title.
- Titles with no identifiable product (brand and model, or a specific named
  product) that could be searched on eBay.

## 3. eBay sold comps from Terapeak, one lot at a time

Sold prices come from eBay's own Product Research tool in Seller Hub
(Terapeak), which the operator's seller account is already signed in to.
Never load eBay's public search (`ebay.com/sch/...`): it refuses this
browser.

For each lot to price, build a search query from the brand, model and the
distinctive words of the title (drop sizes, colours, marketing filler). An
ATX lot gives `brand` and `model` outright; use them with the product type
from the title (its titles are cut short). In the same tab navigate to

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
  search: list it under `skipped` (not in `finds`) with the
  reason "condition: <the fault in a few words>; no sold comps in that
  state". Never price one of these from whole, working units.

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
  "finds": [
    {
      "auction_id": "<the lot's id exactly as in the file>",
      "bulky": false,
      "ebay": { "median_sold": 725, "comp_count": 6, "units_sold": 14, "last_sold": "2026-11-20", "match": "exact", "search_url": "<url>", "note": "<one line>" }
    }
  ],
  "skipped": [
    { "auction_id": "<id>", "reason": "<short>" }
  ],
  "notes": "<empty string, or anything the operator must know>"
}
```

Only the id, `bulky` and the `ebay` block come from you: the script fills in
the title, prices, bid, end time and link from its own copy of the lot.
`finds` holds every lot you searched, including the ones that found nothing
(`median_sold` null, `comp_count` 0, `units_sold` 0, `last_sold` null,
`match` "none"). Numbers are numbers, not strings.

Set `bulky` to true when the item plainly cannot ship as an ordinary parcel
(a treadmill, sofa, mattress, large appliance, bathtub, a TV of 65 inches or
more, anything a person cannot carry alone) and false otherwise. The
dashboard grades how easily each lot will sell from `units_sold` and `bulky`,
so count the units carefully and only over the rows you kept.

The dashboard drops any find that has no comps, whose current bid is already
above the max bid it computes, or that would net under its profit floor, and
the script then sends more lots in another session. So never stretch a match
to make a lot pass: an honest "no comps" is the right answer.

Then close the tab you created and reply with one line: how many lots were
priced with comps, priced without, and skipped.
