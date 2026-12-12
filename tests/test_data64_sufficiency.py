"""Negative and positive controls for the read-only DATA64 diagnostic."""
import unittest
from tools.data64_sufficiency import direction_minutes, threshold_counts, projection_signature, sample_window, selected_sample

def row(a=60,b=None):
    return {"base_id":"a","destination_id":"b","state":"usable_rail" if a is not None else "gap",
            "return_state":"usable_rail" if b is not None else "gap",
            "rail_reference":{"minimum":a},
            "return_reference":{"matrix":True,"rail":{"minimum":b}}}

def sample(a,b,dep,arr,minutes,day="2026-12-13"):
    return {"base_id":a,"destination_id":b,"duration_min":minutes,"mode":"rail",
            "duration_kind":"composed_schedule_elapsed","source_url":"https://example.com",
            "service_date":day,"service_sample":{"date":day,"duration_min":minutes,
                 "departure_local":dep,"arrival_local":arr},"origin_station":a,"destination_station":b,
            "valid_for_2027":False,"return_verified":False}

def provenance(record):
    return {**record,"minutes":record["duration_min"],"qualified":True,
            "provenance":"rec06_rail_reference"}

def selected_window(r,catalog):
    return sample_window(r,catalog,(provenance(catalog[("a","b")]),provenance(catalog[("b","a")])))

class Data64(unittest.TestCase):
    def test_threshold_does_not_infer_reverse(self):
        rows=[{"outbound_min":60,"return_min":None},
              {"outbound_min":60,"return_min":90},{"outbound_min":121,"return_min":None}]
        self.assertEqual(threshold_counts(rows,90),{"known_bilateral_within":1,
          "optimistic_if_missing_directions_qualify":2,"unresolved_headroom":1})

    def test_bad_and_disputed_are_not_times(self):
        r=row(50,40)
        r["state"]="inconclusive"
        self.assertIsNone(direction_minutes(r))
        self.assertEqual(direction_minutes(r,inbound=True),40)
        r["return_reference"]["rail"]["minimum"]=True
        with self.assertRaises(ValueError):
            direction_minutes(r,inbound=True)

    def test_duplicate_and_local_mismatch(self):
        r=row()
        with self.assertRaises(ValueError):
            projection_signature({"pairs":[r,r]})
        with self.assertRaises(ValueError):
            projection_signature({"pairs":[{**r,"state":"local"}]})

    def test_exact_sample_and_different_dates(self):
        r=row(60,60)
        a=sample("a","b","08:00","09:00",60)
        b=sample("b","a","17:00","18:00",60)
        r["rail_reference"].update(source_url=a["source_url"],rec06_reference=a)
        r["return_reference"]["rail"].update(source_url=b["source_url"],rec06_reference=b)
        catalog={("a","b"):a,("b","a"):b}
        self.assertEqual(selected_window(r,catalog)["state"],"nominal_window_meets_editorial_test")
        self.assertFalse(selected_window(r,catalog)["operation_verified"])
        b["service_date"]=b["service_sample"]["date"]="2026-12-20"
        self.assertEqual(selected_window(r,catalog)["state"],"different_sample_dates")
        r["rail_reference"]["minimum"]=61
        self.assertIsNone(selected_sample(r,catalog,provenance=provenance(a)))

    def test_second_precision_and_rounding(self):
        r=row(60,60)
        a=sample("a","b","08:00:00","08:59:30",60)
        a["duration_seconds"]=3570
        b=sample("b","a","15:00:30","16:00:30",60)
        b["duration_seconds"]=3600
        r["rail_reference"].update(source_url=a["source_url"],rec06_reference=a)
        r["return_reference"]["rail"].update(source_url=b["source_url"],rec06_reference=b)
        catalog={("a","b"):a,("b","a"):b}
        w=selected_window(r,catalog)
        self.assertEqual(w["state"],"nominal_window_meets_editorial_test")
        self.assertEqual(w["visit_window_seconds"],21660)
        self.assertEqual(w["outbound"]["arrival_seconds"],32370)
        a["duration_seconds"]=3569
        self.assertIsNone(selected_sample(r,catalog,provenance=provenance(a)))
        del a["duration_seconds"]
        self.assertIsNone(selected_sample(r,catalog,provenance=provenance(a)))

    def test_window_not_rounded_up(self):
        r=row(60,60)
        a=sample("a","b","10:00:00","11:00:00",60)
        b=sample("b","a","14:59:59","15:59:59",60)
        r["rail_reference"].update(source_url=a["source_url"],rec06_reference=a)
        r["return_reference"]["rail"].update(source_url=b["source_url"],rec06_reference=b)
        w=selected_window(r,{("a","b"):a,("b","a"):b})
        self.assertEqual(w["state"],"nominal_window_not_demonstrated")
        self.assertEqual(w["visit_window_seconds"],14399)

    def test_historical_equal_duration_and_url_is_not_selected_sample(self):
        r=row(60,60)
        a=sample("a","b","08:00","09:00",60)
        b=sample("b","a","17:00","18:00",60)
        r["rail_reference"].update(source_url=a["source_url"],rec06_reference=a)
        r["return_reference"]["rail"].update(source_url=b["source_url"],rec06_reference=b)
        c={("a","b"):a,("b","a"):b}
        historic={**provenance(a),"provenance":"legacy_historical"}
        self.assertIsNone(selected_sample(r,c,provenance=historic))
        self.assertIsNone(selected_sample(r,c,inbound=True,provenance={**provenance(b),"provenance":"legacy_historical"}))
        self.assertIsNone(selected_sample(r,c,provenance={**provenance(a),"service_date":"2026-12-20"}))
        self.assertIsNotNone(selected_sample(r,c,provenance=provenance(a)))
