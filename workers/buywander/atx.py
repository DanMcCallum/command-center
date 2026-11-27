#!/usr/bin/env python3
"""Lot side of the nightly deal scan: reads the auction sites, hands the lots
to the Claude sessions in batches, and turns their answers into the scan output.

Two pools of lots, both read over plain HTTP with no login:

- ATX Auctions on HiBid, local pickup only, from two houses: ATX Auctions
  Ogden (its own portal) and ATX Auctions Utah in Salt Lake City (HiBid
  company 88566). HiBid's GraphQL endpoint is public.
- BuyWander's Salt Lake City store, through the site's own search endpoint.

run.sh keeps pricing lots from each pool until a target number have passed
the dashboard's rules.

  atx.py fetch <seen.json> <atx.json>
  atx.py bwfetch <seen.json> <bw.json>
      Read every open lot at or above the retail floor and write the new ones
      (not in the seen list) in pricing order: ATX house by house, highest
      MSRP first; BuyWander newest first.

  atx.py batch <pool.json> <offset> <count> <batch.json>
      Write the next <count> lots of a pool as one Claude session's work
      (one long session ran out of room on 2026-11-27 after 11 lots). Prints
      how many lots the batch holds and where they are from.

  atx.py merge <output.json> <batch output>...
      Join the batch outputs.

  atx.py finalize <output.json> <pool.json>...
      Build the scan output the dashboard accepts: the model supplies only
      each lot's id and eBay comps; every other fact comes from the pools.

See AGENTS.md ("BuyWander nightly deal scan").
"""
import datetime
import json
import math
import os
import re
import sys
import time
import urllib.request

# One entry per ATX house. `host` is the HiBid site the API is asked through
# (it is also the SITE_SUBDOMAIN header, which scopes a portal to its own
# lots); `auctioneer_id` is set for a house without a portal of its own, whose
# lots are found through its open auctions. `tax_rate` is the combined sales
# tax at the pickup address; BUYWANDER_ATX_TAX_RATE overrides it for all.
# Listed in pricing order: Ogden is the operator's home town, so its lots are
# priced before Salt Lake's.
SOURCES = [
    {"source": "atx_ogden", "label": "ATX Ogden", "pickup": "Ogden",
     "host": "atxauctionsogden.hibid.com", "auctioneer_id": None, "tax_rate": 0.0725},
    {"source": "atx_slc", "label": "ATX Salt Lake", "pickup": "Salt Lake City",
     "host": "hibid.com", "auctioneer_id": 88566, "tax_rate": 0.0845},
]
SOURCE_BY_KEY = {src["source"]: src for src in SOURCES}
# HiBid lot ids are unique across the whole site, so one prefix serves every house.
ID_PREFIX = "atx-"
RETAIL_FLOOR = 400
PAGE_LENGTH = 100
MAX_PAGES = 30
# ATX lots the run must get approved (priced, bid under the max bid, profit
# over the floor) and the most it may search trying; operator decision
# 2026-11-27. BUYWANDER_ATX_TARGET / BUYWANDER_ATX_SEARCH_MAX override; a
# target of 0 turns ATX off.
ATX_TARGET = 10
ATX_SEARCH_MAX = 60
DEFAULT_PREMIUM = 0.15

# BuyWander: the Salt Lake City store, the only one within pickup range.
BW_SEARCH_URL = "https://bwapi.buywander.com/api/site/v1/Auctions/search"
BW_ORIGIN = "https://buywander.com"
BW_STORE_ID = "08dde114-da37-1ddb-6c02-e090d6310000"
BW_SOURCE = "buywander"
BW_LABEL = "BuyWander"
BW_LOCATION = "Salt Lake City"
# BuyWander lots the run must get approved and the most it may search trying
# (operator decision 2026-11-27). BUYWANDER_BW_TARGET / BUYWANDER_BW_SEARCH_MAX
# override; a target of 0 turns BuyWander off.
BW_TARGET = 10
BW_SEARCH_MAX = 40
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"

AUCTION_QUERY = """query AuctionsByAuctioneerSearch($auctioneerId: Int, $pageNumber: Int, $pageLength: Int) {
  auctionSearch(input: {auctioneerId: $auctioneerId}, pageNumber: $pageNumber, pageLength: $pageLength) {
    pagedResults { totalCount results { auction { id eventName auctionState { openLotCount } } } }
  }
}"""

