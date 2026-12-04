"""Read-only scenario impact preview for supported route matrices.

Never reassigns TripPlan; unavailable fares and rentals remain pending, not zero.
"""
from __future__ import annotations
from copy import deepcopy
from base_scenario_model import base_options,choose_exploratory_base,base_country
from official_budget_model import planned_outing_costs, local_budget_pending, country_budget_notice
from advisor_finance import advisor_projection

from trip_plan_model import BASES

# Partial projections work without complete historical fares.
SUPPORTED_ROUTE_BASES=frozenset(BASES)


def scenario_impact(plan:dict,trip_data:dict,finance_live:bool,base_id:str,
                    eurfx:float=6.3,chffx:float=7.1,
                    french_days:int|None=None)->dict:
    choose_exploratory_base(base_id,base_options(include_candidates=True))
    if base_id not in SUPPORTED_ROUTE_BASES:
        return {"city_id":base_id,"ready":False,"total_brl":None,
                "known_tickets_brl":None,"missing":[
                    "Tarifas e tempos para a cidade-base selecionada não integram "
                    "a matriz completa de atrações",
                    "Hospedagem mobiliada de 2027 não cotada"],
                "reason":"Apenas pesquisa exploratória disponível"}
    country=base_country(base_id)
    preview=deepcopy(plan)
    preview["base_city"]=base_id
    if french_days is not None:
        if type(french_days) is not int or not 40<=french_days<=80:
            raise ValueError("Duração exploratória deve ser de 40 a 80 dias")
        preview["total_days"]=preview["italy_days"]+french_days
    costs=planned_outing_costs(preview)
    finance=advisor_projection(trip_data,finance_live,preview,costs,
                               eurfx,chffx,use_city_rent=True)
    return {
        "city_id":base_id,"ready":False, # no eligible 2027 furnished rental quote
        "total_brl":finance["result"]["total"],
        "known_tickets_brl":finance["known_billets_brl"] if costs.get("available", True) else None,
        "outings_available":costs.get("available", True),
        "destination_ids":tuple(costs.get("destination_ids", ())),
        "missing":list(costs.get("missing",[]))+
                  ["Hospedagem de 2027 não cotada"],
        "rent_eur_month_reference_2026":finance["rent_eur_month"],
        "city_rent_mode":finance["city_rent_mode"],
        "base_country":country,
        "budget_reference_country":"França",
        "country_budget_gap":country!="França",
        "local_budget_pending":local_budget_pending(country),
        "country_budget_notice":country_budget_notice(country),
        "reason":"Projeção histórica e parcial, não cotação de 2027",
    }
