"""Validate DATA63 live catalog, exact evidence and scope."""
import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data63_gtfs import CHAINS, build_row
from rec06_data62_direct import exact_equal
from tools.data52_test_cohort import without_data63

class Data63Reviewed(unittest.TestCase):
    def test_live(self):
        rows=load_rec06()["by_pair"]
        expected={("saint_louis","haguenau"):138,("saint_louis","kehl"):122,("saverne","kehl"):97,
                  ("selestat","kehl"):73,("haguenau","saint_louis"):118,("kehl","saint_louis"):126,
                  ("kehl","saverne"):74,("kehl","selestat"):52,("saverne","lorrach"):219,("lorrach","saverne"):191,
                  ("saint_louis","offenburg"):104,("offenburg","saint_louis"):104,
                  ("saint_louis","baden_baden"):120,("baden_baden","saint_louis"):120,
                  ("saint_louis","karlsruhe"):135,("karlsruhe","saint_louis"):134}
        self.assertEqual(set(CHAINS),set(expected))
        for key,minutes in expected.items():
            row=rows[key]
            self.assertTrue(exact_equal(row,build_row(key)))
            self.assertEqual(row["duration_min"],minutes)
            detail=composed_rail_detail(row)
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertEqual(len(detail["connections"]),len(CHAINS[key])-1)
            self.assertTrue(all(c["wait_min"]>=20 for c in detail["connections"]))
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            if "kehl" in key:
                self.assertIn("não confirma circulação",row["notes"])
        from rec06_data63_multimodal import KEY
        from rec06_data63_nominal import CHAINS as NOMINAL
        self.assertEqual(without_data63(rows),{k:v for k,v in rows.items() if k not in CHAINS and k not in NOMINAL and k != KEY})

    def test_mutations(self):
        row=build_row(("saverne","lorrach"))
        for field,value in (("base_id","lorrach"),("direction_scope","destination_to_base"),("duration_min",219.0),
                            ("service_date","2026-12-27"),("origin_station","Basel SBB"),("valid_for_2027",0)):
            with self.subTest(field=field),self.assertRaises(ValueError):
                composed_rail_detail({**row,field:value})
        bad=deepcopy(row)
        bad["service_sample"]["transfers"]=2.0
        with self.assertRaises(ValueError):
            composed_rail_detail(bad)
        self.assertEqual(without_data63({("saverne","lorrach"):bad}),{("saverne","lorrach"):bad})

    def test_global_capture_namespace(self):
        from tools.research_opportunities import _blocks
        from rec06_composed_rail import COMPOSED_KIND
        from rec06_data63_gtfs import CAPTURES
        self.assertTrue(all(cid.startswith("data63-") for cid in CAPTURES))
        self.assertTrue(_blocks([composed_rail_detail(row) for row in load_rec06()["by_pair"].values()
                                 if row["kind"] == COMPOSED_KIND]))

    def test_seasonal_multimodal_return(self):
        from rec06_data63_multimodal import KEY, build_row as build_multi
        from rec06_data52_multimodal import validate_multimodal_composition
        row=load_rec06()["by_pair"][KEY]
        self.assertTrue(exact_equal(row,build_multi()))
        self.assertEqual(row["duration_min"],115)
        detail=validate_multimodal_composition(row)
        self.assertEqual([l["mode"] for l in detail["legs"]],["bus","rail"])
        self.assertEqual(detail["connections"][0]["wait_seconds"],2160)
        self.assertFalse(detail["operation_verified"])
        for field,value in (("duration_seconds",6900.0),("service_date","2027-09-19"),("valid_for_2027",True)):
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_multimodal_composition({**row,field:value})