LOT_QUERY = """query LotSearch($auctionId: Int = null, $pageNumber: Int!, $pageLength: Int!, $status: AuctionLotStatus = null, $countAsView: Boolean = true) {
  lotSearch(input: {auctionId: $auctionId, status: $status, countAsView: $countAsView}, pageNumber: $pageNumber, pageLength: $pageLength, sortDirection: DESC) {
    pagedResults {
      totalCount
      results {
        id lotNumber lead description quantity
        auction { id eventName bidCloseDateTime buyerPremium currencyAbbreviation }
        lotState { bidCount highBid minBid isClosed status timeLeftSeconds }
      }
    }
  }
}"""

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


# --- parsing (pure) -----------------------------------------------------------

def parse_msrp(description):
    """Dollar value of the "est.MSRP: $212" line, or None."""
    m = re.search(r"est\.?\s*MSRP\s*:\s*\$?\s*([\d,]+(?:\.\d+)?)", description or "", re.I)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


def parse_field(description, label):
    """Value of a "Label: value" line in the lot description, or None."""
    m = re.search(r"^[ \t]*" + re.escape(label) + r"[ \t]*:[ \t]*(.+?)[ \t]*$", description or "", re.I | re.M)
    return m.group(1).strip() if m else None


def yes_only(value):
    """'Yes'/'Unknown' answers are worth passing on; 'No' and blanks are not."""
    return value if value and value.strip().lower() not in ("no", "n/a", "none") else None


def clean_condition(raw):
    """'*NEW   CANCELED DELIVERY' -> 'New, canceled delivery'; 'USED_' -> 'Used'."""
    if not raw:
        return "Unknown"
    words = re.sub(r"[*^_]", " ", raw).split()
    if not words:
        return "Unknown"
    head, rest = words[0].capitalize(), " ".join(words[1:]).lower()
    return f"{head}, {rest}" if rest else head


def parse_premium(text):
    """Buyer's premium fraction from "15% Buyer's Premium Added to each lot"."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text or "")
    if not m:
        return DEFAULT_PREMIUM
    v = float(m.group(1)) / 100
    return v if 0 <= v < 1 else DEFAULT_PREMIUM


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def lot_url(host, lot_id, lead):
    slug = slugify(lead)
    return f"https://{host}/lot/{lot_id}/{slug}" if slug else f"https://{host}/lot/{lot_id}"


def iso_utc(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_lot(raw, now, src, tax_rate=None):
    """One GraphQL lot -> the record the scan uses, or None when it is not a
    priced product (closed, an info lot, no MSRP, a non-USD sale)."""
    state = raw.get("lotState") or {}
    auction = raw.get("auction") or {}
    if state.get("isClosed") or state.get("status") != "OPEN":
        return None
    if (auction.get("currencyAbbreviation") or "USD") != "USD":
        return None
    description = raw.get("description") or ""
    retail = parse_msrp(description)
    if retail is None:
        return None
    premium = parse_premium(auction.get("buyerPremium"))
    tax_rate = src["tax_rate"] if tax_rate is None else tax_rate
    seconds = state.get("timeLeftSeconds")
    if isinstance(seconds, (int, float)) and seconds > 0:
        ends = iso_utc(now + datetime.timedelta(seconds=seconds))
    else:
        ends = auction.get("bidCloseDateTime") or ""
    title = " ".join((raw.get("lead") or "").split())
    return {
        "id": f"{ID_PREFIX}{raw['id']}",
        "lot_number": raw.get("lotNumber") or "",
        "source": src["source"],
        "label": src["label"],
        "pickup": src["pickup"],
        "url": lot_url(src["host"], raw["id"], title),
        "title": title,
        "retail": retail,
        "bid": float(state.get("highBid") or 0),
        "bid_count": int(state.get("bidCount") or 0),
        "ends": ends,
        "condition": clean_condition(parse_field(description, "Condition")),
        "brand": parse_field(description, "Brand"),
        "model": parse_field(description, "Model"),
        "upc": parse_field(description, "UPC"),
        "asin": parse_field(description, "ASIN"),
        "notes": parse_field(description, "Notes"),
        # What the auction house found wrong with it; None when it reported nothing.
        "damage": parse_field(description, "Damage Description") or yes_only(parse_field(description, "Damaged?")),
        "missing_parts": parse_field(description, "Missing Parts Description") or yes_only(parse_field(description, "Missing Parts?")),
        "functional": parse_field(description, "Functional?"),
        "quantity": raw.get("quantity") or 1,
        "auction": auction.get("eventName") or "",
        "buyer_cost_rate": round((1 + premium) * (1 + tax_rate) - 1, 4),
        "buyer_premium": premium,
    }


def select_lots(lots, seen_ids, floor=RETAIL_FLOOR):
    """(lots at or above the floor, the new ones highest MSRP first). Takes
    the to_lot records of one house."""
    eligible = [lot for lot in lots if lot and lot["retail"] >= floor]
    seen = set(seen_ids)
    fresh = [lot for lot in eligible if lot["id"] not in seen]
    fresh.sort(key=lambda lot: (-lot["retail"], lot["id"]))
    return eligible, fresh


def atx_max_bid(median, rule, buyer_cost_rate):
    """Same rule as suggestedMaxBid in dashboard/lib/buywander.ts, with the
    ATX buyer cost (premium and sales tax) in place of BuyWander's."""
    net = median * rule["sale_price_share"] * (1 - rule["ebay_fee_rate"])
    return max(0, math.floor(net * (1 - rule["target_margin"]) / (1 + buyer_cost_rate)))


