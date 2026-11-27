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
        _, fresh = atx.select_lots(lots, [])
        self.atx = {"error": None, "eligible_count": 6, "new_count": 3,
                    "sources": [
                        {"source": "atx_ogden", "label": "ATX Ogden", "error": None, "eligible_count": 5, "new_count": 2},
                        {"source": "atx_slc", "label": "ATX Salt Lake", "error": None, "eligible_count": 1, "new_count": 1},
                    ],
                    "scanned_ids": ["atx-2", "atx-3", "atx-9"], "lots": fresh}

    def output(self, finds, skipped=()):
        return {"scanned_at": "x", "location": "Salt Lake City", "scanned_ids": ["bw-1"],
                "finds": list(finds), "skipped": list(skipped), "notes": ""}

    def find(self, fid, median=650, **extra):
        return {"auction_id": fid, "url": "wrong", "title": "wrong", "retail_value": 1, "current_bid": 999,
                "ends_at": "wrong", "condition": "wrong", "category": "wrong",
                "ebay": {"median_sold": median, "comp_count": 3 if median else 0, "match": "exact",
                         "search_url": "https://www.ebay.com/sh/research", "note": "3 listings"}, **extra}

    def test_atx_find_takes_fetched_facts(self):
        out = atx.finalize_output(self.output([self.find("atx-3"), self.find("bw-1")]), self.atx, RULE)
        a, b = out["finds"]
        self.assertEqual((a["retail_value"], a["current_bid"], a["category"], a["source"]), (900.0, 80.0, "ATX Ogden", "atx_ogden"))
        self.assertEqual(a["buyer_cost_rate"], 0.2334)
        # 650 * 0.75 * 0.864 * 0.6 / 1.2334 = 204.9
        self.assertIn("ATX max bid $204 after the 15% buyer's premium", a["ebay"]["note"])
        self.assertTrue(a["ebay"]["note"].startswith("3 listings | "))
        self.assertEqual(b["title"], "wrong")  # BuyWander finds are untouched
        self.assertEqual(out["scanned_ids"], ["bw-1", "atx-2", "atx-3", "atx-9"])
        self.assertEqual(out["location"], "ATX Ogden + ATX Salt Lake + Salt Lake City")
        self.assertIn("ATX Ogden: 5 open lots at $400+ MSRP, 1 new ones left for later runs", out["notes"])
        self.assertIn("ATX Salt Lake: 1 open lots at $400+ MSRP, 1 new ones left for later runs", out["notes"])

    def test_salt_lake_find_gets_its_own_label_and_pickup(self):
        out = atx.finalize_output(self.output([self.find("atx-6")]), self.atx, RULE)
        f = out["finds"][0]
        self.assertEqual((f["category"], f["source"], f["current_bid"]), ("ATX Salt Lake", "atx_slc", 10.0))
        self.assertIn("pickup in Salt Lake City", f["ebay"]["note"])

    def test_rerun_does_not_stack_the_note(self):
        once = atx.finalize_output(self.output([self.find("atx-3")]), self.atx, RULE)
        twice = atx.finalize_output(once, self.atx, RULE)
        self.assertEqual(once["finds"][0]["ebay"]["note"], twice["finds"][0]["ebay"]["note"])

    def test_unknown_atx_id_is_dropped_and_no_comps_has_no_bid(self):
        out = atx.finalize_output(self.output([self.find("atx-777"), self.find("atx-2", median=None)]), self.atx, RULE)
        self.assertEqual([f["auction_id"] for f in out["finds"]], ["atx-2"])
        self.assertNotIn("max bid", out["finds"][0]["ebay"]["note"])

    def test_fetch_error_is_reported(self):
        broken = {"error": None, "lots": [], "scanned_ids": [], "sources": [
            {"source": "atx_ogden", "label": "ATX Ogden", "error": "URLError: timed out"},
            {"source": "atx_slc", "label": "ATX Salt Lake", "error": None, "eligible_count": 0, "new_count": 0}]}
        out = atx.finalize_output(self.output([self.find("bw-1")]), broken, RULE)
        self.assertIn("ATX Ogden: lots could not be read (URLError: timed out)", out["notes"])
        self.assertEqual(out["location"], "ATX Salt Lake + Salt Lake City")



class BatchTest(unittest.TestCase):
    def lots(self, src, n, start):
        return [atx.to_lot(raw(start + i, 500 + i), NOW, src) for i in range(n)]

    def test_split_cuts_each_house_into_batches_and_ends_with_buywander(self):
        data = {"sources": [{"source": "atx_ogden", "label": "ATX Ogden", "max": 20, "error": None},
                            {"source": "atx_slc", "label": "ATX Salt Lake", "max": 10, "error": None}],
                "lots": self.lots(OGDEN, 25, 100) + self.lots(SLC, 15, 200)}
        batches = atx.split_batches(data, 10, 10)
        self.assertEqual([(b["sources"][0]["label"] if b["sources"] else "BuyWander",
                           b["sources"][0]["max"] if b["sources"] else b["bw_max"], len(b["lots"])) for b in batches],
                         [("ATX Ogden", 10, 13), ("ATX Ogden", 10, 12), ("ATX Salt Lake", 10, 15), ("BuyWander", 10, 0)])
        ids = [lot["id"] for b in batches for lot in b["lots"]]
        self.assertEqual(ids, [lot["id"] for lot in data["lots"]])  # nothing lost, order kept
        self.assertEqual(atx.split_batches({"sources": [], "lots": []}, 10, 0), [])

    def test_merge_joins_batches(self):
        a = {"scanned_at": "t1", "location": "", "scanned_ids": [], "finds": [{"auction_id": "atx-1"}], "skipped": [], "notes": "one"}
        b = {"scanned_at": "t2", "location": "Salt Lake City", "scanned_ids": ["x", "y"], "finds": [{"auction_id": "x"}],
             "skipped": [{"auction_id": "y"}], "notes": ""}
        m = atx.merge_outputs([a, b])
        self.assertEqual((m["scanned_at"], m["location"], m["scanned_ids"], m["notes"]), ("t1", "Salt Lake City", ["x", "y"], "one"))
        self.assertEqual([f["auction_id"] for f in m["finds"]], ["atx-1", "x"])
        self.assertEqual(len(m["skipped"]), 1)


if __name__ == "__main__":
    unittest.main()
