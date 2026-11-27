#!/usr/bin/env python3
"""ATX Auctions (HiBid) side of the nightly deal scan.

ATX sells liquidation lots on HiBid, local pickup only, from two houses:
ATX Auctions Ogden (its own portal) and ATX Auctions Utah in Salt Lake City
(HiBid company 88566). The catalogs are public: HiBid's GraphQL endpoint
answers without a login, so the lots are read here with plain HTTP instead of
in Chrome. Each house has its own number of pricing slots per run.

  atx.py fetch <seen.json> <atx.json>
      Read every open lot of every source, keep the ones whose "est.MSRP" is
      at or above the retail floor, and write the new ones (not in the seen
      list), highest MSRP first, for the Claude run to price against Terapeak.

  atx.py split <atx.json> <dir> <batch size> <buywander budget>
      Cut the run into batches of at most <batch size> lots, one Claude
      session each (one long session ran out of room on 2026-11-27 after 11
      lots): batch-NN.json files, ATX houses first, BuyWander last. Prints
      the file names.

  atx.py merge <output.json> <batch output>...
      Join the batch outputs into one scan output.

  atx.py finalize <output.json> <atx.json>
      After the Claude run: overwrite the facts of each ATX find with the
      values fetched here (the model only supplies the eBay comps), add the
      ATX ids to scanned_ids, and write the ATX max bid into the find's note.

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
# `max` is how many of the house's lots one run prices (operator decision
# 2026-11-27: 20 Ogden, 10 Salt Lake); the env var named in `max_env`
# overrides it and 0 turns the house off. Listed in pricing order.
SOURCES = [
    {"source": "atx_ogden", "label": "ATX Ogden", "pickup": "Ogden",
     "host": "atxauctionsogden.hibid.com", "auctioneer_id": None, "tax_rate": 0.0725,
     "max": 20, "max_env": "BUYWANDER_ATX_OGDEN_MAX"},
    {"source": "atx_slc", "label": "ATX Salt Lake", "pickup": "Salt Lake City",
     "host": "hibid.com", "auctioneer_id": 88566, "tax_rate": 0.0845,
     "max": 10, "max_env": "BUYWANDER_ATX_SLC_MAX"},
]
SOURCE_BY_KEY = {src["source"]: src for src in SOURCES}
# HiBid lot ids are unique across the whole site, so one prefix serves every house.
ID_PREFIX = "atx-"
RETAIL_FLOOR = 400
PAGE_LENGTH = 100
MAX_PAGES = 30
# The Claude run is shown each house's max plus this many spare lots, for the
# ones its skip rules turn away.
SPARE_CANDIDATES = 5
DEFAULT_PREMIUM = 0.15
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


def split_batches(atx, batch_size, bw_budget):
    """The run as a list of batches, each one Claude session's worth of work:
    {"sources": [one house with its share of the cap], "lots": [...],
    "bw_max": 0}, then a last one for BuyWander alone. A house's spare
    candidates are shared out so every batch has a couple. Pure."""
    batches = []
    for info in atx.get("sources", []):
        cap = info.get("max", 0)
        lots = [lot for lot in atx.get("lots", []) if lot["source"] == info["source"]]
        if info.get("error") or cap <= 0 or not lots:
            continue
        parts = -(-cap // batch_size)
        per = -(-len(lots) // parts)
        for i in range(parts):
            chunk = lots[i * per:(i + 1) * per]
            share = min(batch_size, cap - i * batch_size)
            if chunk and share > 0:
                batches.append({"sources": [{"source": info["source"], "label": info["label"], "max": share}],
                                "lots": chunk, "bw_max": 0})
    if bw_budget > 0:
        batches.append({"sources": [], "lots": [], "bw_max": bw_budget})
    return batches


def merge_outputs(outputs):
    """One scan output from the batch outputs, in batch order. Pure."""
    merged = {"scanned_at": "", "location": "", "scanned_ids": [], "finds": [], "skipped": [], "notes": ""}
    notes, seen_ids = [], set()
    for out in outputs:
        merged["scanned_at"] = merged["scanned_at"] or str(out.get("scanned_at") or "")
        merged["location"] = merged["location"] or str(out.get("location") or "")
        for sid in out.get("scanned_ids") or []:
            if sid not in seen_ids:
                seen_ids.add(sid)
                merged["scanned_ids"].append(sid)
        merged["finds"].extend(out.get("finds") or [])
        merged["skipped"].extend(out.get("skipped") or [])
        if str(out.get("notes") or "").strip():
            notes.append(str(out["notes"]).strip())
    merged["scanned_at"] = merged["scanned_at"] or iso_utc(datetime.datetime.now(datetime.timezone.utc))
    merged["notes"] = "\n".join(notes)
    return merged


def finalize_output(output, atx, rule):
    """Returns the output with ATX finds corrected from the fetched lots. Pure."""
    lots = {lot["id"]: lot for lot in atx.get("lots", [])}
    finds = []
    for find in output.get("finds", []):
        fid = find.get("auction_id")
        if not isinstance(fid, str) or not fid.startswith(ID_PREFIX):
            finds.append(find)
            continue
        lot = lots.get(fid)
        if lot is None:
            continue  # not a lot this run offered; never store an invented one
        ebay = dict(find.get("ebay") or {})
        note = re.sub(r"\s*\|?\s*ATX (?:max bid|adds) .*$", "", ebay.get("note") or "").strip()
        median = ebay.get("median_sold")
        pct = f"{lot['buyer_premium'] * 100:g}%"
        if isinstance(median, (int, float)) and median > 0:
            bid = atx_max_bid(median, rule, lot["buyer_cost_rate"])
            tail = f"ATX max bid ${bid} after the {pct} buyer's premium and sales tax; pickup in {lot['pickup']}"
        else:
            tail = f"ATX adds a {pct} buyer's premium and sales tax; pickup in {lot['pickup']}"
        ebay["note"] = f"{note} | {tail}" if note else tail
        finds.append({
            **find,
            "url": lot["url"],
            "title": lot["title"],
            "retail_value": lot["retail"],
            "current_bid": lot["bid"],
            "ends_at": lot["ends"],
            "condition": lot["condition"],
            "category": lot["label"],
            "bwsku": f"lot {lot['lot_number']}" if lot["lot_number"] else "",
            "size_description": None,
            "source": lot["source"],
            "buyer_cost_rate": lot["buyer_cost_rate"],
            "ebay": ebay,
        })
    skipped = []
    for skip in output.get("skipped") or []:
        sid = skip.get("auction_id")
        if isinstance(sid, str) and sid.startswith(ID_PREFIX):
            lot = lots.get(sid)
            if lot is None:
                continue
            skip = {**skip, "url": lot["url"], "title": lot["title"], "retail_value": lot["retail"], "source": lot["source"]}
        skipped.append(skip)

    scanned = list(output.get("scanned_ids") or [])
    have = set(scanned)
    for sid in atx.get("scanned_ids", []):
        if sid not in have:
            scanned.append(sid)
            have.add(sid)

    notes = [str(output.get("notes") or "").strip()]
    handled = {f["auction_id"] for f in finds} | {s.get("auction_id") for s in skipped}
    labels = []
    for info in atx.get("sources", []):
        label = info["label"]
        if info.get("max", 1) <= 0:
            continue
        if info.get("error"):
            notes.append(f"{label}: lots could not be read ({info['error']})")
            continue
        labels.append(label)
        offered = [lot["id"] for lot in lots.values() if lot["source"] == info["source"]]
        waiting = info.get("new_count", 0) - len([i for i in offered if i in handled])
        notes.append(
            f"{label}: {info.get('eligible_count', 0)} open lots at ${RETAIL_FLOOR}+ MSRP, "
            f"{max(0, waiting)} new ones left for later runs"
        )
    if labels:
        notes.append("ATX lots without an MSRP line are not scanned")
    location = str(output.get("location") or "").strip()
    for label in reversed(labels):
        if label not in location:
            location = f"{label} + {location}" if location else label
    return {
        **output,
        "location": location,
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
    sources, scanned, offered = [], [], []
    for src in SOURCES:
        cap = env_count(src["max_env"], src["max"])
        info = {"source": src["source"], "label": src["label"], "max": cap, "error": None,
                "open_lot_count": 0, "eligible_count": 0, "new_count": 0}
        sources.append(info)
        if cap <= 0:
            continue
        try:
            raw = fetch_source(src)
            lots = [to_lot(r, now, src, tax_override) for r in raw]
            eligible, fresh = select_lots(lots, seen_ids)
            info.update(open_lot_count=len(raw), eligible_count=len(eligible), new_count=len(fresh))
            scanned.extend(lot["id"] for lot in eligible)
            offered.extend(fresh[:cap + SPARE_CANDIDATES])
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
        "max_total": sum(i["max"] for i in sources if not i["error"]),
        "scanned_ids": scanned,
        # House by house in pricing order, each highest MSRP first.
        "lots": offered,
    }
    with open(out_path, "w", encoding="utf8") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")


def cmd_finalize(output_path, atx_path):
    with open(output_path, encoding="utf8") as fh:
        output = json.load(fh)
    with open(atx_path, encoding="utf8") as fh:
        atx = json.load(fh)
    final = finalize_output(output, atx, bid_rule())
    tmp = output_path + ".tmp"
    with open(tmp, "w", encoding="utf8") as fh:
        json.dump(final, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, output_path)
    n = len([f for f in final["finds"] if f.get("source") in SOURCE_BY_KEY])
    print(f"atx: {n} ATX finds in the output")


def cmd_split(atx_path, out_dir, batch_size, bw_budget):
    with open(atx_path, encoding="utf8") as fh:
        atx = json.load(fh)
    for i, batch in enumerate(split_batches(atx, batch_size, bw_budget), 1):
        path = os.path.join(out_dir, f"batch-{i:02d}.json")
        with open(path, "w", encoding="utf8") as fh:
            json.dump(batch, fh, indent=2)
            fh.write("\n")
        print(path)


def cmd_merge(output_path, paths):
    outputs = []
    for path in paths:
        try:
            with open(path, encoding="utf8") as fh:
                outputs.append(json.load(fh))
        except (OSError, ValueError):
            print(f"atx: skipping unreadable batch output {path}", file=sys.stderr)
    with open(output_path, "w", encoding="utf8") as fh:
        json.dump(merge_outputs(outputs), fh, indent=2)
        fh.write("\n")


def main(argv):
    if len(argv) == 6 and argv[1] == "split":
        cmd_split(argv[2], argv[3], int(argv[4]), int(argv[5]))
    elif len(argv) >= 3 and argv[1] == "merge":
        cmd_merge(argv[2], argv[3:])
    elif len(argv) == 4 and argv[1] == "fetch":
        cmd_fetch(argv[2], argv[3])
    elif len(argv) == 4 and argv[1] == "finalize":
        cmd_finalize(argv[2], argv[3])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
