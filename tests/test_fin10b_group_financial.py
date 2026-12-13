"""FIN10B: shared expenses are partial, scoped and reconciled."""
import unittest
from copy import deepcopy
from decimal import Decimal as D
from unittest.mock import patch

from attractions_model import load_attractions
from data_model import load_data
from financial_dashboard_model import planning_reserve_summary
from route_budget_model import grounded_itinerary_projection,outing_hypothesis_scope
from tests.test_fin08_reserve_replay import fixture
from ux45_outing_contract import apply_outing
from ux48_weekend_groups_model import empty_groups,create_group,update_group


class Fin10GroupFinancialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=load_attractions()
        cls.data=load_data()

    def setUp(self):
        self.plan={**fixture(),"base_city":"colmar","vacation_days":20}
        for dest in ("lauterbrunnen","wengen"):
            ids=[a["id"] for a in self.catalog["attractions"] if a["destination_id"]==dest][:1]
            self.plan,_=apply_outing(self.plan,self.catalog,dest,ids,confirmed=True)
        self.dests=["interlaken","lauterbrunnen","wengen"]

    def group(self,**kw):
        return create_group(empty_groups(self.plan),self.plan,self.catalog,name="Alpes",
                            destinations=self.dests,start_date="2027-10-09",**kw)

    def project(self,groups=None,plan=None,**kw):
        return grounded_itinerary_projection(self.data,False,plan or self.plan,eur_fx=6.3,chf_fx=7.1,
                                              groups=groups,**kw)

    def bridge(self,report):
        self.assertTrue(report["available"],report["pending"])
        total=sum((D(str(row["amount_brl"])) for row in report["breakdown"]),D(0))
        self.assertEqual(total,report["known_outings_brl"] or D(0))
        details=[d for d in report["destination_details"].values()]+list(report["group_details"].values())
        self.assertEqual(sum((d["known_brl"] or D(0) for d in details),D(0)),total)
        self.assertEqual(sum((r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),D(0)),
                         report["partial_total_brl"])

    def test_temporary_base_hotel_once_and_dispersion(self):
        legacy=self.group(nights=2)
        base=self.project(legacy)
        self.assertFalse(base["group_details"])
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        before=deepcopy((self.plan,state))
        with patch("log01d_fare_planning_model.directed_fare_references",return_value={}):
            report=self.project(state)
        self.bridge(report)
        gid=state["groups"][0]["id"]
        details=report["group_details"][gid]
        hotel=[r for r in report["breakdown"] if r["kind"]=="extra_hotel"]
        self.assertEqual(len(hotel),1)
        self.assertEqual((hotel[0]["group_id"],hotel[0]["quantity"],hotel[0]["currency"]),
                         (gid,2,"CHF"))
        self.assertNotIn("destination_id",hotel[0])
        self.assertEqual(D(str(hotel[0]["amount_brl"])),D("2982.00"))
        self.assertEqual(details["known_brl"],D("2982.00"))
        self.assertEqual(report["partial_total_brl"]-base["partial_total_brl"],D("2982.00"))
        self.assertEqual(planning_reserve_summary(report,self.plan)["outing_hotel_upside_brl"],D("426.00"))
        self.assertEqual(report["deposit_brl"],base["deposit_brl"])
        self.assertEqual({r["key"]:r["amount_brl"] for r in report["rows"] if r["key"]!="excursions"},
                         {r["key"]:r["amount_brl"] for r in base["rows"] if r["key"]!="excursions"})
        self.assertEqual((self.plan,state),before)

    def test_partial_exact_pair_and_scope_invalidation(self):
        self.plan["assignments"]={"2027-10-10":"lauterbrunnen","2027-10-11":"wengen"}
        state=self.group(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        def ref(a,b,cur,value,observed):
            return {"origin_id":a,"destination_id":b,"currency":cur,"couple_amount":value,
                    "source_url":"https://example.org/synthetic-test-only","observed_date":observed,
                    "checked_at":"2026-12-01","basis":"calendar_from","brand":"fixture",
                    "fare_class":"second","conditions":"Preço desde, por adulto na fonte.",
                    "eligibility_verified":False}
        synthetic={("colmar","interlaken"):{"references":[ref("colmar","interlaken","EUR",40,"2026-12-12")]},
                   ("interlaken","lauterbrunnen"):{"references":[ref("interlaken","lauterbrunnen","CHF",16,"2026-12-13")]}}
        with patch("log01d_fare_planning_model.directed_fare_references",return_value=synthetic):
            report=self.project(state)
            self.bridge(report)
            legs=[r for r in report["group_details"][gid]["breakdown"] if r["kind"]=="rail_direction"]
            self.assertEqual(len(legs),2)
            self.assertEqual({(r["origin_id"],r["arrival_id"],r["currency"],r["known_eur"]) for r in legs},
                             {("colmar","interlaken","EUR",40),("interlaken","lauterbrunnen","CHF",16)})
            self.assertEqual(sum(D(str(r["amount_brl"])) for r in legs),D("365.60"))
            self.assertTrue(any("lauterbrunnen → interlaken" in x for x in report["group_details"][gid]["pending"]))
            scope=outing_hypothesis_scope("fixture",self.plan,report)
            renamed=update_group(state,self.plan,self.catalog,gid,name="Outro",notes="Somente edição")
            self.assertEqual(outing_hypothesis_scope("fixture",self.plan,self.project(renamed)),scope)
            changed=update_group(state,self.plan,self.catalog,gid,strategy="continuous")
            self.assertNotEqual(outing_hypothesis_scope("fixture",self.plan,self.project(changed)),scope)

    def test_wrong_base_and_undated_groups_do_not_price_hotel(self):
        state=self.group(strategy="temporary_base",nights=1,overnight_location_id="interlaken")
        gid=state["groups"][0]["id"]
        for plan,groups in (({**self.plan,"base_city":"selestat"},state),
                            (self.plan,update_group(state,self.plan,self.catalog,gid,start_date=None))):
            with self.subTest(base=plan["base_city"],start=groups["groups"][0]["start_date"]):
                report=self.project(groups,plan)
                self.bridge(report)
                self.assertFalse(report["group_details"][gid]["breakdown"])
                self.assertTrue(report["group_details"][gid]["pending"])
