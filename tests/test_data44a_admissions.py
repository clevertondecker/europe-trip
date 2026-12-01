"""DATA44A batch: actual REC06/REC10/REC11 coverage delta, no unrelated changes."""
import copy
import json
import unittest
from unittest.mock import patch
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_composed_rail import COMPOSED_KIND, COMPOSED_DURATION
from tools.audit_data40a_catalog import measure

KEYS = {
    ("luxembourg_city", "obernai"),
    ("thionville", "obernai"),
    ("saarbrucken", "obernai"),
    ("saarbrucken", "colmar"),
    ("saarbrucken", "belfort"),
    ("annecy", "obernai"),
    ("annecy", "belfort"),
    ("angers", "belfort"),
    ("le_mans", "belfort"),
    ("le_mans", "obernai"),
    ("rennes", "belfort"),
    ("rennes", "obernai"),
    ("baden_baden", "belfort"),
    ("baden_baden", "obernai"),
    ("karlsruhe", "belfort"),
}


class Data44aAdmissionsTest(unittest.TestCase):
    def test_priority_delta_and_preservation(self):
        after_overlay=load_rec06()
        before_overlay=copy.deepcopy(after_overlay)
        for k in KEYS:
            r=before_overlay["by_pair"].pop(k)
            self.assertEqual(r["kind"],COMPOSED_KIND)
            self.assertEqual(r["duration_kind"],COMPOSED_DURATION)
            detail=composed_rail_detail(r)
            self.assertEqual(len(detail["legs"])-1,r["service_sample"]["transfers"])
            self.assertTrue(all(c["wait_min"]>=15 and not c["operation_verified"] for c in detail["connections"]))
        with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":before_overlay}):
            before=measure()
        with patch("tools.audit_data40a_catalog.current_projection_options",return_value={"rec06_overlay":after_overlay}):
            after=measure()
        b={(r["base_id"],r["destination_id"]):r for r in before["pairs"]}
        a={(r["base_id"],r["destination_id"]):r for r in after["pairs"]}
        self.assertEqual(set(a),set(b))
        self.assertEqual({k for k in a if a[k]!=b[k]},KEYS)
        for k in KEYS:
            self.assertFalse(b[k]["usable"])
            self.assertTrue(a[k]["usable"])
            self.assertEqual(a[k]["level"],"C")
        for scope in ("priority_destinations","global"):
            self.assertEqual(after[scope]["usable"]-before[scope]["usable"],len(KEYS))
        print("DATA44A_COVERAGE",json.dumps({"priority_before":before["priority_destinations"],
              "priority_after":after["priority_destinations"],"global_before":before["global"],
              "global_after":after["global"],"gains":sorted(KEYS)},ensure_ascii=False))
