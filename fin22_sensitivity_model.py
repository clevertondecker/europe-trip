"""FIN22 documentary sensitivity; never a scenario adoption or ranking."""
from datetime import date

from rec08_economic_comparison_model import comparison_basket
from stay_financial_projection import housing_planning_summary

BASE_IDS = ("colmar", "selestat", "strasbourg", "mulhouse", "metz",
            "saverne", "saint_louis", "benfeld", "brumath", "rouffach",
            "barr", "chatenois", "haguenau", "thionville", "belfort")


def housing_sensitivity(destination_ids, *, month, nights, research, evidence,
                        rec06, eur_fx, chf_fx):
    """One reproducible window; missing housing stays unknown."""
    from housing_finance_model import housing_finance_options
    basket = comparison_basket(destination_ids,
                               sensitivity_window=(date(2027, month, 1), nights))
    rows = housing_finance_options(basket, research, evidence, rec06)
    cities = {}
    for base in BASE_IDS:
        cities[base] = housing_planning_summary(base, basket, rows, evidence,
                                                eur_fx, chf_fx)
    return {"basket": basket, "cities": cities,
            "official_plan_modified": False, "applied_to_official_budget": False}
