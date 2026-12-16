import unittest
from tools.base04e_gap_inventory import report, BASELINE, PRIORITY


class Base04EInventoryTests(unittest.TestCase):
    def test_full_and_priority_queue(self):
        result = report()
        self.assertEqual(set(result["rows"]), set(BASELINE))
        self.assertTrue(result["existing_subset_parity"])
        self.assertEqual(result["new_admissions"], 0)
        self.assertEqual(result["new_queries"], 0)
        for base, row in result["rows"].items():
            self.assertEqual(row["full"]["destinations"], 68)
            self.assertEqual(row["full"]["assessed"], BASELINE[base])
            self.assertEqual(row["priority"]["destinations"], len(PRIORITY))
            self.assertEqual(len({r["destination_id"] for r in row["queue"]}), 68)
            self.assertEqual([r["destination_id"] for r in row["queue"] if r["priority"]], list(PRIORITY))
            for entry in row["queue"]:
                self.assertEqual(set(entry["directions"]), {"outbound", "inbound"})
                if entry["assessed"]:
                    self.assertEqual(entry["next_action"], "already_assessed_review_return_separately")
