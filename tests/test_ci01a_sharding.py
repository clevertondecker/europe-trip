"""CI01A tests for partition and fail-closed receipts (no test removals)."""
import unittest
from copy import deepcopy
from tools.run_test_shards import partition,verify_receipts

class ShardingContractTests(unittest.TestCase):
    def test_deterministic_balanced_module_partition(self):
        counts={"heavy":10,"medium":4,"light":1,"new":2}
        weights={"heavy":10,"medium":7,"light":2}
        groups,loads=partition(counts,weights,2)
        self.assertEqual(groups,[["heavy"],["medium","light","new"]])
        self.assertEqual(loads,[10,10])
        self.assertEqual(partition(dict(reversed(list(counts.items()))),weights,2),(groups,loads))
        self.assertEqual(sorted(m for g in groups for m in g),sorted(counts))

    def test_verify_exact_coverage_and_existing_skips(self):
        ids=["a.T.one","b.T.two","c.T.three","d.T.four"]
        reports=[{"shard":i,"shards":4,"discovered":ids,"assigned":[t],"started":[t],
                  "tests_run":1,"success":True,"skipped":[{"id":t,"reason":"optional"}] if i==1 else [],
                  "elapsed_seconds":i+1} for i,t in enumerate(ids)]
        self.assertEqual(verify_receipts(reports),{"tests":4,"shards":4,"skipped":1,
                                                  "max_elapsed_seconds":4,"sum_elapsed_seconds":10})
        for mutation in (
                lambda r:r.pop(),
                lambda r:r[0].update(success=False),
                lambda r:r[0].update(started=[]),
                lambda r:r[1].update(discovered=["different"]),
                lambda r:r[2].update(assigned=[ids[0]],started=[ids[0]]),
                lambda r:r[3].update(shard=2),
                lambda r:r[0].update(tests_run=0)):
            broken=deepcopy(reports)
            mutation(broken)
            with self.assertRaises(ValueError):
                verify_receipts(broken)
