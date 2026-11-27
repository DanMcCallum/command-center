"""Offline tests for atx.py: python3 -m unittest discover -s workers/buywander -p 'atx_test.py'"""
import datetime
import unittest

import atx

NOW = datetime.datetime(2026, 11, 27, 3, 0, 0, tzinfo=datetime.timezone.utc)
OGDEN, SLC = atx.SOURCES
RULE = {"sale_price_share": 0.75, "ebay_fee_rate": 0.136, "target_margin": 0.4}


def raw(lot_id, msrp, bid=0.0, lead="PetSafe Dog Door for Sliding Glass Door", **state):
    desc = "Notes: ^ Inspected\nCondition: *NEW   NOT IN ORIGINAL PACKAGING\nBrand: PetSafe\nModel: ZPA00-18078\nASIN: B0DPHXT3Q4\n\nChoose The Right Size: text"
    if msrp is not None:
        desc = f"est.MSRP: ${msrp}\n" + desc
    return {
        "id": lot_id, "lotNumber": "2m", "lead": lead, "description": desc, "quantity": 1.0,
        "auction": {"id": 1, "eventName": "Overstock", "bidCloseDateTime": "2026-11-29T00:00:00",
                    "buyerPremium": "15% Buyer's Premium Added to each lot", "currencyAbbreviation": "USD"},
        "lotState": {"bidCount": 2, "highBid": bid, "minBid": bid + 1, "isClosed": False, "status": "OPEN",
                     "timeLeftSeconds": 3600.0, **state},
    }


def bw_raw(aid, price, bid, started="2026-11-26T00:00:00Z"):
    return {"auction": {"id": aid, "startDate": started, "endDate": "2026-11-29T02:00:00+00:00",
                        "winningBid": {"amount": bid} if bid else None,
                        "item": {"title": f"Lot {aid}", "price": price, "condition": "AppearsNew", "categoryName": " Strollers ",
                                 "type": "Unique", "bwsku": "SLC-1", "sizeDescription": "A49", "publicNotes": None}}}


class ParseTest(unittest.TestCase):
    def test_msrp(self):
        self.assertEqual(atx.parse_msrp("est.MSRP: $2,299\nNotes: x"), 2299.0)
        self.assertEqual(atx.parse_msrp("est. MSRP: 212.50"), 212.5)
        self.assertIsNone(atx.parse_msrp("Qty: 5 Stakes est. MSRP per Stake $11.50"))
        self.assertIsNone(atx.parse_msrp("Condition: new"))

    def test_fields(self):
        lot = atx.to_lot(raw(7, 500, bid=26.0), NOW, OGDEN)
        self.assertEqual(lot["id"], "atx-7")
        self.assertEqual(lot["condition"], "New, not in original packaging")
        self.assertEqual((lot["brand"], lot["model"], lot["asin"]), ("PetSafe", "ZPA00-18078", "B0DPHXT3Q4"))
        self.assertEqual(lot["url"], "https://atxauctionsogden.hibid.com/lot/7/petsafe-dog-door-for-sliding-glass-door")
        self.assertEqual(lot["ends"], "2026-11-27T04:00:00Z")
        self.assertEqual(lot["bid"], 26.0)
        self.assertEqual(lot["buyer_cost_rate"], 0.2334)
        self.assertEqual((lot["damage"], lot["missing_parts"], lot["functional"]), (None, None, None))
        dented = raw(8, 1609)
        dented["description"] += "\nDamaged?: Yes\nDamage Description: very dented\nMissing Parts?: No\nFunctional?: Unable to Test"
        lot = atx.to_lot(dented, NOW, OGDEN)
        self.assertEqual((lot["damage"], lot["missing_parts"], lot["functional"]), ("very dented", None, "Unable to Test"))

    def test_not_a_product(self):
        self.assertIsNone(atx.to_lot(raw(1, None), NOW, OGDEN))
        self.assertIsNone(atx.to_lot(raw(1, 500, isClosed=True), NOW, OGDEN))

    def test_select(self):
        lots = [atx.to_lot(r, NOW, OGDEN) for r in (raw(1, 399), raw(2, 400), raw(3, 900), raw(5, None))]
        lots.append(atx.to_lot(raw(4, 1200), NOW, SLC))
        lots.append(atx.to_lot(raw(6, 1000), NOW, SLC))
        eligible, fresh = atx.select_lots(lots, ["atx-4"])
        self.assertEqual(sorted(lot["id"] for lot in eligible), ["atx-2", "atx-3", "atx-4", "atx-6"])
        self.assertEqual([lot["id"] for lot in fresh], ["atx-6", "atx-3", "atx-2"])
        self.assertEqual(atx.clean_condition("USED_"), "Used")
        self.assertEqual(atx.clean_condition("NEW OTHER"), "New, other")

    def test_second_house(self):
        lot = atx.to_lot(raw(6, 1000), NOW, SLC)
        self.assertEqual((lot["source"], lot["label"], lot["pickup"]), ("atx_slc", "ATX Salt Lake", "Salt Lake City"))
        self.assertEqual(lot["url"], "https://hibid.com/lot/6/petsafe-dog-door-for-sliding-glass-door")
        self.assertEqual(lot["buyer_cost_rate"], round(1.15 * 1.0845 - 1, 4))
        self.assertEqual(atx.to_lot(raw(6, 1000), NOW, SLC, 0.05)["buyer_cost_rate"], round(1.15 * 1.05 - 1, 4))


