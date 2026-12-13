"""REC14A: sparse documentary time filter, not recommendation policy."""
from copy import deepcopy
from functools import partial
from unittest import TestCase
from unittest.mock import Mock
from practical_trip_comparison_model import direction, time_limit_direction, time_limit_status, project_destination_time_limit
from rec12c_grouped_outings_model import recover_directed_references
from rec06_base_research_model import current_projection_options
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from trip01_supplemental_discovery import build_exploration_discovery
from tools.audit_data51a_decision_readiness import public_scope
from rec13a_discovery_model import project_discovery
from rec03a_session import reconcile_time_limit, clear_recommendation_context


def reference(minutes, **extra):
    return direction({"status":"indicative","origin_id":"a","destination_id":"b",
        "minutes":minutes,"source_url":"https://example.org/route",
        "origin_station":"A","destination_station":"B","mode":"rail",
        "scope":"station_named_in_route_page","duration_kind":"published_route_minimum",**extra})


class DestinationTimeLimitTest(TestCase):
    def test_threshold_and_unknown(self):
        missing=reference(None,status="unknown")
        for m in (179,180,181):
            self.assertEqual(time_limit_status([reference(m)],180),"met" if m<=180 else "not_met")
        self.assertEqual(time_limit_status([reference(180),missing],180),"indeterminate")
        self.assertEqual(time_limit_status([reference(181),missing],180),"not_met")
        self.assertEqual(time_limit_status([reference(180),reference(179)],180),"met")
        for d in (reference(90,origin_station=None),reference(90,scope="city_level_ambiguous"),
                  reference(90,duration_kind="unknown")):
            self.assertEqual(time_limit_status([d],180),"indeterminate")
        disputed=reference(180)
        disputed["context"]=[{"observation":{"duration_min":181}}]
        self.assertEqual(time_limit_status([disputed],180),"indeterminate")
        disputed["context"]=[{"observation":{"duration_min":179},"original":{"duration_min":181}}]
        self.assertEqual(time_limit_status([disputed],180),"indeterminate")
        self.assertEqual(time_limit_direction(disputed,180),("unknown","referências divergentes"))
        from practical_trip_comparison_model import context_crosses_limit
        self.assertTrue(context_crosses_limit(disputed,180))
        self.assertFalse(context_crosses_limit(disputed,181))
        disputed["context"]=[]
        disputed["alerts"].append("material_context_divergence")
        self.assertEqual(time_limit_status([disputed],180),"indeterminate")

    def test_public_paris_sparse_and_parity(self):
        discovery=build_exploration_discovery()
        interests,scope=public_scope(discovery,False)
        options=current_projection_options()
        result=recommend_bases(interests,scope,discovery=discovery,
            research=load_research(include_candidates=True),projection_options=options)
        original=deepcopy(result)
        potential=project_discovery(result)
        bases=[c["base_id"] for c in result["candidates"]]
        self.assertEqual(len(bases),34)
        lookup=Mock(wraps=partial(recover_directed_references,projection_options=options))
        rows=project_destination_time_limit(result,bases,"paris",180,
                                           projection_options=options,lookup=lookup)
        self.assertEqual(set(rows),set(bases))
        self.assertEqual(rows["saint_louis"]["status"],"not_met")
        self.assertEqual(rows["saint_louis"]["outbound"]["minutes"],185)
        self.assertEqual(rows["saint_louis"]["inbound"]["minutes"],217)
        self.assertTrue(all("paris" in key for key in lookup.call_args.args[0]))
        self.assertTrue(all(key[0]=="paris" for key in lookup.call_args.args[0]))
        no_lookup=Mock(side_effect=AssertionError("Ida já está na matriz"))
        one=project_destination_time_limit(result,bases,"paris",180,
            include_return=False,projection_options=options,lookup=no_lookup)
        no_lookup.assert_not_called()
        self.assertTrue(all(r["inbound"] is None for r in one.values()))
        # DATA64: the 185-minute city-level outbound has unreconciled
        # stations; only the selected 217-minute inbound supports failure.
        self.assertEqual(one["saint_louis"]["status"],"indeterminate")
        self.assertEqual(one["saint_louis"]["direction_outcomes"]["outbound"],
                         ("unknown","estações não reconciliadas"))
        self.assertEqual(rows["saint_louis"]["direction_outcomes"]["inbound"][0],"above")
        self.assertEqual(result,original)
        self.assertEqual(project_discovery(result),potential)
        local=project_destination_time_limit(result,["colmar"],"colmar",180,
            projection_options=options,lookup=no_lookup)
        self.assertTrue(local["colmar"]["local"])
        self.assertEqual(local["colmar"]["status"],"indeterminate")

    def test_scope_and_identity_clear(self):
        state={"rec03a_time_limit_destination_shadow":"paris",
               "rec03a_time_limit_minutes_shadow":180,"rec03a_choice":["metz"],
               "advisor_plan":{"unchanged":True}}
        reconcile_time_limit(state,{"destination_ids":["paris","basel"]})
        self.assertEqual(state["rec03a_time_limit_destination_shadow"],"paris")
        reconcile_time_limit(state,{"destination_ids":["basel"]})
        self.assertFalse(any(k.startswith("rec03a_time_limit_") for k in state))
        self.assertEqual(state["rec03a_choice"],["metz"])
        state["rec03a_time_limit_destination_shadow"]="basel"
        clear_recommendation_context(state)
        self.assertNotIn("rec03a_time_limit_destination_shadow",state)
        self.assertEqual(state["advisor_plan"],{"unchanged":True})