def bw_lot(raw):
    """One BuyWander search item -> the record the scan uses, or None."""
    auction = (raw or {}).get("auction") or {}
    item = auction.get("item") or {}
    if not auction.get("id") or not isinstance(item.get("price"), (int, float)):
        return None
    return {
        "id": auction["id"],
        "source": BW_SOURCE,
        "label": BW_LABEL,
        "pickup": BW_LOCATION,
        "url": f"{BW_ORIGIN}/auctions?auctionId={auction['id']}",
        "title": " ".join(str(item.get("title") or "").split()),
        "retail": float(item["price"]),
        "bid": float((auction.get("winningBid") or {}).get("amount") or 0),
        "ends": auction.get("endDate") or "",
        "started": auction.get("startDate") or "",
        "condition": item.get("condition") or "Unknown",
        "category": " ".join(str(item.get("categoryName") or "").split()),
        "type": item.get("type"),
        "bwsku": item.get("bwsku") or "",
        "size": item.get("sizeDescription"),
        "notes": item.get("publicNotes"),
    }


def select_bw_lots(raw_items, seen_ids, floor=RETAIL_FLOOR):
    """(lots at or above the floor, the new ones newest first). Pure."""
    eligible = [lot for lot in (bw_lot(r) for r in raw_items) if lot and lot["retail"] >= floor]
    seen = set(seen_ids)
    fresh = [lot for lot in eligible if lot["id"] not in seen]
    fresh.sort(key=lambda lot: lot["started"], reverse=True)
    return eligible, fresh


def make_batch(pool, offset, count):
    """The next `count` lots of a pool as one Claude session's work:
    {"lots": [...], "labels": [each house in it, in order]}. Pure."""
    lots = pool.get("lots", [])[offset:offset + count]
    labels = []
    for lot in lots:
        if lot["label"] not in labels:
            labels.append(lot["label"])
    return {"lots": lots, "labels": labels}


def merge_outputs(outputs):
    """The batch outputs joined, in batch order. Pure."""
    merged = {"finds": [], "skipped": [], "notes": ""}
    notes = []
    for out in outputs:
        merged["finds"].extend(out.get("finds") or [])
        merged["skipped"].extend(out.get("skipped") or [])
        if str(out.get("notes") or "").strip():
            notes.append(str(out["notes"]).strip())
    merged["notes"] = "\n".join(notes)
    return merged


