import unittest
from copy import deepcopy

from base04b_candidate_evidence_model import (
    DATES, clean_standard_samples, paired_sample, indicative_bands, paris_screen,
)


def sample(role="outbound",duration=1800,day=DATES[0]):
    dep=28800 if role=="outbound" else 61200
    a,b=("base","dest") if role=="outbound" else ("dest","base")
    return dict(artifact_id=1,candidate_index=0,service_date=day,
        departure_seconds=dep,arrival_seconds=dep+duration,duration_seconds=duration,
        departure_window_seconds=[21600,43200] if role=="outbound" else [54000,79200],
        origin_feed="rail",destination_feed="rail",origin_stop_id=a,destination_stop_id=b,
        transfers=0,modes=["rail"],flags=[])


class CandidateEvidenceTest(unittest.TestCase):
    def test_standard_windows_and_terminal_filter(self):
        a=sample()
        rows=dict(direction="outbound",source_observations=[a,
            dict(a,flags=["last_mile_unresolved"]),dict(a,flags=["published_mode_conflict"]),
            dict(a,departure_window_seconds=[21600,79200]),dict(a,service_date="2027-10-01")])
        self.assertEqual(clean_standard_samples(rows),[a])

    def test_pair_requires_feed_scoped_both_terminals_and_same_day(self):
        a,b=sample(),sample("inbound")
        self.assertEqual(paired_sample([a],[b])["stay_seconds"],30600)
        self.assertIsNone(paired_sample([a],[dict(b,origin_feed="other")]))
        self.assertIsNone(paired_sample([a],[dict(b,destination_stop_id="wrong")]))
        self.assertIsNone(paired_sample([a],[dict(b,service_date=DATES[1])]))
        self.assertIsNone(paired_sample([a],[dict(b,departure_seconds=40000)]))
        self.assertIsNone(paired_sample([a],[dict(b,arrival_seconds=86400)]))

    def test_fixed_denominator_and_exact_thresholds(self):
        pairs={str(m):{"directions":{"outbound":{"days":{DATES[0]:sample(duration=m*60)}}}}
               for m in (30,60,90,120,180,181)}
        result=indicative_bands(pairs,[*pairs,"unknown"],day=DATES[0],direction="outbound")
        self.assertEqual(result["denominator"],7)
        self.assertEqual(result["missing"],1)
        self.assertEqual(result["at_most_minutes"],{"30":1,"60":2,"90":3,"120":4,"180":5})
        self.assertFalse(result["qualified"])

    def test_paris_both_directions_all_dates_not_certified(self):
        p={"destination_id":"paris","directions":{
            role:{"days":{day:sample(role,duration=10800,day=day) for day in DATES}}
            for role in ("outbound","inbound")}}
        self.assertTrue(paris_screen(p)["all_dates_within_sampled_limit"])
        self.assertFalse(paris_screen(p)["eligibility_certified"])
        q=deepcopy(p)
        q["directions"]["inbound"]["days"][DATES[1]]=None
        self.assertFalse(paris_screen(q)["all_dates_within_sampled_limit"])
        self.assertEqual(paris_screen(q)["days"][DATES[1]]["status"],"insufficient_sample")
        q=deepcopy(p)
        q["directions"]["outbound"]["days"][DATES[1]]=sample(duration=10801,day=DATES[1])
        self.assertEqual(paris_screen(q)["days"][DATES[1]]["status"],"sampled_over_limit")


if __name__=="__main__":
    unittest.main()
