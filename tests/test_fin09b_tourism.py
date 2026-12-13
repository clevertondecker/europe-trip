"""FIN09B: explicit external hotel nights, single canonical outing aggregation."""
from copy import deepcopy
from decimal import Decimal
import unittest
from data_model import load_data
from attractions_model import load_attractions
from route_budget_model import grounded_itinerary_projection
from ux48_weekend_groups_model import empty_groups,create_group
from tests.test_fin08_reserve_replay import fixture

class Fin09BTourismTests(unittest.TestCase):
    def setUp(self):
        self.plan={**fixture(),"vacation_days":30}
        self.data=load_data()
        self.catalog=load_attractions()

    def project(self,p,**kw):
        return grounded_itinerary_projection(self.data,False,p,eur_fx=6.3,chf_fx=7.1,**kw)

    def test_confirmed_baseline_unchanged_without_attributed_hotel(self):
        for total,expected in ((45,"88974.90"),(50,"94870.97"),(65,"103457.34")):
            with self.subTest(total=total):
                report=self.project({**self.plan,"total_days":total})
                self.assertEqual(report["partial_total_brl"],Decimal(expected))
                self.assertEqual(report["deposit_brl"],Decimal("630.00"))
                self.assertFalse(any(r["kind"]=="extra_hotel" for r in report["breakdown"]))

    def test_explicit_october_single_destination_night(self):
        p=self.plan
        groups=create_group(empty_groups(p),p,self.catalog,name="Interlaken",
            destinations=["interlaken"],start_date="2027-10-09",nights=1)
        before=deepcopy((p,groups))
        base=self.project(p)
        report=self.project(p,groups=groups)
        hotels=[r for r in report["breakdown"] if r["kind"]=="extra_hotel"]
        self.assertEqual(len(hotels),1)
        self.assertEqual((hotels[0]["currency"],hotels[0]["known_eur"],hotels[0]["quantity"]),("CHF",210,1))
        self.assertEqual(Decimal(str(hotels[0]["amount_brl"])),Decimal("1491.00"))
        self.assertEqual(hotels[0]["reference"]["id"],"bernerhof_oct")
        self.assertEqual(hotels[0]["reference"]["couple_unit_min"],180)
        self.assertEqual(hotels[0]["reference"]["couple_unit_max"],240)
        from outing_cost_evidence import complementary_range
        with self.assertRaisesRegex(ValueError,"já incluída"):
            complementary_range([(hotels[0]["reference"],1)],6.3,7.1)
        old={r["key"]:r["amount_brl"] for r in base["rows"]}
        new={r["key"]:r["amount_brl"] for r in report["rows"]}
        self.assertEqual({k:v for k,v in old.items() if k!="excursions"},
                         {k:v for k,v in new.items() if k!="excursions"})
        self.assertEqual(sum(v for v in new.values() if v is not None),report["partial_total_brl"])
        self.assertEqual(report["deposit_brl"],base["deposit_brl"])
        self.assertEqual((p,groups),before)
        print("FIN09B_HOTEL_REPLAY",{"baseline":str(base["partial_total_brl"]),
              "revised":str(report["partial_total_brl"]),"hotel_brl":hotels[0]["amount_brl"],
              "pending":report["pending"]})

    def test_group_without_date_or_multiple_destinations_does_not_infer_hotel(self):
        p=self.plan
        for destinations,start,nights in ((["interlaken"],None,1),
                (["interlaken","basel"],"2027-10-09",1),(["interlaken"],"2027-10-09",0)):
            with self.subTest(destinations=destinations,start=start,nights=nights):
                groups=create_group(empty_groups(p),p,self.catalog,name="Hipótese",
                                    destinations=destinations,start_date=start,nights=nights)
                report=self.project(p,groups=groups)
                self.assertFalse(any(r["kind"]=="extra_hotel" for r in report["breakdown"]))

    def test_two_nights_and_cross_season(self):
        from outing_financial_projection import _supplements
        from outing_cost_evidence import load_outing_evidence
        evidence=load_outing_evidence(catalog=self.catalog)
        for start,nights,expected in (("2027-10-09",2,420),("2027-10-30",3,None)):
            with self.subTest(start=start,nights=nights):
                result=_supplements("interlaken",[],self.catalog,evidence,False,
                    {"kind":"hypothetical_one_visit","dates":[]},
                    (("interlaken",),"selestat","A definir",start,nights),"selestat")
                hotel=result["hotel"]
                if expected is None:
                    self.assertIsNone(hotel)
                else:
                    self.assertEqual(hotel["planning_unit_amount"]*hotel["quantity"],expected)

    def test_selected_published_tickets_and_optional_access(self):
        from outing_financial_projection import _supplements
        from outing_cost_evidence import load_outing_evidence
        evidence=load_outing_evidence(catalog=self.catalog)
        visit={"kind":"hypothetical_one_visit","dates":[]}
        result=_supplements("mulhouse",["mulhouse_auto","mulhouse_historical","mulhouse_train"],
                            self.catalog,evidence,False,visit,None,"selestat")
        self.assertEqual({k:v["amount"] for k,v in result["tickets"].items()},
                         {"mulhouse_auto":19,"mulhouse_historical":0})
        empty=_supplements("mulhouse",[],self.catalog,evidence,False,visit,None,"selestat")
        self.assertEqual(empty["tickets"],{})
        harder=_supplements("interlaken",["interlaken_harder"],self.catalog,evidence,False,visit,None,"selestat")
        self.assertEqual(harder["tickets"],{})

    def test_regional_alternatives_and_dining_context_do_not_change_ledger(self):
        p=self.plan
        report=self.project(p)
        details=report["destination_details"]
        expected={"obernai":{"fluo_group_weekend":40,"alsa_group_alsace":45,"alsa_group_department":28},
                  "basel":{"fluo_group_weekend":40,"alsa_group_alsace":45},
                  "interlaken":{"sbb_saver_day_no_card":104}}
        for dest,prices in expected.items():
            alternatives=details[dest]["directional_references"]["regional_alternatives"]
            self.assertEqual({r["id"]:r["couple_amount"] for r in alternatives},prices)
            self.assertTrue(all(not r["included_in_budget"] for r in alternatives))
        self.assertEqual(details["basel"]["dining_references"][0]["amount"],28)
        self.assertEqual(details["interlaken"]["dining_references"][0]["amount"],16.5)
        self.assertFalse(any(r.get("included_in_budget") for d in details.values()
                             for r in d["dining_references"]))
        self.assertEqual(report["partial_total_brl"],Decimal("103457.34"))
        self.assertEqual(report["known_outings_brl"],Decimal("0.00"))
        self.assertEqual(report["deposit_brl"],Decimal("630.00"))
