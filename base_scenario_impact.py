"""Read-only scenario impact preview for supported route matrices.

Never reassigns TripPlan; unavailable fares and rentals remain pending, not zero.
"""
from __future__ import annotations
from copy import deepcopy
from base_scenario_model import base_options,choose_exploratory_base
from attractions_model import load_attractions,load_base_routes,package_cost,VALID_BASES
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
    preview=deepcopy(plan)
    preview["base_city"]=base_id
    if french_days is not None:
        if type(french_days) is not int or not 40<=french_days<=80:
            raise ValueError("Duração exploratória deve ser de 40 a 80 dias")
        preview["total_days"]=preview["italy_days"]+french_days
    ids=[key for picks in preview["packages"].values() for key in picks]
    catalog=load_attractions()
    # Preserve legacy projection scope; the new base includes all selected
    # France-stage visits, including undated choices with no attractions.
    if base_id not in VALID_BASES:
        from itinerary_flow_model import selected_rows, FRANCE_STAGE
        rows=[row for row in selected_rows(preview,catalog) if row["stage"]==FRANCE_STAGE]
        ids=[item for row in rows for item in row["attractions"]]
        costs=package_cost(catalog,load_base_routes(),base_id,ids,
                           planned_destination_ids=[row["id"] for row in rows])
    else:
        costs=package_cost(catalog,load_base_routes(),base_id,ids)
    finance=advisor_projection(trip_data,finance_live,preview,costs,
                               eurfx,chffx,use_city_rent=True)
    return {
        "city_id":base_id,"ready":False, # no eligible 2027 furnished rental quote
        "total_brl":finance["result"]["total"],
        "known_tickets_brl":finance["known_billets_brl"],
        "missing":list(costs.get("missing",[]))+
                  ["Hospedagem de 2027 não cotada"],
        "rent_eur_month_reference_2026":finance["rent_eur_month"],
        "reason":"Projeção histórica e parcial, não cotação de 2027",
    }