class FinalizeTest(unittest.TestCase):
    def setUp(self):
        lots = [atx.to_lot(raw(3, 900, bid=80.0), NOW, OGDEN), atx.to_lot(raw(2, 400), NOW, OGDEN),
                atx.to_lot(raw(6, 1000, bid=10.0), NOW, SLC)]
        self.atx = {"sources": [
                        {"source": "atx_ogden", "label": "ATX Ogden", "error": None, "eligible_count": 5},
                        {"source": "atx_slc", "label": "ATX Salt Lake", "error": None, "eligible_count": 1}],
                    "scanned_ids": ["atx-2", "atx-3", "atx-9"], "lots": lots}
        _, fresh = atx.select_bw_lots([bw_raw("g-1", 899.99, 51), bw_raw("g-2", 450, 0)], [])
        self.bw = {"sources": [{"source": "buywander", "label": "BuyWander", "place": "Salt Lake City",
                                "error": None, "eligible_count": 7}],
                   "scanned_ids": ["g-1", "g-2", "g-old"], "lots": fresh}

    def find(self, fid, median=650, **extra):
        return {"auction_id": fid, "bulky": False,
                "ebay": {"median_sold": median, "comp_count": 3 if median else 0, "units_sold": 5, "match": "exact",
                         "search_url": "https://www.ebay.com/sh/research", "note": "3 listings"}, **extra}

    def run_finalize(self, finds, skipped=(), pools=None):
        out = {"finds": list(finds), "skipped": list(skipped), "notes": ""}
        return atx.finalize_output(out, pools or [self.atx, self.bw], RULE, NOW)

    def test_facts_come_from_the_pools(self):
        out = self.run_finalize([self.find("atx-3", title="wrong", current_bid=1), self.find("g-1")])
        a, b = out["finds"]
        self.assertEqual((a["title"], a["retail_value"], a["current_bid"], a["category"], a["source"]),
                         ("PetSafe Dog Door for Sliding Glass Door", 900.0, 80.0, "ATX Ogden", "atx_ogden"))
        self.assertEqual(a["buyer_cost_rate"], 0.2334)
        # 650 * 0.75 * 0.864 * 0.6 / 1.2334 = 204.9
        self.assertIn("3 listings | ATX max bid $204 after the 15% buyer's premium", a["ebay"]["note"])
        self.assertEqual((b["url"], b["retail_value"], b["current_bid"], b["category"], b["bwsku"], b["size_description"]),
                         ("https://buywander.com/auctions?auctionId=g-1", 899.99, 51.0, "Strollers", "SLC-1", "A49"))
        self.assertNotIn("source", b)
        self.assertEqual(b["ebay"]["note"], "3 listings")
        self.assertEqual(out["scanned_ids"], ["atx-2", "atx-3", "atx-9", "g-1", "g-2", "g-old"])
        self.assertEqual(out["location"], "ATX Ogden + ATX Salt Lake + Salt Lake City")
        self.assertEqual(out["scanned_at"], "2026-11-27T03:00:00Z")
        self.assertIn("ATX Ogden: 5 open lots at $400+ retail, 1 new ones left for later runs", out["notes"])
        self.assertIn("BuyWander: 7 open lots at $400+ retail, 1 new ones left for later runs", out["notes"])

    def test_salt_lake_find_gets_its_own_label_and_pickup(self):
        f = self.run_finalize([self.find("atx-6")])["finds"][0]
        self.assertEqual((f["category"], f["source"], f["current_bid"]), ("ATX Salt Lake", "atx_slc", 10.0))
        self.assertIn("pickup in Salt Lake City", f["ebay"]["note"])

    def test_unknown_ids_are_dropped_and_skips_are_filled_in(self):
        out = self.run_finalize([self.find("atx-777"), self.find("nope"), self.find("atx-2", median=None)],
                                [{"auction_id": "g-2", "reason": "variety pack"}, {"auction_id": "ghost", "reason": "x"}])
        self.assertEqual([f["auction_id"] for f in out["finds"]], ["atx-2"])
        self.assertNotIn("max bid", out["finds"][0]["ebay"]["note"])
        self.assertEqual(out["skipped"], [{"auction_id": "g-2", "url": "https://buywander.com/auctions?auctionId=g-2",
                                           "title": "Lot g-2", "retail_value": 450.0, "reason": "variety pack"}])

    def test_a_find_missing_comp_fields_still_validates(self):
        f = self.run_finalize([{"auction_id": "g-1"}])["finds"][0]
        self.assertEqual((f["ebay"]["median_sold"], f["ebay"]["comp_count"], f["ebay"]["search_url"], f["bulky"]), (None, 0, "", False))

    def test_fetch_error_and_switched_off_sources(self):
        broken = {"sources": [{"source": "atx_ogden", "label": "ATX Ogden", "error": "URLError: timed out"},
                              {"source": "atx_slc", "label": "ATX Salt Lake", "error": None, "off": True}],
                  "scanned_ids": [], "lots": []}
        out = self.run_finalize([self.find("g-1")], pools=[broken, self.bw])
        self.assertIn("ATX Ogden: lots could not be read (URLError: timed out)", out["notes"])
        self.assertNotIn("ATX Salt Lake", out["notes"])
        self.assertEqual(out["location"], "Salt Lake City")