def finalize_output(output, pools, rule, now=None):
    """The scan output the dashboard accepts. The model's output carries only
    ids, `bulky` and the eBay comps; titles, prices, bids, end times and links
    come from the pools, and a lot no pool offered is dropped (never store an
    invented one). Pure apart from the clock."""
    lots = {}
    for pool in pools:
        for lot in pool.get("lots", []):
            lots[lot["id"]] = lot
    finds = []
    for find in output.get("finds", []):
        lot = lots.get(find.get("auction_id"))
        if lot is None:
            continue
        ebay = dict(find.get("ebay") or {})
        ebay.setdefault("median_sold", None)
        ebay.setdefault("comp_count", 0)
        ebay.setdefault("search_url", "")
        record = {
            "auction_id": lot["id"],
            "url": lot["url"],
            "title": lot["title"],
            "retail_value": lot["retail"],
            "current_bid": lot["bid"],
            "ends_at": lot["ends"],
            "condition": lot["condition"],
            "bulky": find.get("bulky") is True,
        }
        if lot["source"] == BW_SOURCE:
            record.update(category=lot.get("category") or "", bwsku=lot.get("bwsku") or "",
                          size_description=lot.get("size"))
        else:
            note = re.sub(r"\s*\|?\s*ATX (?:max bid|adds) .*$", "", ebay.get("note") or "").strip()
            median = ebay.get("median_sold")
            pct = f"{lot['buyer_premium'] * 100:g}%"
            if isinstance(median, (int, float)) and median > 0:
                bid = atx_max_bid(median, rule, lot["buyer_cost_rate"])
                tail = f"ATX max bid ${bid} after the {pct} buyer's premium and sales tax; pickup in {lot['pickup']}"
            else:
                tail = f"ATX adds a {pct} buyer's premium and sales tax; pickup in {lot['pickup']}"
            ebay["note"] = f"{note} | {tail}" if note else tail
            record.update(category=lot["label"], bwsku=f"lot {lot['lot_number']}" if lot["lot_number"] else "",
                          size_description=None, source=lot["source"], buyer_cost_rate=lot["buyer_cost_rate"])
        record["ebay"] = ebay
        finds.append(record)
    skipped = []
    for skip in output.get("skipped") or []:
        lot = lots.get(skip.get("auction_id"))
        if lot is None:
            continue
        entry = {"auction_id": lot["id"], "url": lot["url"], "title": lot["title"],
                 "retail_value": lot["retail"], "reason": str(skip.get("reason") or "skipped")}
        if lot["source"] != BW_SOURCE:
            entry["source"] = lot["source"]
        skipped.append(entry)

    handled = {f["auction_id"] for f in finds} | {s["auction_id"] for s in skipped}
    scanned, have = [], set()
    notes = [str(output.get("notes") or "").strip()]
    places = []
    for pool in pools:
        for sid in pool.get("scanned_ids", []):
            if sid not in have:
                have.add(sid)
                scanned.append(sid)
        for info in pool.get("sources", []):
            label = info["label"]
            if info.get("error"):
                notes.append(f"{label}: lots could not be read ({info['error']})")
                continue
            if info.get("off"):
                continue
            places.append(info.get("place") or label)
            offered = [lot["id"] for lot in pool.get("lots", []) if lot["source"] == info["source"]]
            waiting = len([i for i in offered if i not in handled])
            notes.append(
                f"{label}: {info.get('eligible_count', 0)} open lots at ${RETAIL_FLOOR}+ retail, "
                f"{waiting} new ones left for later runs"
            )
    if any(lot["source"] != BW_SOURCE for lot in lots.values()):
        notes.append("ATX lots without an MSRP line are not scanned")
    return {
        "scanned_at": iso_utc(now or datetime.datetime.now(datetime.timezone.utc)),
        "location": " + ".join(places),
        "scanned_ids": scanned,
        "finds": finds,
        "skipped": skipped,
        "notes": "\n".join(n for n in notes if n),
    }


# --- I/O ----------------------------------------------------------------------

def read_env(name):
    """process env first, then the project-root .env.local (nothing auto-loads it)."""
    if os.environ.get(name):
        return os.environ[name]
    try:
        with open(os.path.join(PROJECT_ROOT, ".env.local"), encoding="utf8") as fh:
            for line in fh:
                m = re.match(r"^(?:export\s+)?" + re.escape(name) + r"=(.*)$", line.strip())
                if m:
                    return m.group(1).strip().strip("\"'")
    except OSError:
        pass
    return None


def env_fraction(name, fallback, allow_one=False):
    try:
        v = float(read_env(name) or "")
    except ValueError:
        return fallback
    ok = (0 < v <= 1) if allow_one else (0 <= v < 1)
    return v if ok else fallback


def env_count(name, fallback):
    try:
        v = int(read_env(name) or "")
    except ValueError:
        return fallback
    return v if v >= 0 else fallback


