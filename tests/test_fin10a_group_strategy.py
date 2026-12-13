"""FIN10A: explicit intent on the existing UX48 sidecar."""
import unittest
from copy import deepcopy
from attractions_model import load_attractions
from trip_plan_model import new_plan
from ux45_outing_contract import apply_outing,remove_outing
from ux48_weekend_groups_model import (empty_groups,create_group,update_group,group_strategy_legs,
    export_groups,import_groups,reconcile_removed_outings,eligible_weekends)


class Fin10StrategyTests(unittest.TestCase):
    def setUp(self):
        self.catalog=load_attractions()
        self.plan=new_plan(base="colmar")
        for dest in ("interlaken","lauterbrunnen","wengen"):
            ids=[a["id"] for a in self.catalog["attractions"] if a["destination_id"]==dest][:1]
            self.plan,_=apply_outing(self.plan,self.catalog,dest,ids,confirmed=True)
        self.state=empty_groups(self.plan)
        self.dests=["interlaken","lauterbrunnen","wengen"]

    def make(self,**kw):
        return create_group(self.state,self.plan,self.catalog,name="Alpes",destinations=self.dests,**kw)

    def test_legacy_unchanged_and_explicit_topologies(self):
        legacy=self.make(nights=2,notes="Polo em Interlaken")
        self.assertNotIn("strategy",legacy["groups"][0])
        self.assertEqual(group_strategy_legs(legacy["groups"][0]),[])
        self.assertEqual(import_groups(export_groups(legacy,self.plan,self.catalog),self.plan,self.catalog),legacy)
        for strategy,expected in (
            ("independent",[leg for d in self.dests for leg in (("colmar",d,"entry"),(d,"colmar","return"))]),
            ("continuous",[("colmar","interlaken","entry"),("interlaken","lauterbrunnen","internal"),
                          ("lauterbrunnen","wengen","internal"),("wengen","colmar","return")]),
            ("temporary_base",[("colmar","interlaken","entry"),("interlaken","lauterbrunnen","entry"),
                               ("lauterbrunnen","interlaken","return"),("interlaken","wengen","entry"),
                               ("wengen","interlaken","return"),("interlaken","colmar","return")])):
            with self.subTest(strategy=strategy):
                state=self.make(strategy=strategy,nights=2 if strategy=="temporary_base" else 0,
                    overnight_location_id="interlaken" if strategy=="temporary_base" else None)
                self.assertEqual(group_strategy_legs(state["groups"][0]),expected)
                self.assertEqual(import_groups(export_groups(state,self.plan,self.catalog),self.plan,self.catalog),state)
                from continuity_archive_model import make_archive,export_archive,import_archive
                archive=make_archive(self.plan,self.catalog,weekend_groups=state)
                self.assertEqual(import_archive(export_archive(archive,self.catalog),self.catalog)["weekend_groups"],state)

    def test_invalid_intent_and_recovery(self):
        for kw in (dict(strategy="independent",nights=1),dict(strategy="temporary_base"),
                   dict(strategy="temporary_base",nights=1,overnight_location_id="colmar"),
                   dict(strategy="continuous",nights=0,overnight_location_id="interlaken"),
                   dict(strategy="other")):
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                self.make(**kw)
        state=self.make(strategy="temporary_base",nights=2,overnight_location_id="interlaken")
        before=deepcopy(state)
        gid=state["groups"][0]["id"]
        renamed=update_group(state,self.plan,self.catalog,gid,name="Novo",notes="Revisar")
        self.assertEqual(group_strategy_legs(renamed["groups"][0]),group_strategy_legs(state["groups"][0]))
        reordered=update_group(state,self.plan,self.catalog,gid,destinations=list(reversed(self.dests)))
        self.assertEqual(group_strategy_legs(reordered["groups"][0]),[])
        trimmed,_=remove_outing(self.plan,self.catalog,"interlaken",confirmed=True)
        restored=reconcile_removed_outings(state,trimmed,self.catalog)
        self.assertEqual(restored["groups"][0]["destinations"],self.dests[1:])
        self.assertEqual(restored["groups"][0]["nights"],2)
        self.assertEqual(group_strategy_legs(restored["groups"][0]),[])
        self.assertEqual(state,before)

    def test_eligible_dates_use_same_strategy_contract(self):
        candidates=eligible_weekends(self.state,self.plan,self.catalog,destinations=self.dests,
                                    nights=1,strategy="independent")
        self.assertTrue(candidates)
        self.assertTrue(all(not x["eligible"] for x in candidates))
        candidates=eligible_weekends(self.state,self.plan,self.catalog,destinations=self.dests,
                                    nights=2,strategy="temporary_base",overnight_location_id="interlaken")
        self.assertTrue(any(x["eligible"] for x in candidates))


    def test_sparse_fares_preserve_exact_direction_and_currency(self):
        from log01d_fare_planning_model import directed_fare_references
        def observed(a,b,cur,minor):
            return {"origin_id":a,"destination_id":b,"currency":cur,"amount_minor":minor,
                    "status":"observed_calendar","passengers":1,"direction":"oneway",
                    "kind":"advertised_from","transport_mode":"rail_label","fare_class":"second",
                    "source_url":"https://www.sncf-connect.com/train/trajet/colmar/bale",
                    "travel_date":"2026-12-12","researched_at":"2026-12-08",
                    "commercial_brand":"rail","evidence_note":"Preço desde por adulto, sem comprovação de disponibilidade."}
        sources={"fares":{"references":[observed("colmar","basel","EUR",1800),
                                       observed("interlaken","lauterbrunnen","CHF",800)]},
                 "legacy_rail":{"observations":[]},"rail_quotes":{"records":[]}}
        pairs=[("colmar","basel"),("basel","colmar"),("interlaken","lauterbrunnen")]
        found=directed_fare_references(pairs,sources=sources)
        self.assertEqual(found[("colmar","basel")]["references"][0]["couple_amount"],36)
        self.assertEqual(found[("basel","colmar")]["references"],[])
        swiss=found[("interlaken","lauterbrunnen")]["references"][0]
        self.assertEqual((swiss["currency"],swiss["couple_amount"]),("CHF",16))
        self.assertNotIn("couple_eur",swiss)