class BuywanderTest(unittest.TestCase):
    def test_select_keeps_new_lots_over_the_floor_newest_first(self):
        items = [bw_raw("a", 500, 3, started="2026-11-25T00:00:00Z"), bw_raw("b", 399, 0), bw_raw("c", 700, 0, started="2026-11-27T00:00:00Z"),
                 bw_raw("d", 800, 0), {"auction": None}]
        eligible, fresh = atx.select_bw_lots(items, ["d"])
        self.assertEqual(sorted(lot["id"] for lot in eligible), ["a", "c", "d"])
        self.assertEqual([lot["id"] for lot in fresh], ["c", "a"])
        lot = fresh[1]
        self.assertEqual((lot["label"], lot["bid"], lot["type"], lot["condition"]), ("BuyWander", 3.0, "Unique", "AppearsNew"))


class BatchTest(unittest.TestCase):
    def lots(self, src, n, start):
        return [atx.to_lot(raw(start + i, 500 + i), NOW, src) for i in range(n)]

    def test_batch_takes_the_next_lots_and_names_the_houses_in_it(self):
        data = {"lots": self.lots(OGDEN, 12, 100) + self.lots(SLC, 15, 200)}
        b = atx.make_batch(data, 10, 10)
        self.assertEqual(b["labels"], ["ATX Ogden", "ATX Salt Lake"])
        self.assertEqual([lot["id"] for lot in b["lots"]], [lot["id"] for lot in data["lots"][10:20]])
        self.assertEqual(atx.make_batch(data, 27, 10), {"lots": [], "labels": []})

    def test_merge_joins_batches(self):
        a = {"finds": [{"auction_id": "atx-1"}], "skipped": [], "notes": "one"}
        b = {"finds": [{"auction_id": "x"}], "skipped": [{"auction_id": "y"}], "notes": ""}
        m = atx.merge_outputs([a, b])
        self.assertEqual(([f["auction_id"] for f in m["finds"]], len(m["skipped"]), m["notes"]), (["atx-1", "x"], 1, "one"))


if __name__ == "__main__":
    unittest.main()
