"""REC04 read-only capabilities from the existing research/plan contracts.

An explorative scenario is NOT a city-specific budget quote. Capability flags
never imply that 2027 housing, last mile, or return trains are verified.
"""
from __future__ import annotations

from base_scenario_model import base_options
from base_research_expanded_model import load_research
from trip_plan_model import BASES
from base_scenario_impact import SUPPORTED_ROUTE_BASES
from attractions_model import VALID_BASES


def candidate_capabilities(*, options=None, research=None, include_base04b_research=False):
    choices=base_options(include_candidates=True) if options is None else options
    study=load_research(include_candidates=True) if research is None else research
    ids={city["id"] for city in study["cities"]}
    result={}
    for row in choices:
        city=row["id"]
        if city in result:
            raise ValueError("Cidade duplicada nas opções exploratórias")
        supported=city in BASES
        detailed=city in SUPPORTED_ROUTE_BASES
        profile=city in ids
        result[city]={
            "id":city, "name":row["name"], "country":row["country"],
            "researchable":True,
            "recommendable":profile,
            "has_profile":profile,
            "comparable":profile,  # Matrix eligibility, NOT verified like-for-like coverage
            "scenario_selectable":True,
            "detailed_budget_supported":detailed,
            "official_plan_supported":supported,
            "rental_quote_2027_available":False,
            "missing":(
                ["Cesta detalhada de passeios e tarifas por base não disponível"]
                if not detailed else
                ["Tarifas e conexões dos passeios podem estar incompletas"])+
                ["Aluguel mobiliado e caução para 2027 não cotados",
                 "Retorno ferroviário, frequência e última milha a confirmar"],
            "budget_note":(
                "Provisões gerais da referência francesa, não cotação local de 2027"
                if detailed and row["country"]!="França" else
                "Referência parcial do roteiro e provisões gerais, não cotação local de 2027"
                if detailed and city not in VALID_BASES else
                "Referência parcial do roteiro e custos históricos, não cotação local de 2027"
                if detailed else
                "Somente cenário hipotético com provisões gerais; custo local não pesquisado"),
        }
    if include_base04b_research:
        # Opt-in comparison only. Do not extend global scenario options or
        # infer adoption rights from the existence of a research profile.
        from base04b_research_comparison_model import CANDIDATES, research_catalog
        expanded=research_catalog(study)
        for row in expanded["cities"]:
            city=row["id"]
            if city not in CANDIDATES:
                continue
            if city in result or city in BASES or city in VALID_BASES or city in SUPPORTED_ROUTE_BASES:
                raise ValueError("BASE04B candidata com capacidade produtiva inesperada")
            result[city]={"id":city,"name":row["name"],"country":row["country"],
                "researchable":True,"recommendable":False,"has_profile":True,
                "comparable":True,"scenario_selectable":False,"detailed_budget_supported":False,
                "official_plan_supported":False,"rental_quote_2027_available":False,
                "research_only":True,
                "missing":["Qualificação logística e conectividade habitual a completar",
                           "Moradia, tarifas, última milha e condições de 2027 pendentes"],
                "budget_note":"Pesquisa logística apenas; sem simulação ou cotação financeira local."}
    return result


def capability_for(city_id, *, options=None, research=None, include_base04b_research=False):
    caps=candidate_capabilities(options=options,research=research,include_base04b_research=include_base04b_research)
    if not isinstance(city_id,str) or city_id not in caps:
        raise ValueError("Cidade não está no catálogo de pesquisa atual")
    return caps[city_id]
