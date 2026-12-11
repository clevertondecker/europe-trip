"""Exact same-feed DELFI block continuity, no relaxation of real changes."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import validate_crossfeed
import rec06_data54_delfi as registry


class Data54DelfiTest(TestCase):
    def test_four_directions(self):
        live = load_rec06()["by_pair"]
        for key, minutes, waits, dwell in (
            (("offenburg", "wengen"), 310, [35, 34], 11),
            (("karlsruhe", "lauterbrunnen"), 295, [35], 11),
            (("lauterbrunnen", "offenburg"), 265, [35], 16),
            (("wengen", "offenburg"), 315, [36, 35], 16),
        ):
            row = live[key]
            detail = composed_rail_detail(row)
            self.assertEqual(row["duration_min"], minutes)
            self.assertEqual(row["service_sample"]["transfers"], len(waits))
            self.assertEqual([c["wait_min"] for c in detail["connections"]], waits)
            through = [l["through_evidence"] for l in detail["legs"] if "through_evidence" in l]
            self.assertEqual(len(through), 1)
            self.assertEqual(through[0]["dwell_min"], dwell)
            self.assertFalse(through[0]["operation_verified"])
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            bad = deepcopy(row)
            bad["service_sample"]["transfers"] += 1
            with self.assertRaises(ValueError):
                validate_crossfeed(bad)

    def test_no_arbitrary_block_or_short_change(self):
        row = load_rec06()["by_pair"]["offenburg", "wengen"]
        for field, value in (("block_id", "wrong"), ("trip_id", "unknown"),
                             ("initial_sequence", 1), ("route_type", "700"),
                             ("origin", ("ch:1:sloid:10", 0, "13:45", "0", "0"))):
            bad = dict(registry.CAPTURES["ice279-ch"], **{field: value})
            with patch.dict(registry.CAPTURES, {"ice279-ch": bad}):
                with self.assertRaises(ValueError):
                    validate_crossfeed(row)
        with patch.dict(registry.THROUGH, {"ice279off": ("ice279off-de", "ice100-de")}):
            with self.assertRaises(ValueError):
                validate_crossfeed(row)