def bid_rule():
    """Mirrors bidRuleFromEnv in dashboard/lib/buywander.ts."""
    return {
        "sale_price_share": env_fraction("BUYWANDER_SALE_PRICE_SHARE", 0.75, allow_one=True),
        "ebay_fee_rate": env_fraction("BUYWANDER_EBAY_FEE_RATE", 0.136),
        "target_margin": env_fraction("BUYWANDER_TARGET_MARGIN", 0.4),
    }


def graphql(host, operation, query, variables):
    body = json.dumps({"operationName": operation, "variables": variables, "query": query}).encode()
    req = urllib.request.Request(f"https://{host}/graphql", data=body, headers={
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": f"https://{host}",
        "Referer": f"https://{host}/",
        "User-Agent": USER_AGENT,
        # The portal filter: on a portal host it limits the answer to that house.
        "SITE_SUBDOMAIN": host,
    })
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.loads(res.read().decode("utf8"))
    if data.get("errors"):
        raise RuntimeError(str(data["errors"][0].get("message", data["errors"]))[:200])
    return data["data"]


def fetch_lots(host, auction_id=None):
    lots = []
    for page in range(1, MAX_PAGES + 1):
        paged = graphql(host, "LotSearch", LOT_QUERY, {
            "auctionId": auction_id, "pageNumber": page, "pageLength": PAGE_LENGTH,
            "status": "OPEN", "countAsView": False,
        })["lotSearch"]["pagedResults"]
        results = paged.get("results") or []
        lots.extend(results)
        if not results or len(lots) >= (paged.get("totalCount") or 0):
            break
        time.sleep(1)
    return lots


def fetch_source(src):
    """Every open lot of one house, as raw GraphQL records."""
    if not src["auctioneer_id"]:
        return fetch_lots(src["host"])
    paged = graphql(src["host"], "AuctionsByAuctioneerSearch", AUCTION_QUERY, {
        "auctioneerId": src["auctioneer_id"], "pageNumber": 1, "pageLength": 50,
    })["auctionSearch"]["pagedResults"]
    lots = []
    for result in paged.get("results") or []:
        auction = result.get("auction") or {}
        if ((auction.get("auctionState") or {}).get("openLotCount") or 0) <= 0:
            continue
        time.sleep(1)
        # A lot must belong to the auction asked for: never trust a site-wide answer.
        lots.extend(lot for lot in fetch_lots(src["host"], auction["id"])
                    if (lot.get("auction") or {}).get("id") == auction["id"])
    return lots


def cmd_fetch(seen_path, out_path):
    now = datetime.datetime.now(datetime.timezone.utc)
    try:
        with open(seen_path, encoding="utf8") as fh:
            seen_ids = json.load(fh).get("ids", [])
    except (OSError, ValueError):
        seen_ids = []
    tax_override = env_fraction("BUYWANDER_ATX_TAX_RATE", None)
    target = env_count("BUYWANDER_ATX_TARGET", ATX_TARGET)
    sources, scanned, offered = [], [], []
    for src in SOURCES:
        info = {"source": src["source"], "label": src["label"], "error": None, "off": target <= 0,
                "open_lot_count": 0, "eligible_count": 0, "new_count": 0}
        sources.append(info)
        if target <= 0:
            continue
        try:
            raw = fetch_source(src)
            lots = [to_lot(r, now, src, tax_override) for r in raw]
            eligible, fresh = select_lots(lots, seen_ids)
            info.update(open_lot_count=len(raw), eligible_count=len(eligible), new_count=len(fresh))
            scanned.extend(lot["id"] for lot in eligible)
            offered.extend(fresh)
            print(f"atx: {src['label']}: {len(raw)} open lots, {len(eligible)} at ${RETAIL_FLOOR}+ MSRP, {len(fresh)} new")
        except Exception as err:  # the scan carries on with the other sources
            info["error"] = f"{type(err).__name__}: {err}"[:300]
            print(f"atx: {src['label']}: fetch failed: {info['error']}")
    failed = [i for i in sources if i["error"]]
    result = {
        "fetched_at": iso_utc(now),
        # Set only when no house could be read; per-house errors are in `sources`.
        "error": "; ".join(f"{i['label']}: {i['error']}" for i in failed) if len(failed) == len(sources) else None,
        "sources": sources,
        "target": target,
        "search_max": env_count("BUYWANDER_ATX_SEARCH_MAX", ATX_SEARCH_MAX),
        "scanned_ids": scanned,
        # Every new lot, house by house in pricing order, each highest MSRP first.
        "lots": offered,
    }
    with open(out_path, "w", encoding="utf8") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")


