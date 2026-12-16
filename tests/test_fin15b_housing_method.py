"""FIN15B B2 regression tests: preserve coherent central references."""
from copy import deepcopy
from datetime import date
from decimal import Decimal as D
import unittest
from unittest.mock import patch

from housing_finance_model import planning_housing_band
from rec08_economic_comparison_model import housing_window
from italy_housing_model import load_italy_housing
from italy_financial_projection import _planning_lodging, select_honeymoon_lodging
from tests.test_fin08_reserve_replay import fixture


class Fin15BHousingMethodTests(unittest.TestCase):
    def test_observed_eur_display_matches_audit_without_rounding_source(self):
        from housing_finance_ui import observed_eur_display
        for value, expected in ((D("2695.085"), "2695.09"), (D("100.005"), "100.01"),
                                (D("100.004"), "100.00"), (D("3858"), "3858.00")):
            with self.subTest(value=value):
                self.assertEqual(observed_eur_display(value), expected)
        original = D("2695.085")
        self.assertEqual(observed_eur_display(original), "2695.09")
        self.assertEqual(original * D("6.30"), D("16979.03550"))

    def test_italian_published_totals_are_exact_context_not_adoptable(self):
        from italy_housing_model import dated_stay_references,validate_italy_housing,stay_reference
        from italy_financial_projection import lodging_candidates
        h=load_italy_housing()
        for city,start,nights,n in (("rome","2027-09-08",5,8),("maiori","2027-09-13",8,8),
                                     ("naples","2027-09-21",1,5)):
            refs=dated_stay_references(h,city,start,nights)
            self.assertEqual(len(refs),n)
            self.assertTrue(all(r["adoptable"] is False for r in refs))
            self.assertEqual(len({r["booking_id"] for r in refs}),n)
            self.assertEqual(dated_stay_references(h,city,start,nights+1),[])
            self.assertEqual(dated_stay_references(h,city,None,nights),[])
            for r in refs:
                self.assertEqual(D(str(r["lodging"]))+D(str(r["published_taxes_and_fees"])),D(str(r["amount"])))
            choices=lodging_candidates(h,city,date.fromisoformat(start),nights)
            without=deepcopy(h)
            without["properties"]=[p for p in without["properties"] if any(o["status"]!="dated_stay_context" for o in p["offers"])]
            for p in without["properties"]:
                p["offers"]=[o for o in p["offers"] if o["status"]!="dated_stay_context"]
            self.assertEqual([o["id"] for p,o,r in choices],[o["id"] for p,o,r in lodging_candidates(without,city,date.fromisoformat(start),nights)])
            for p in h["properties"]:
                for o in p["offers"]:
                    if o["status"]=="dated_stay_context":
                        ref=stay_reference(p,o,nights,checkin=start)
                        self.assertFalse(ref["eligible_reference"])
                        self.assertIsNone(ref["confirmed_total_eur"])
        self.assertEqual(len([p for p in h["properties"] if p["name"]=="Pensione Reale"]),1)
        for field,value in (("amount",1),("travelers",1),("published_taxes_and_fees",-1)):
            bad=deepcopy(h)
            offer=next(o for p in bad["properties"] for o in p["offers"] if o["status"]=="dated_stay_context")
            offer["published_stay_total"][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_italy_housing(bad)

    def test_new_operator_tariffs_do_not_replace_editorial_comfort_references(self):
        from italy_financial_projection import lodging_candidates
        h=load_italy_housing()
        new={"vesuvio_weekend_napoli","vesuvio_decumani_charme","vesuvio_design_ata"}
        records=[p for p in h["properties"] if p["id"] in new]
        self.assertEqual({p["id"] for p in records},new)
        self.assertEqual(sum(len(p["offers"]) for p in records),5)
        self.assertTrue(all(o["evidence_kind"]=="indicative_tariff_table"
                            and not o["availability_confirmed"] and not o["reserved"]
                            and "honeymoon_fit" not in o
                            for p in records for o in p["offers"]))
        baseline={**h,"properties":[p for p in h["properties"] if p["id"] not in new]}
        for city,start,nights,expected in (
            ("rome",date(2027,9,8),5,{"vesuvio_design_ata_fonte","vesuvio_design_ata_angularis"}),
            ("naples",date(2027,9,21),1,{"vesuvio_weekend_napoli_double",
                "vesuvio_decumani_charme_comfort","vesuvio_decumani_charme_superior"})):
            with self.subTest(city=city):
                options=lodging_candidates(h,city,start,nights)
                self.assertEqual({o["id"] for p,o,_ in options if p["id"] in new},expected)
                for variant in ("balanced","experience"):
                    choice,segments,_=_planning_lodging(h,city,start,nights,variant)
                    before,old_segments,_=_planning_lodging(baseline,city,start,nights,variant)
                    self.assertEqual(choice,before)
                    self.assertEqual(segments,old_segments)
        self.assertEqual(len([p for p in records if p["city"]=="naples"]),2)

    def test_indicative_tariffs_do_not_break_unique_documented_planning_range(self):
        h=load_italy_housing()
        p=next(p for p in h["properties"] if p["id"]=="medea_naples")
        other=next(p for p in h["properties"] if p["id"]=="vesuvio_weekend_napoli")
        when=date(2027,9,21)
        for props in ([p,other],[other,p]):
            choice,segments,reason=_planning_lodging({"properties":props},"naples",when,1,"balanced")
            self.assertEqual(choice[0]["id"],p["id"])
            self.assertEqual(segments[0][1]["nightly_eur_max"],136)
            self.assertIn("Única faixa de planejamento documentada",reason)
        duplicate=self.alternative(p,"_synthetic",0)
        for props in ([p,duplicate,other],[other,duplicate,p]):
            choice,segments,_=_planning_lodging({"properties":props},"naples",when,1,"balanced")
            self.assertIsNone(choice)
            self.assertFalse(segments)
        unrelated=deepcopy(other)
        unrelated["offers"][0].pop("evidence_kind")
        unrelated["offers"][0]["nightly_eur_min"]=150
        unrelated["offers"][0]["nightly_eur_max"]=160
        choice,segments,_=_planning_lodging({"properties":[p,unrelated]},"naples",when,1,"balanced")
        self.assertIsNone(choice)
        self.assertFalse(segments)

    def test_central_fees_and_deposit_follow_rent_contributors(self):
        samples=[{"id":"a","rent_eur":D(1000),"cleaning_eur":100,"deposit_eur":1000},
                 {"id":"b","rent_eur":D(2000),"cleaning_eur":20,"deposit_eur":200},
                 {"id":"c","rent_eur":D(3000),"cleaning_eur":300,"deposit_eur":3000}]
        group={"base_id":"colmar","samples":samples,"central_eur":D(2000),
               "platform":"morningcroissant","billing_months":2,
               "utilities_included":["water","electricity","heating","internet"]}
        w=housing_window(fixture())
        with patch("housing_finance_model._replacement_housing_context",return_value=[]):
            band=planning_housing_band({"kind":"monthly","group":group},w)
            central=band["scenarios"]["likely"]
            self.assertEqual(central["cleaning_eur"],D(20))
            self.assertEqual(central["deposit_eur"],D(200))
            self.assertEqual(band["scenarios"]["conservative"]["deposit_eur"],D(3000))
            samples[1]["deposit_eur"]=None
            samples[1]["cleaning_eur"]=None
            central=planning_housing_band({"kind":"monthly","group":group},w)["scenarios"]["likely"]
            self.assertIsNone(central["deposit_eur"])
            self.assertEqual(central["cleaning_eur"],D("97.50"))
            samples[1]["deposit_eur"]=0
            central=planning_housing_band({"kind":"monthly","group":group},w)["scenarios"]["likely"]
            self.assertEqual(central["deposit_eur"],D(0))

    def test_bounds_keep_charges_of_the_same_property(self):
        samples=[{"id":"a","rent_eur":D(1000),"cleaning_eur":900,"deposit_eur":100},
                 {"id":"b","rent_eur":D(1500),"cleaning_eur":10,"deposit_eur":200},
                 {"id":"c","rent_eur":D(2000),"cleaning_eur":20,"deposit_eur":300}]
        g={"base_id":"colmar","samples":samples,"central_eur":D(1500),
           "platform":"morningcroissant","billing_months":2,
           "utilities_included":["water","electricity","heating","internet"]}
        with patch("housing_finance_model._replacement_housing_context",return_value=[]):
            band=planning_housing_band({"kind":"monthly","group":g},housing_window(fixture()))
        self.assertEqual(band["scenarios"]["economy"]["rent_eur"],D(1500))
        self.assertEqual(band["scenarios"]["economy"]["cleaning_eur"],D(10))
        self.assertEqual(band["scenarios"]["economy"]["deposit_eur"],D(200))
        self.assertEqual(band["scenarios"]["conservative"]["rent_eur"],D(2000))
        self.assertEqual(band["scenarios"]["conservative"]["cleaning_eur"],D(20))
        self.assertLessEqual(band["scenarios"]["economy"]["expense_eur"],band["scenarios"]["likely"]["expense_eur"])

    def test_contract_scenarios_do_not_claim_exemption_or_reduce_reserve(self):
        sample={"id":"a","rent_eur":D(2360),"cleaning_eur":150,"deposit_eur":1900}
        g={"base_id":"colmar","samples":[sample],"central_eur":D(2360),
           "platform":"morningcroissant","billing_months":2,
           "utilities_included":["water","internet"]}
        w=housing_window(fixture())
        with patch("housing_finance_model._replacement_housing_context",return_value=[]):
            band=planning_housing_band({"kind":"monthly","group":g},w)
        scenarios=band["conditional_contract_scenarios"]
        self.assertEqual(len(scenarios),2)
        self.assertIsNone(scenarios[0]["tax_eur"])
        self.assertEqual(scenarios[0]["conditional_exclusion"],"tax_eur")
        self.assertEqual(scenarios[0]["expense_eur"],band["scenarios"]["likely"]["expense_eur"]-band["scenarios"]["likely"]["tax_eur"])
        self.assertEqual(scenarios[1]["expense_eur"],band["scenarios"]["likely"]["expense_eur"])
        self.assertTrue(all(not x["confirmed"] for x in scenarios))

    @staticmethod
    def alternative(p,suffix,increment=0):
        q=deepcopy(p)
        q["id"] += suffix
        for o in q["offers"]:
            o["id"]+=suffix
            for k in ("nightly_eur_min","nightly_eur_max"):
                if o[k] is not None:
                    o[k]+=increment
        return q

    def test_multiple_comparable_comfort_references_preserve_coverage(self):
        h=load_italy_housing()
        p=next(p for p in h["properties"] if p["id"]=="pensione_reale")
        q=self.alternative(p,"_synthetic",20)
        when=date(2027,9,13)
        original=deepcopy((p,q))
        for props in ([p,q],[q,p]):
            catalog={"properties":props}
            self.assertIsNone(select_honeymoon_lodging(catalog,"maiori",when,8,"balanced")[0])
            choice,segments,reason=_planning_lodging(catalog,"maiori",when,8,"balanced")
            self.assertEqual(choice[0]["id"],q["id"])
            self.assertEqual(sum(n for _,_,n in segments),8)
            self.assertIn("não escolha nem reserva",reason)
            self.assertTrue(all(x["id"]==q["id"] for x,_,_ in segments))
        self.assertEqual((p,q),original)
        for o in q["offers"]:
            o["breakfast"]="extra"
        choice,segments,_=_planning_lodging({"properties":[p,q]},"maiori",when,8,"balanced")
        self.assertIsNone(choice)
        self.assertFalse(segments)

    def test_italian_range_uses_whole_stays_only_when_charges_known(self):
        from italy_financial_projection import _lodging_alternative_ranges
        h=load_italy_housing()
        p=next(p for p in h["properties"] if p["id"]=="pensione_reale")
        q=self.alternative(p,"_synthetic",20)
        for prop in (p,q):
            for o in prop["offers"]:
                o["conditions"]+="; taxa turística incluídos"
                o["mandatory_fees"]={k:0 for k in o["mandatory_fees"]}
        # Only test the coastline block; no fake Rome/Naples ledger rows.
        plan={"departure_date":"2027-09-13","italy_proposal":{
            "rome_nights":0,"coast_nights":8,"naples_nights":0,
            "coast_base_proposed":"maiori","variant":"balanced"}}
        selected,segments,_=_planning_lodging({"properties":[p,q]},"maiori",date(2027,9,13),8,"balanced")
        self.assertIsNotNone(selected)
        rows=[{"reference_id":o["id"],"quantity":n,"fx":6.3,
               "amount_brl":float(D(str(o["nightly_eur_max"]))*n*D("6.3"))}
              for _,o,n in segments]
        result=_lodging_alternative_ranges({"properties":[p,q]},plan,rows,[])
        self.assertEqual(len(result),1)
        group=result[0]
        self.assertTrue(group["complete_scope"])
        self.assertEqual(group["count"],2)
        self.assertEqual(group["observed_total_min_brl"],D(9072))
        self.assertEqual(group["observed_total_max_brl"],D(10080))
        self.assertEqual(group["canonical_total_brl"],D(10080))
        # Unknown mandatory fee cannot be declared zero. Keep room-only context.
        for prop in (p,q):
            for o in prop["offers"]:
                o["mandatory_fees"]["cleaning_eur"]=None
        group=_lodging_alternative_ranges({"properties":[p,q]},plan,rows,[])[0]
        self.assertFalse(group["complete_scope"])
        self.assertIsNone(group["observed_total_min_brl"])
        self.assertEqual(group["room_min_brl"],D(9072))

    def test_segmented_reference_independent_of_catalog_order(self):
        h=load_italy_housing()
        p=next(p for p in h["properties"] if p["id"]=="quodlibet_rome")
        q=self.alternative(p,"_synthetic",10)
        for props in ([p,q],[q,p]):
            choice,segments,reason=_planning_lodging({"properties":props},"rome",date(2027,9,8),5,"balanced")
            self.assertEqual(choice[0]["id"],q["id"])
            self.assertEqual([n for _,_,n in segments],[1,4])
            self.assertTrue(all(x["id"]==q["id"] for x,_,_ in segments))
            self.assertIn("não escolha nem reserva",reason)


if __name__=="__main__":
    unittest.main()
