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

    def test_archive_window_migration_and_stats(self):
        import json
        from housing_assisted_model import decode_archive,stable_id,pasted_listing
        rows=upsert([],sample(),BASES)
        rows=upsert(rows,sample(ident="124",total=1800),BASES)
        self.assertEqual(decode_archive(encode(rows,BASES,WINDOW),BASES),(rows,WINDOW))
        old=json.dumps({"schema_version":1,"observations":rows}).encode()
        self.assertEqual(decode_archive(old,BASES),(rows,WINDOW))
        other=upsert(rows,sample(ident="125",checkin="2027-05-01",checkout="2027-07-01"),BASES)
        legacy=json.dumps({"schema_version":1,"observations":other}).encode()
        self.assertIsNone(decode_archive(legacy,BASES)[1])
        p=market_projection(rows,BASES,WINDOW)["mulhouse"]
        self.assertEqual(p["total_stats_brl"],{"min":9450,"median":10395,"max":11340})
        self.assertEqual(p["researched"],2)
        self.assertEqual(stable_id(rows[0]),stable_id(list(reversed(rows))[1]))
        self.assertEqual(pasted_listing("Anúncio: https://www.airbnb.fr/rooms/123?private=1"),
                         "https://www.airbnb.com/rooms/123")
        self.assertIsNone(normalize(sample(internet_verified=True),BASES)["internet_verified"])

    def test_financial_reference_replacement_and_adjustment(self):
        from unittest.mock import patch
        from rec08_economic_comparison_ui import _adopt_market,_adopt,_save_city,_adjust_same_housing,clear_market_adoptions
        state={"rec08_hypotheses":{"mulhouse":{"deposit":900,"fees":{"amount":45,"basis":"manual_hypothesis"},
               "utilities_internet":{"amount":22,"basis":"manual_hypothesis"}}},
               "rec08_hypotheses_context":"ctx"}
        base="mulhouse";key="rec08_ctx"
        opt={"amount_eur":1500,"source_url":"https://www.airbnb.com/rooms/123",
             "limitations":"Market reference","observation_id":"stable","market_window":list(WINDOW),"deposit_eur":200}
        with patch("rec08_economic_comparison_ui.st.session_state",state):
            _adopt_market(base,opt,key)
            row=state["rec08_hypotheses"][base]
            self.assertEqual(row["fees"]["amount"],0)
            self.assertEqual(row["deposit"],200)
            self.assertNotIn("utilities_internet",row)
            state["adjust"]="1600"
            _adjust_same_housing(base,key,"adjust")
            self.assertEqual(state["rec08_hypotheses"][base]["housing"]["housing_origin"]["observation_id"],"stable")
            self.assertEqual(state["rec08_hypotheses"][base]["deposit"],200)
            state[key+"_"+base+"_housing"]="1900"
            _save_city(base,["housing","fees","utilities_internet"],key+"_"+base+"_deposit",key)
            row=state["rec08_hypotheses"][base]
            self.assertEqual(row["housing"]["basis"],"manual_hypothesis")
            self.assertIsNone(row["fees"])
            self.assertIsNone(row["deposit"])
            _adopt_market(base,opt,key)
            _adopt(base,"housing",1700,"https://example.org/offer","Historical reference",key)
            row=state["rec08_hypotheses"][base]
            self.assertNotIn("deposit",row)
            self.assertNotIn("fees",row)
            _adopt_market(base,opt,key)
            self.assertTrue(clear_market_adoptions(state))
            self.assertNotIn("housing",state["rec08_hypotheses"][base])

    def test_recovery_with_mocked_store(self):
        from unittest.mock import Mock,patch
        from housing_assisted_ui import _restore_once
        from private_continuity_store import StorageConflict
        rows=upsert([],sample(),BASES)
        remote=Mock()
        remote.load.return_value=(encode(rows,BASES,WINDOW),17)
        state={"rec03a_identity":"owner:a"}
        ctx=reset_context(state,{"plan_id":"trip-test"})
        with patch("housing_assisted_ui.st.session_state",state),patch("housing_assisted_ui._store",return_value=remote):
            _restore_once(ctx,BASES)
            self.assertEqual(state["housing01_window"],WINDOW)
            self.assertEqual(state["housing01_records"],rows)
            self.assertEqual(state["housing01_generation"],17)
            self.assertFalse(state["housing01_dirty"])
            _restore_once(ctx,BASES)
            remote.load.assert_called_once()
        state={}
        with patch("housing_assisted_ui.st.session_state",state),patch("housing_assisted_ui._store",return_value=remote):
            remote.load.side_effect=StorageConflict("conflict")
            _restore_once(ctx,BASES)
            self.assertNotIn("housing01_loaded",state)
            self.assertIn("housing01_notice",state)
