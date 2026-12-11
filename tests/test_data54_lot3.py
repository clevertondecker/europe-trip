"""DATA54 lot 3 reviewed roles, exact samples, transfer and mutation regression."""
from copy import deepcopy
from unittest import TestCase
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import validate_crossfeed


class Data54Lot3Test(TestCase):
    def test_reviewed_samples(self):
        live = load_rec06()["by_pair"]
        for a, b, role, minutes, waits in (
            ("kehl", "lauterbrunnen", "base_to_destination", 362, [33, 32, 32, 35]),
            ("kehl", "wengen", "base_to_destination", 407, [33, 32, 32, 35, 34]),
            ("thionville", "lauterbrunnen", "base_to_destination", 433, [71, 32, 35]),
            ("thionville", "wengen", "base_to_destination", 478, [71, 32, 35, 34]),
            ("haguenau", "lauterbrunnen", "base_to_destination", 352, [22,21,32,35]),
            ("haguenau", "wengen", "base_to_destination", 397, [22,21,32,35,34]),
            ("saverne", "lauterbrunnen", "base_to_destination", 365, [28,27,32,35]),
            ("saverne", "wengen", "base_to_destination", 410, [28,27,32,35,34]),
            ("dijon", "lauterbrunnen", "base_to_destination", 295, [32,35]),
            ("lauterbrunnen", "haguenau", "destination_to_base", 382, [35,51,37]),
            ("wengen", "haguenau", "destination_to_base", 432, [36,35,51,37]),
            ("lauterbrunnen", "saverne", "destination_to_base", 397, [35,51,45]),
            ("wengen", "saverne", "destination_to_base", 447, [36,35,51,45]),
        ):
            row = live[a, b]
            self.assertEqual(row["direction_scope"], role)
            self.assertEqual(row["duration_min"], minutes)
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            detail = composed_rail_detail(row)
            self.assertEqual([c["wait_min"] for c in detail["connections"]], waits)
            self.assertFalse(detail["operation_verified"])
            bad = deepcopy(row)
            bad["direction_scope"] = "destination_to_base" if role == "base_to_destination" else "base_to_destination"
            with self.assertRaises(ValueError):
                validate_crossfeed(bad)
