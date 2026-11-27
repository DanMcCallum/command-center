#!/usr/bin/env python3
"""ATX Auctions Ogden (HiBid) side of the nightly deal scan.

ATX Ogden sells liquidation lots on a HiBid portal, pickup only in Ogden.
The catalog is public: the portal's own GraphQL endpoint answers without a
login, so the lots are read here with plain HTTP instead of in Chrome.

  atx.py fetch <seen.json> <atx.json>
      Read every open lot, keep the ones whose "est.MSRP" is at or above the
      retail floor, and write the new ones (not in the seen list), highest
      MSRP first, for the Claude run to price against Terapeak.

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

PORTAL_HOST = "atxauctionsogden.hibid.com"
PORTAL_URL = "https://" + PORTAL_HOST
SOURCE = "atx_ogden"
SOURCE_LABEL = "ATX Ogden"
ID_PREFIX = "atx-"
RETAIL_FLOOR = 400
PAGE_LENGTH = 100
MAX_PAGES = 30
# How many new lots the Claude run is shown; it prices the first ATX_MAX it can.
CANDIDATE_LIMIT = 30
DEFAULT_PREMIUM = 0.15
# Combined sales tax in Ogden (Weber County); BUYWANDER_ATX_TAX_RATE overrides.
ATX_TAX_RATE = 0.0725
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"

LOT_QUERY = """query LotSearch($pageNumber: Int!, $pageLength: Int!, $status: AuctionLotStatus = null, $countAsView: Boolean = true) {
  lotSearch(input: {status: $status, countAsView: $countAsView}, pageNumber: $pageNumber, pageLength: $pageLength, sortDirection: DESC) {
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
    """'*NEW   CANCELED DELIVERY' -> 'New, canceled delivery'."""
    if not raw:
        return "Unknown"
    words = re.sub(r"[*^]", "", raw).split()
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


def lot_url(lot_id, lead):
    slug = slugify(lead)
    return f"{PORTAL_URL}/lot/{lot_id}/{slug}" if slug else f"{PORTAL_URL}/lot/{lot_id}"


def iso_utc(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_lot(raw, now, tax_rate):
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
    seconds = state.get("timeLeftSeconds")
    if isinstance(seconds, (int, float)) and seconds > 0:
        ends = iso_utc(now + datetime.timedelta(seconds=seconds))
    else:
        ends = auction.get("bidCloseDateTime") or ""
    title = " ".join((raw.get("lead") or "").split())
    return {
        "id": f"{ID_PREFIX}{raw['id']}",
        "lot_number": raw.get("lotNumber") or "",
        "url": lot_url(raw["id"], title),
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


def select_lots(raw_lots, seen_ids, now, tax_rate, floor=RETAIL_FLOOR):
    """(every open lot at or above the floor, the new ones highest MSRP first)."""
    eligible = []
    for raw in raw_lots:
        lot = to_lot(raw, now, tax_rate)
        if lot and lot["retail"] >= floor:
            eligible.append(lot)
    seen = set(seen_ids)
    fresh = [lot for lot in eligible if lot["id"] not in seen]
    fresh.sort(key=lambda lot: (-lot["retail"], lot["id"]))
    return eligible, fresh


def atx_max_bid(median, rule, buyer_cost_rate):
    """Same rule as suggestedMaxBid in dashboard/lib/buywander.ts, with the
    ATX buyer cost (premium and sales tax) in place of BuyWander's."""
    net = median * rule["sale_price_share"] * (1 - rule["ebay_fee_rate"])
    return max(0, math.floor(net * (1 - rule["target_margin"]) / (1 + buyer_cost_rate)))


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
            tail = f"ATX max bid ${bid} after the {pct} buyer's premium and sales tax; pickup in Ogden"
        else:
            tail = f"ATX adds a {pct} buyer's premium and sales tax; pickup in Ogden"
        ebay["note"] = f"{note} | {tail}" if note else tail
        finds.append({
            **find,
            "url": lot["url"],
            "title": lot["title"],
            "retail_value": lot["retail"],
            "current_bid": lot["bid"],
            "ends_at": lot["ends"],
            "condition": lot["condition"],
            "category": SOURCE_LABEL,
            "bwsku": f"lot {lot['lot_number']}" if lot["lot_number"] else "",
            "size_description": None,
            "source": SOURCE,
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
            skip = {**skip, "url": lot["url"], "title": lot["title"], "retail_value": lot["retail"], "source": SOURCE}
        skipped.append(skip)

    scanned = list(output.get("scanned_ids") or [])
    have = set(scanned)
    for sid in atx.get("scanned_ids", []):
        if sid not in have:
            scanned.append(sid)
            have.add(sid)

    notes = [str(output.get("notes") or "").strip()]
    if atx.get("error"):
        notes.append(f"{SOURCE_LABEL}: lots could not be read ({atx['error']})")
    else:
        handled = {f["auction_id"] for f in finds} | {s.get("auction_id") for s in skipped}
        waiting = atx.get("new_count", 0) - len([i for i in handled if i in lots])
        notes.append(
            f"{SOURCE_LABEL}: {atx.get('eligible_count', 0)} open lots at ${RETAIL_FLOOR}+ MSRP, "
            f"{max(0, waiting)} new ones left for later runs; lots without an MSRP line are not scanned"
        )
    location = str(output.get("location") or "").strip()
    if not atx.get("error") and SOURCE_LABEL not in location:
        location = f"{SOURCE_LABEL} + {location}" if location else SOURCE_LABEL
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


def bid_rule():
    """Mirrors bidRuleFromEnv in dashboard/lib/buywander.ts."""
    return {
        "sale_price_share": env_fraction("BUYWANDER_SALE_PRICE_SHARE", 0.75, allow_one=True),
        "ebay_fee_rate": env_fraction("BUYWANDER_EBAY_FEE_RATE", 0.136),
        "target_margin": env_fraction("BUYWANDER_TARGET_MARGIN", 0.4),
    }


def graphql(page):
    body = json.dumps({
        "operationName": "LotSearch",
        "variables": {"pageNumber": page, "pageLength": PAGE_LENGTH, "status": "OPEN", "countAsView": False},
        "query": LOT_QUERY,
    }).encode()
    req = urllib.request.Request(PORTAL_URL + "/graphql", data=body, headers={
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": PORTAL_URL,
        "Referer": PORTAL_URL + "/",
        "User-Agent": USER_AGENT,
        # The portal filter: without it the API answers for all of hibid.com.
        "SITE_SUBDOMAIN": PORTAL_HOST,
    })
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.loads(res.read().decode("utf8"))
    if data.get("errors"):
        raise RuntimeError(str(data["errors"][0].get("message", data["errors"]))[:200])
    return data["data"]["lotSearch"]["pagedResults"]


def fetch_all():
    lots, total = [], None
    for page in range(1, MAX_PAGES + 1):
        paged = graphql(page)
        total = paged.get("totalCount") or 0
        results = paged.get("results") or []
        lots.extend(results)
        if not results or len(lots) >= total:
            break
        time.sleep(1)
    return lots


def cmd_fetch(seen_path, out_path):
    now = datetime.datetime.now(datetime.timezone.utc)
    result = {
        "source": SOURCE, "portal": PORTAL_URL, "fetched_at": iso_utc(now),
        "error": None, "eligible_count": 0, "new_count": 0, "scanned_ids": [], "lots": [],
    }
    try:
        with open(seen_path, encoding="utf8") as fh:
            seen_ids = json.load(fh).get("ids", [])
    except (OSError, ValueError):
        seen_ids = []
    try:
        raw = fetch_all()
        eligible, fresh = select_lots(raw, seen_ids, now, env_fraction("BUYWANDER_ATX_TAX_RATE", ATX_TAX_RATE))
        result.update(
            open_lot_count=len(raw), eligible_count=len(eligible), new_count=len(fresh),
            scanned_ids=[lot["id"] for lot in eligible], lots=fresh[:CANDIDATE_LIMIT],
        )
    except Exception as err:  # the scan carries on with BuyWander alone
        result["error"] = f"{type(err).__name__}: {err}"[:300]
    with open(out_path, "w", encoding="utf8") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")
    if result["error"]:
        print(f"atx: fetch failed: {result['error']}")
    else:
        print(f"atx: {result.get('open_lot_count', 0)} open lots, {result['eligible_count']} at ${RETAIL_FLOOR}+ MSRP, {result['new_count']} new")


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
    n = len([f for f in final["finds"] if f.get("source") == SOURCE])
    print(f"atx: {n} ATX finds in the output")


def main(argv):
    if len(argv) == 4 and argv[1] == "fetch":
        cmd_fetch(argv[2], argv[3])
    elif len(argv) == 4 and argv[1] == "finalize":
        cmd_finalize(argv[2], argv[3])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
