import unittest
from tools.base04e_week_registry import choose, clock, digest

def sample(role,arrival="exact_arrival",legs=1):
    return {"base_id":"benfeld","destination_id":"paris","direction":role,
        "service_date":"2027-01-11","duration_seconds":9600,
        "legs":[{"service":str(i+1),"arrival_agreement":arrival,"departure_seconds":21600} for i in range(legs)]}

class WeeklyRegistryTests(unittest.TestCase):
    def test_selection_isolated(self):
        a=sample("outbound",legs=2); b=sample("inbound","destination_dwell_clock")
        review={"rows":[{"directions":{"outbound":a,"inbound":b},"paired_sample":None}]}
        self.assertEqual(choose(review,set()),[a])
        self.assertEqual(choose(review,{("benfeld","paris","outbound")}),[])

    def test_minute_clocks(self):
        self.assertEqual(clock(21600),"06:00")
        for bad in (21601,86400,-60,True):
            with self.assertRaises(ValueError):
                clock(bad)

    def test_digest_stable(self):
        self.assertEqual(digest({"b":2,"a":1}),digest({"a":1,"b":2}))
