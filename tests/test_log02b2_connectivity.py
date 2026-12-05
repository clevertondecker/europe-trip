"""LOG02B2: evidence, direction and legacy compatibility."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from dq21_travel_model import (load_connectivity_inventory,connectivity_by_base,
    connectivity_coverage,load_travel_extension,airport_access_inventory,route_month_context)
from trip_plan_model import BASES

class ConnectivityTests(unittest.TestCase):
    def test_coverage_and_limits(self):
        result=connectivity_by_base()
        report=connectivity_coverage(result)
        print("LOG02B2_COVERAGE",report)
        self.assertEqual({c["base_id"] for c in result["cities"]},BASES)
        self.assertEqual(report["bases"],34)
        self.assertGreaterEqual(report["italy_arrival_bases"],28)
        self.assertGreaterEqual(report["brazil_return_bases"],28)
        self.assertFalse(result["confirmed_2027"])
        self.assertFalse(result["plan_changed"])
        self.assertIsNone(result["ranking"])
        for city in result["cities"]:
            for option in city["airport_options"]:
                self.assertIsNone(option["complete_cost_couple"])
                if "from_airport" not in option["ground_directions"]:
                    self.assertFalse(option["italy_arrival"])
                if "to_airport" not in option["ground_directions"]:
                    self.assertFalse(option["brazil_return"])
    def test_announced_not_current_and_legacy_preserved(self):
        previous=load_travel_extension()
        result=connectivity_by_base(["annecy","freiburg"])
        annecy=next(o for o in result["cities"][0]["airport_options"] if o["airport_code"]=="GVA")
        self.assertEqual(annecy["brazil_return"][0]["kind"],"announced_direct")
        self.assertEqual(annecy["brazil_return"][0]["start_month"],"2027-04")
        self.assertEqual(connectivity_coverage({"cities":[result["cities"][0]],
            "price_references":[],"rail_corridors":[]})["brazil_return_bases"],0)
        fra=next(o for o in result["cities"][1]["airport_options"] if o["airport_code"]=="FRA")
        self.assertEqual(fra["brazil_return"][0]["minutes_basis"],"legacy_reference")
        self.assertEqual(load_travel_extension(),previous)
    def test_immutable_and_shared(self):
        data=load_connectivity_inventory()
        previous=deepcopy(data)
        result=connectivity_by_base(["colmar","saint_louis"],data=data)
        options=[next(o for o in c["airport_options"] if o["airport_code"]=="BSL_MLH_EAP") for c in result["cities"]]
        self.assertEqual(options[0]["italy_arrival"],options[1]["italy_arrival"])
        options[0]["italy_arrival"][0]["carriers"].clear()
        self.assertNotEqual(options[0]["italy_arrival"],options[1]["italy_arrival"])
        self.assertEqual(data,previous)
    def test_season_and_alternative_hubs_and_prices(self):
        data=load_connectivity_inventory()
        nap=next(r for r in data["routes"] if (r["origin"],r["destination"])==("NAP","SXB"))
        self.assertEqual(route_month_context(nap,9),"outside_observed_window")
        self.assertEqual(route_month_context(nap,12),"observed_month")
        rome=next(r for r in data["routes"] if (r["origin"],r["destination"])==("FCO","SXB"))
        self.assertEqual(route_month_context(rome,9),"unknown")
        hub=next(r for r in data["routes"] if (r["origin"],r["destination"])==("BSL_MLH_EAP","GRU"))
        self.assertEqual(hub["alternative_hubs"],["CDG","FRA"])
        self.assertNotIn("via",hub)
        subset=connectivity_by_base(["haguenau"])
        coverage=connectivity_coverage(subset)
        self.assertEqual(coverage["naples_arrival_bases"],1)
        self.assertEqual(coverage["september_naples_arrival_not_flagged_bases"],0)
        self.assertEqual(coverage["september_arrival_not_flagged_bases"],1)
        prices=[p for p in data["price_references"] if p["basis"]=="observed_offer_range"]
        self.assertEqual({p["origin"] for p in prices},{"CDG","FRA","BRU","ZRH"})
        self.assertTrue(all(p["unit"]=="person_oneway" and p["currency"]=="EUR" and
                            p["destination"]=="GRU" for p in prices))
        self.assertTrue(any(r["origin"]=="Napoli" for r in data["rail_corridors"]))
        self.assertTrue(any(r["origin"]=="Roma Termini" for r in data["rail_corridors"]))

    def test_bad_evidence(self):
        original=load_connectivity_inventory()
        def invalid(change):
            data=deepcopy(original)
            change(data)
            with TemporaryDirectory() as tmp:
                path=Path(tmp)/"data.json"
                path.write_text(json.dumps(data),encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_connectivity_inventory(path)
        invalid(lambda d:d["routes"].append(deepcopy(d["routes"][0])))
        invalid(lambda d:d["routes"][0].update(origin="GRU"))
        invalid(lambda d:d["routes"][0].update(source_ids=["absent"]))
        invalid(lambda d:d["price_references"][0].update(amounts=[30,10]))
        invalid(lambda d:d["price_references"][0].update(unit="couple"))
        invalid(lambda d:next(r for r in d["routes"] if r["kind"]=="connection").update(minutes=500,minutes_basis="advertised_minimum"))
        invalid(lambda d:d["routes"][0].update(observed_service_months=[13],seasonality_note="invalid"))
        invalid(lambda d:next(r for r in d["routes"] if r["kind"]=="connection").update(alternative_hubs=["FRA","FRA"]))
        invalid(lambda d:next(p for p in d["price_references"] if p["basis"]=="observed_offer_range").update(amounts=[1,10000]))
