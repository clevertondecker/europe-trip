import unittest
from copy import deepcopy
from attractions_model import load_attractions
from outing_cost_evidence import load_outing_evidence,evidence_for_outing,validate_evidence
class EvidenceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.catalog=load_attractions();cls.data=load_outing_evidence(catalog=cls.catalog)
 def test_all_destinations_have_pending_cost_categories(self):
  for dest in self.catalog["destinations"]:
   rows=evidence_for_outing(dest["id"],[],self.data)
   expected=3 if dest["id"] in ("luxembourg","vianden") else 4
   unknown=[x for x in rows["pending"] if x["status"]=="unknown"]
   self.assertEqual(len(unknown),expected)
   self.assertEqual(sum(rows["known_by_currency"].values()),0)
   self.assertTrue(all(x["amount"] is None for x in unknown))
   self.assertTrue(all(x["status"]=="conditional" and x["amount"] is not None
                       for x in rows["pending"] if x not in unknown))
   if dest["id"] in ("luxembourg","vianden"):
    self.assertTrue(any(x["category"]=="local_transport" and x["amount"]==0
                        for x in rows["items"]))
 def test_conditional_numeric_couple_reference_never_sums(self):
  data=deepcopy(self.data)
  row=next(x for x in data["items"] if x["category"]=="dining" and x["status"]=="conditional")
  row.pop("occasion",None)
  row["unit"]="couple"
  result=evidence_for_outing(row["destination_id"],[],data)
  self.assertIn(row,result["pending"])
  self.assertEqual(sum(result["known_by_currency"].values()),0)
 def test_lunch_weekday_restrictions_validated(self):
  for invalid in ([7],[True],[6,6],"6",list(range(7))):
   data=deepcopy(self.data)
   row=next(x for x in data["items"] if x.get("excluded_weekdays"))
   row["excluded_weekdays"]=invalid
   with self.subTest(invalid=invalid),self.assertRaises(ValueError):
    validate_evidence(data,self.catalog)
 def test_unverified_fake_price_rejected(self):
  data=deepcopy(self.data)
  data["items"][0]["amount"]=42
  with self.assertRaises(ValueError):validate_evidence(data,self.catalog)
 def test_source_required_for_verified_price(self):
  data=deepcopy(self.data)
  data["items"][0].update(amount=10,status="historical_observed")
  with self.assertRaises(ValueError):validate_evidence(data,self.catalog)
 def test_unknown_destination_rejected(self):
  data=deepcopy(self.data);data["items"][0]["destination_id"]="nonexistent"
  with self.assertRaises(ValueError):validate_evidence(data,self.catalog)
if __name__=="__main__":unittest.main()
