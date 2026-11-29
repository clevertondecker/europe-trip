import unittest
from copy import deepcopy
from datetime import date,timedelta
from housing_assisted_model import (REQUIRED, window, search_url, listing_identity,
    compatibility, normalize, upsert, encode, decode, market_projection)
from housing_assisted_ui import reset_context
from rec08_economic_comparison_model import project_economics, planning_references
from base_research_expanded_model import load_research

BASES=["mulhouse","strasbourg","colmar"]
WINDOW=("2027-01-10","2027-03-10")


def sample(base="mulhouse",ident="123",total=1500,**extra):
    return {"base_id":base,"source_url":"https://www.airbnb.com/rooms/"+ident+"?tracking=private",
            "name":"Synthetic test accommodation","checkin":WINDOW[0],"checkout":WINDOW[1],
            "checked_at":"2026-11-01","travelers":2,"currency":"EUR","total":total,
            "mandatory_fees_included":True,**dict.fromkeys(REQUIRED,True),**extra}


class HousingAssistedTests(unittest.TestCase):
    def test_window(self):
        start=date(2027,12,1)
        for n in (56,60,64,75):
            self.assertEqual(window(start.isoformat(),(start+timedelta(days=n)).isoformat()),n)
        for a,b in (("2027-01-10","2027-01-10"),("2027-01-10","2026-12-10"),
                    ("2027-01-10","2027-10-10")):
            with self.assertRaises(ValueError): window(a,b)
        self.assertIn("B%C3%A2le--Suisse",search_url("Bâle","Suisse",*WINDOW))
        self.assertIn("adults=2",search_url("Colmar","France",*WINDOW))

    def test_identity_and_tri_state(self):
        self.assertEqual(listing_identity("https://www.airbnb.fr/rooms/123?token=abc"),
                         ("123","https://www.airbnb.com/rooms/123"))
        for url in ("https://www.airbnb.com.evil/rooms/123","http://airbnb.com/rooms/123",
                    "https://airbnb.com/rooms/123/extra","https://user@airbnb.com/rooms/123"):
            with self.assertRaises(ValueError): listing_identity(url)
        row=normalize(sample(separate_workspace=False),BASES)
        self.assertEqual(compatibility(row)["state"],"compatible")
        self.assertEqual(compatibility(normalize(sample(private_bathroom=None),BASES))["state"],"pending")
        self.assertEqual(compatibility(normalize(sample(private_entire_unit=False),BASES))["state"],"incompatible")

    def test_private_collection_and_market(self):
        rows=upsert([],sample(),BASES)
        with self.assertRaises(ValueError): upsert(rows,sample(currency="CHF"),BASES)
        self.assertEqual(decode(encode(rows,BASES),BASES),rows)
        for r in [sample(ident="124",total=1800),sample(ident="125",total=100,mandatory_fees_included=None),
                  sample(ident="126",total=200,wifi_advertised=False),
                  sample(ident="127",total=300,checkin="2027-05-01",checkout="2027-07-01"),
                  sample(base="colmar",ident="128",total=2000,currency="CHF",refundable_deposit=500)]:
            rows=upsert(rows,r,BASES)
        before=deepcopy(rows)
        p=market_projection(rows,BASES,WINDOW)
        self.assertEqual(p["mulhouse"]["range_brl"],[9450,11340])
        self.assertEqual(len(p["mulhouse"]["priced"]),2)
        self.assertEqual(p["mulhouse"]["other_window_count"],1)
        self.assertIsNone(p["strasbourg"]["range_brl"])
        self.assertEqual(p["colmar"]["range_brl"],[14200,14200])
        self.assertEqual(rows,before)
        for val in (True,-1,"NaN","Infinity"):
            with self.assertRaises(ValueError): normalize(sample(total=val),BASES)

    def test_rec08_does_not_promote_market_to_documented(self):
        research=load_research(include_candidates=True)
        args=dict(research=research)
        plain=project_economics(["mulhouse"],["colmar"],**args)
        market=project_economics(["mulhouse"],["colmar"],**args,
                                  market_observations=[sample()],market_window=WINDOW)
        a,b=plain["cities"]["mulhouse"],market["cities"]["mulhouse"]
        self.assertEqual(a["documented_ranges_brl"],b["documented_ranges_brl"])
        self.assertEqual(a["complete_cost_range_brl"],b["complete_cost_range_brl"])
        self.assertEqual(b["housing"]["assisted_market"]["range_brl"],[9450,9450])
        self.assertTrue(any(x.get("market_observation") for x in planning_references(b,market["basket"])))

    def test_identity_and_plan_reset(self):
        s={"rec03a_identity":"owner:a","advisor_plan":{"plan_id":"a"}}
        reset_context(s,s["advisor_plan"])
        s["housing01_records"]=[sample()]
        s["housing01_dirty"]=True
        s["housing01_widget"]="private"
        reset_context(s,{"plan_id":"b"})
        self.assertNotIn("housing01_records",s)
        self.assertNotIn("housing01_widget",s)
        s["housing01_records"]=[sample()]
        s["rec03a_identity"]="owner:b"
        reset_context(s,{"plan_id":"b"})
        self.assertNotIn("housing01_records",s)
