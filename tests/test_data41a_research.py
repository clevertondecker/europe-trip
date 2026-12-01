import unittest
from tools.data41a_research import plan

class Data41aResearchTest(unittest.TestCase):
    def test_prioritize_lowest_bases_and_priority_destinations(self):
        report = {"destination_count":59,
                  "bases":[{"id":"b","usable":12},{"id":"a","usable":10},{"id":"c","usable":30}],
                  "destinations":[{"id":"p","priority":True},{"id":"z","priority":False}],
                  "pairs":[{"base_id":b,"destination_id":d,"usable":False,"documented":False}
                           for b in ("a","b","c") for d in ("p","z")]}
        result = plan(report, limit=1)
        self.assertEqual([b["id"] for b in result["selected"]], ["a"])
        self.assertEqual(result["remaining_to_goal"], 20)
        self.assertEqual(result["candidate_queue"], [("a","p"),("a","z")])
        self.assertEqual(result["promotion_count"], 0)

    def test_does_not_admit_documented_or_partial_endpoint(self):
        report = {"destination_count":59,"bases":[{"id":"a","usable":10}],
                  "destinations":[{"id":"p","priority":True}],
                  "pairs":[{"base_id":"a","destination_id":d,"usable":u,"documented":doc}
                           for d,u,doc in (("p",False,True),("z",True,False),("vianden",False,False))]}
        self.assertEqual(plan(report)["candidate_queue"], [])
