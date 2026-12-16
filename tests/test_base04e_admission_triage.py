import unittest
from tools.base04e_admission_triage import classify, check_pair, scope


class AdmissionTriageTest(unittest.TestCase):
    def test_preliminary_never_changes_rec10(self):
        sample={"paired_minutes":[180],"directions":{"outbound":True,"inbound":True},"calendar_covered":True}
        self.assertEqual(classify(False,[sample]),"paired_sample_requires_source_admission_review")
        self.assertEqual(classify(True,[sample]),"already_rec10_assessed")

    def test_no_inferred_pair_across_sources(self):
        a={"paired_minutes":[],"directions":{"outbound":True,"inbound":False},"calendar_covered":True}
        b={"paired_minutes":[],"directions":{"outbound":False,"inbound":True},"calendar_covered":True}
        self.assertEqual(classify(False,[a,b]),"directional_samples_only")

    def test_calendar_gaps_distinct(self):
        sample={"paired_minutes":[],"directions":{"outbound":False,"inbound":False},"calendar_covered":False}
        self.assertEqual(classify(False,[sample]),"calendar_not_covered")
        self.assertEqual(classify(False,[dict(sample,calendar_covered=True)]),"covered_no_bounded_sample")
        self.assertEqual(classify(False,[]),"outside_new_replay_scope")
        self.assertEqual(len(scope("german_weekend_fluo")[1]),4)
