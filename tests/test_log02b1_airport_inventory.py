"""LOG02B1: whole catalogue, truthful structural evidence, DQ20/21 compatibility."""
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from trip_plan_model import BASES
from dq20_trip_logistics_model import compare_airport_access
from dq21_travel_model import (load_airport_inventory,airport_access_inventory,
                               airport_inventory_coverage,evaluate_travel_options)


class AirportInventoryTests(unittest.TestCase):
    def test_complete_catalog_and_distinct_coverage(self):
        inventory=airport_access_inventory()
        self.assertEqual(set(inventory["selected_bases"]),BASES)
        self.assertEqual(len(BASES),34)
        report=airport_inventory_coverage(inventory)
        print("LOG02B1_COVERAGE",report)
        self.assertEqual(report["structural_bases"],34)
        self.assertGreater(report["structural_pairs"],34)
        self.assertLess(report["timed_bases"],34)
        self.assertGreater(report["dated_samples"],0)
        self.assertGreater(report["fare_samples"],0)
        self.assertEqual(report["door_to_door_confirmed"],0)
        self.assertEqual(report["flight_2027_confirmed"],0)
        for city in inventory["cities"]:
            self.assertTrue(city["airport_options"])
            self.assertEqual(len({x["airport_code"] for x in city["airport_options"]}),len(city["airport_options"]))
            for option in city["airport_options"]:
                self.assertIsNone(option["door_to_door_minutes"])
                self.assertIsNone(option["complete_ground_fare_couple_eur"])
                self.assertFalse(option["confirmed_2027"])

    def test_pilot_preserved_and_alias_not_duplicated(self):
        old=compare_airport_access()
        extension=evaluate_travel_options()
        inv=airport_access_inventory(["mulhouse","strasbourg","freiburg"])
        self.assertEqual(len(old["cities"]),3)
        self.assertEqual(len(extension["cities"]),3)
        mulhouse=inv["cities"][0]
        eap=next(o for o in mulhouse["airport_options"] if o["airport_code"]=="BSL_MLH_EAP")
        self.assertTrue(eap["legacy_dq20"])
        self.assertEqual(len(eap["observations"]),1)
        self.assertIsNone(eap["observations"][0].get("minutes_range"))
        self.assertEqual(eap["directions"],["from_airport"])
        self.assertEqual(eap["status"],"composed_structure")
        zrh=next(o for o in inv["cities"][1]["airport_options"] if o["airport_code"]=="ZRH")
        self.assertEqual(zrh["status"],"legacy_partial")
        self.assertIn("not Flughafen",zrh["legacy_dq21"][0]["to"])
        self.assertIsNone(zrh["door_to_door_minutes"])
        self.assertEqual(compare_airport_access(),old)
        self.assertEqual(evaluate_travel_options(),extension)

    def test_scope_and_immutability(self):
        data=load_airport_inventory()
        original=deepcopy(data)
        inv=airport_access_inventory(["karlsruhe","trier"],data=data)
        self.assertEqual(inv["selected_bases"],["karlsruhe","trier"])
        self.assertIsNone(inv["ranking"])
        self.assertFalse(inv["plan_changed"])
        self.assertEqual(data,original)
        karlsruhe=next(o for o in inv["cities"][0]["airport_options"] if o["airport_code"]=="FRA")
        self.assertEqual(set(karlsruhe["directions"]),{"to_airport","from_airport"})
        self.assertEqual(karlsruhe["status"],"dated_sample")
        self.assertEqual(karlsruhe["observations"][0]["minutes_range"],[61,61])
        self.assertEqual(karlsruhe["observations"][0]["fare"]["basis"],"advertised_from")
        for ids in ([],["bogus"],["trier","trier"]):
            with self.assertRaises(ValueError):
                airport_access_inventory(ids)

    def test_reject_invalid_catalog_sources_samples_and_composed_totals(self):
        original=load_airport_inventory()
        def check(change):
            data=deepcopy(original)
            change(data)
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"inventory.json"
                p.write_text(json.dumps(data),encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_airport_inventory(p)
        check(lambda d:d["records"].append(deepcopy(d["records"][0])))
        check(lambda d:d["records"][0].update(sources=["absent"]))
        check(lambda d:d["sources"]["eap"].update(url="http://example.com"))
        check(lambda d:d["records"][0].update(minutes_range=[30,30],duration_basis="operator_approximation"))
        check(lambda d:d["records"][0].update(direction="unknown"))
        check(lambda d:d["records"].__setitem__(slice(None),[r for r in d["records"] if r["base_id"]!="annecy"]))
        check(lambda d:next(r for r in d["records"] if r["kind"]=="dated_sample")["sample"].update(arrival="00:00"))
        check(lambda d:next(r for r in d["records"] if r.get("fare"))["fare"].update(amount=0))


    def test_sample_identity_and_optional_duration_validation(self):
        original=load_airport_inventory()
        def load_changed(change):
            data=deepcopy(original)
            change(data)
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"inventory.json"
                p.write_text(json.dumps(data),encoding="utf-8")
                return load_airport_inventory(p)
        def duplicate_with_modified_changes(data):
            sample=deepcopy(next(r for r in data["records"] if r["kind"]=="dated_sample"))
            sample["sample"]["changes"]+=1
            data["records"].append(sample)
        with self.assertRaises(ValueError):
            load_changed(duplicate_with_modified_changes)
        with self.assertRaises(ValueError):
            load_changed(lambda d:next(r for r in d["records"] if r["kind"]=="dated_sample")["sample"].update(departure="08:03:30"))
        with self.assertRaises(ValueError):
            load_changed(lambda d:d["records"][0].update(duration_basis="operator_approximation"))
        self.assertEqual(len(load_changed(lambda d:d["records"][0].update(minutes_range=None))["records"]),
                         len(original["records"]))

    def test_multiple_samples_and_distinct_dimensions(self):
        inv=airport_access_inventory(["strasbourg","luxembourg_city","aachen"])
        sx=next(o for o in inv["cities"][0]["airport_options"] if o["airport_code"]=="SXB")
        self.assertEqual(len([r for r in sx["observations"] if r["kind"]=="dated_sample" and r["direction"]=="to_airport"]),2)
        self.assertEqual(set(sx["directions"]),{"to_airport","from_airport"})
        self.assertEqual(sx["status"],"dated_sample")
        lux=next(o for o in inv["cities"][1]["airport_options"] if o["airport_code"]=="LUX")
        self.assertEqual(len(lux["observations"]),2)
        self.assertTrue(all("16/29" not in r["note"] for r in lux["observations"]))
        dus=next(o for o in inv["cities"][2]["airport_options"] if o["airport_code"]=="DUS")
        self.assertEqual(dus["status"],"research_lead")
        self.assertFalse(dus["observations"])
        self.assertEqual(dus["directions"],[])
        coverage=airport_inventory_coverage()
        self.assertGreater(coverage["arrival_and_departure_bases"],9)
        self.assertGreater(coverage["timed_bases"],16)
        self.assertGreaterEqual(coverage["dated_sample_bases"],9)

    def test_research_batch_meets_editorial_targets_without_promoting_complete_access(self):
        report=airport_inventory_coverage()
        target=(report["bases"]*4+4)//5
        self.assertGreaterEqual(report["timed_bases"],target)
        self.assertGreaterEqual(report["arrival_and_departure_bases"],target)
        self.assertEqual(report["door_to_door_confirmed"],0)
        inv=airport_access_inventory(["annecy","belfort","aachen","kehl"])
        gva=next(o for o in inv["cities"][0]["airport_options"] if o["airport_code"]=="GVA")
        fares={r["direction"]:r["fare"]["amount"] for r in gva["observations"] if r.get("fare")}
        self.assertEqual(fares,{"to_airport":8.88,"from_airport":11.88})
        self.assertIsNone(gva["complete_ground_fare_couple_eur"])
        belfort=next(o for o in inv["cities"][1]["airport_options"] if o["airport_code"]=="CDG")
        self.assertEqual(belfort["observations"][0]["path"][0],"Belfort-Montbéliard TGV")
        self.assertIsNone(belfort["door_to_door_minutes"])
        bru=next(o for o in inv["cities"][2]["airport_options"] if o["airport_code"]=="BRU")
        self.assertTrue(all(r.get("minutes_range") is None for r in bru["observations"] if r["direction"]=="to_airport"))
        sx=next(o for o in inv["cities"][3]["airport_options"] if o["airport_code"]=="SXB")
        self.assertEqual(set(sx["directions"]),{"to_airport","from_airport"})
        self.assertTrue(all(r.get("minutes_range") is None for r in sx["observations"]))