def cmd_finalize(output_path, pool_paths):
    with open(output_path, encoding="utf8") as fh:
        output = json.load(fh)
    pools = []
    for path in pool_paths:
        with open(path, encoding="utf8") as fh:
            pools.append(json.load(fh))
    final = finalize_output(output, pools, bid_rule())
    tmp = output_path + ".tmp"
    with open(tmp, "w", encoding="utf8") as fh:
        json.dump(final, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, output_path)
    print(f"finalize: {len(final['finds'])} finds, {len(final['skipped'])} skipped")


def fetch_bw_items():
    body = json.dumps({"pageNumber": 1, "pageSize": 200, "storeLocationIds": [BW_STORE_ID],
                       "minRetailPrice": RETAIL_FLOOR, "sortBy": "NewArrivals"}).encode()
    req = urllib.request.Request(BW_SEARCH_URL, data=body, headers={
        "Content-Type": "application/json", "Accept": "application/json",
        "Origin": BW_ORIGIN, "User-Agent": USER_AGENT,
    })
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode("utf8")).get("items") or []


def cmd_bwfetch(seen_path, out_path):
    now = datetime.datetime.now(datetime.timezone.utc)
    try:
        with open(seen_path, encoding="utf8") as fh:
            seen_ids = json.load(fh).get("ids", [])
    except (OSError, ValueError):
        seen_ids = []
    target = env_count("BUYWANDER_BW_TARGET", BW_TARGET)
    info = {"source": BW_SOURCE, "label": BW_LABEL, "place": BW_LOCATION, "error": None, "off": target <= 0,
            "open_lot_count": 0, "eligible_count": 0, "new_count": 0}
    scanned, fresh = [], []
    if target > 0:
        try:
            items = fetch_bw_items()
            eligible, fresh = select_bw_lots(items, seen_ids)
            scanned = [lot["id"] for lot in eligible]
            info.update(open_lot_count=len(items), eligible_count=len(eligible), new_count=len(fresh))
            print(f"buywander: {len(eligible)} open lots at ${RETAIL_FLOOR}+ retail, {len(fresh)} new")
        except Exception as err:
            info["error"] = f"{type(err).__name__}: {err}"[:300]
            print(f"buywander: fetch failed: {info['error']}")
    result = {
        "fetched_at": iso_utc(now), "error": info["error"], "sources": [info],
        "target": target, "search_max": env_count("BUYWANDER_BW_SEARCH_MAX", BW_SEARCH_MAX),
        "scanned_ids": scanned, "lots": fresh,
    }
    with open(out_path, "w", encoding="utf8") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")


def cmd_batch(pool_path, offset, count, out_path):
    with open(pool_path, encoding="utf8") as fh:
        pool = json.load(fh)
    batch = make_batch(pool, offset, count)
    with open(out_path, "w", encoding="utf8") as fh:
        json.dump(batch, fh, indent=2)
        fh.write("\n")
    print(len(batch["lots"]), " and ".join(batch["labels"]) or "none")


def cmd_merge(output_path, paths):
    outputs = []
    for path in paths:
        try:
            with open(path, encoding="utf8") as fh:
                outputs.append(json.load(fh))
        except (OSError, ValueError):
            print(f"merge: skipping unreadable batch output {path}", file=sys.stderr)
    with open(output_path, "w", encoding="utf8") as fh:
        json.dump(merge_outputs(outputs), fh, indent=2)
        fh.write("\n")


def main(argv):
    if len(argv) == 6 and argv[1] == "batch":
        cmd_batch(argv[2], int(argv[3]), int(argv[4]), argv[5])
    elif len(argv) >= 3 and argv[1] == "merge":
        cmd_merge(argv[2], argv[3:])
    elif len(argv) == 4 and argv[1] == "fetch":
        cmd_fetch(argv[2], argv[3])
    elif len(argv) == 4 and argv[1] == "bwfetch":
        cmd_bwfetch(argv[2], argv[3])
    elif len(argv) >= 4 and argv[1] == "finalize":
        cmd_finalize(argv[2], argv[3:])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
