"""UX139 preserves DATA24 and presents qualified evidence without double count."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from ux132_research_coverage_model import (
    build_coverage_view, integral_coverage_state, integral_counts,
    research_baseline, connection_rows,
)
from ux133a_coverage_model import rail_pending_state, scope_rail
from rec06_base_research_model import current_projection_options


class IntegralCoverageTests(unittest.TestCase):
    def test_classification_and_pending(self):
        rail = {"category": "historical"}
        disputed = {**rail, "status": "crosscheck_pending"}
        gap = {"category": "no_time"}
        local = {"category": "local"}
        partial = {**gap, "rec06_reference": {"kind": "partial"}}
        self.assertEqual(integral_coverage_state(rail), "usable_rail")
        self.assertEqual(integral_coverage_state(disputed), "inconclusive")
        self.assertEqual(integral_coverage_state(gap), "gap")
        self.assertEqual(integral_coverage_state(local), "local")
        self.assertEqual(integral_coverage_state(partial), "inconclusive")
        self.assertEqual(rail_pending_state(partial), "A confirmar")
        with patch("ux132_research_coverage_model.select_integral_option",
                   return_value=("test", {"duration_min": 90})):
            self.assertEqual(integral_coverage_state(disputed), "usable_integral")
            self.assertIsNone(rail_pending_state(disputed))
            self.assertEqual(integral_counts([rail, disputed, gap, local]), {
                "usable_rail": 1, "usable_integral": 2, "inconclusive": 0,
                "gap": 0, "usable": 3, "usable_fraction": 1.0})
        self.assertIsNone(integral_counts([local])["usable_fraction"])
        self.assertIsNone(integral_counts([])["usable_fraction"])

    def test_real_public_reconciliation(self):
        view = build_coverage_view(projection_options=current_projection_options())
        before = deepcopy(view)
        q = view["integral_global"]
        self.assertEqual(q["usable"] + q["inconclusive"] + q["gap"], view["global"]["eligible"])
        self.assertEqual(q["usable"], q["usable_rail"] + q["usable_integral"])
        for axis in ("bases", "destinations"):
            for key in ("usable_rail", "usable_integral", "inconclusive", "gap"):
                self.assertEqual(sum(r[key] for r in view[axis]), q[key])
        baseline = list(research_baseline(view))
        self.assertEqual(len(baseline), view["global"]["total"])
        self.assertEqual(sum(r["needs_research"] for r in baseline), q["gap"] + q["inconclusive"])
        self.assertEqual({r["direction"] for r in baseline}, {"outbound"})
        for axis in ("bases", "destinations"):
            selected = view[axis][0]
            for label, key in (("Ferrovia utilizável", "usable_rail"),
                               ("Alternativa integral", "usable_integral"),
                               ("Divergente ou inconclusiva", "inconclusive"),
                               ("Lacuna efetiva", "gap")):
                self.assertEqual(len(connection_rows(view, axis, selected["id"], label)), selected[key])
        scope = scope_rail(view, [], [])
        self.assertIsNone(scope["integral_global"]["usable_fraction"])
        self.assertEqual(view, before)
        print("UX139_OUTBOUND_BASELINE", {"documentary": view["global"], "qualified": q,
              "destinations": [{k: r[k] for k in ("id", "eligible", "usable", "inconclusive", "gap")}
                               for r in view["destinations"]]})


if __name__ == "__main__":
    unittest.main()
