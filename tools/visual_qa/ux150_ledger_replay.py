"""Compare ledger fields from two checkouts, using only existing synthetic fixtures."""
import argparse
import json
import os
from pathlib import Path
import sys
from copy import deepcopy


def financial_fields(report):
    keys=("available","projection_mode","partial_total_brl","reserve_brl","deposit_brl",
          "pending","stay_estimate_coverage","outing_estimate_coverage","italy_estimate_coverage",
          "conditional_range_brl","partial_difference_to_target_brl","range_difference_to_target_brl",
          "private_quote_status","housing_conditions_pending","italy_decision_origin")
    return {**{k:report.get(k) for k in keys},
            "rows":[{k:r.get(k) for k in ("key","amount_brl","coverage","decision_origin","evidence_kind","origin")}
                    for r in report.get("rows",())]}


def replay():
    from data_model import load_data,get_scenario
    from trip_plan_model import new_plan
    from tests.test_fin08_reserve_replay import fixture
    from tests.test_fin12a_quote_consumers import Fin12QuoteConsumerTests
    from financial_adoption_model import decisions
    from official_budget_model import official_budget_for_plan
    from route_budget_model import (grounded_itinerary_projection,current_itinerary_projection,
                                    simulation_evidence_inputs,route_budget_projection)
    from financial_dashboard_model import planning_reserve_summary
    from rec08_economic_comparison_model import housing_window
    from unified_budget import scenario_total,resolve_french_budget
    from budget_composition_model import compose_budget,simulation_origins
    from financial_quote_handoff import housing_snapshot
    data=load_data()
    result={}
    for scenario_id in ("60k","70k"):
        for days in (65,70):
            plan={**fixture(),"budget_scenario":scenario_id,"total_days":days}
            before=deepcopy(plan)
            current=grounded_itinerary_projection(data,False,plan)
            legacy=current_itinerary_projection(data,False,plan)
            assert current["available"] and legacy["available"]
            with_target=grounded_itinerary_projection(data,False,plan,target=80000)
            assert current["partial_total_brl"]==with_target["partial_total_brl"]
            assert current["rows"]==with_target["rows"]
            assert plan==before
            official=official_budget_for_plan(data,False,plan)
            envelope=planning_reserve_summary(current,plan)
            snapshot=housing_snapshot(current)
            assert snapshot is not None and envelope is not None
            scenario=get_scenario(data,scenario_id)
            budget=resolve_french_budget(scenario,False)
            window=housing_window(plan)
            inputs=dict(french_days=days-plan["italy_days"],lodging_nights=window["nights"],
                        outings_weekly=0,outing_couple_eur=0,fx_brl_per_eur=6.3,
                        use_budget_dining=True,compare_historical_cap=False,
                        rent_override_eur_month=1200,local_transport_delta_brl=100)
            evidence=simulation_evidence_inputs(plan,inputs,eur_fx=6.3,chf_fx=7.1)
            calculated=scenario_total(scenario,budget,**inputs,**evidence)
            origins=simulation_origins(budget,calculated,fx=6.3,chf_fx=7.1,window=window,
                                       quoted_rent=1200,transit_delta=100)
            composed=compose_budget(scenario,budget,calculated,custom=True,origins=origins,
                                    country="França",italy_days=plan["italy_days"],window=window)
            alternative=route_budget_projection(plan,calculated,composition=composed,use_researched_outings=True)
            assert alternative["available"]
            result[f"{scenario_id}-{days}"]={
                "current":financial_fields(current),"legacy":financial_fields(legacy),
                "target":financial_fields(with_target),"alternative":financial_fields(alternative),
                "official":{k:official[k] for k in ("total","cap","margin","reference_days","planned_days")},
                "housing":{k:snapshot.get(k) for k in ("rent","fees","utilities","gross_brl","covered","net_brl","deposit_brl","coverage")},
                "envelope":{k:envelope.get(k) for k in ("ledger_total_brl","likely_brl","conservative_brl","recommended_brl","deposit_brl","cash_with_known_deposit_brl","complete")},
                "composition":{k:composed.get(k) for k in ("total_brl","expense_brl","reserve_brl","deposit_brl","composition_reconciled","unexplained_brl")}}
    # Reuse the established bound private quote fixture. No private store is accessed.
    # Pin only the synthetic quote IDs/revisions; retain exact status keys
    # and all monetary fields in the comparison.
    from itertools import count
    from unittest.mock import patch
    from uuid import UUID
    identifiers=count(1)
    case=Fin12QuoteConsumerTests()
    with patch("quote_research_model.uuid4",side_effect=lambda: UUID(int=next(identifiers),version=4)):
        case.setUp()
    records=decisions(case.state,case.plan)
    for name,collection in (("adopted",case.collection),("unavailable",None)):
        report=grounded_itinerary_projection(data,False,case.plan,adoptions=records,
                                              private_quote_collection=collection)
        assert report["available"]
        result["quote-"+name]=financial_fields(report)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    repo=args.repo.resolve()
    sys.path.insert(0,str(repo))
    os.chdir(repo)
    output=replay()
    args.output.write_text(json.dumps(output,ensure_ascii=False,indent=2,sort_keys=True,default=str)+"\n",encoding="utf-8")
    print("UX150 ledger cases:",", ".join(output))
