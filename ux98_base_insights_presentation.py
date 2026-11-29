"""Evidence-only pros and cautions for a REC02 candidate.

Presentation projection: never ranks cities, infers cost or mutates data.
Each message has a provenance code from the existing REC02 projection.
"""
from __future__ import annotations

from collections.abc import Mapping

DOCUMENTED = {
    "imperdiveis_identificados": "Há referências ou identificação local para todos os destinos imperdíveis.",
    "comparacao_condicional_disponivel": "Existem trajetos em comum que podem ser comparados, com ressalvas.",
}
ADVANTAGES = {
    "menor_minimo_ponderado_no_mesmo_escopo_completo": (
        "Tempos mínimos de ida menores entre bases com o mesmo escopo documentado."
    ),
    "menor_minimo_ponderado_no_mesmo_subconjunto": (
        "Tempos mínimos de ida menores apenas no subconjunto comparável."
    ),
}
CAUTIONS = {
    "imperdiveis_com_evidencia_pendente": "Faltam mínimos ferroviários para alguns imperdíveis; outros modos podem ter referências.",
    "acesso_local_a_verificar": "O acesso local e a última milha ainda precisam ser verificados.",
    "destinos_com_tempo_pendente": "Existem destinos sem mínimo ferroviário pesquisado.",
    "sem_tempo_ou_identificacao_local": "Ainda não há tempos ou acessos locais pesquisados.",
    "alternativa_individual_sem_grupo_completo": "Não há grupo equivalente para uma comparação completa.",
}
RETURN_CAUTION = ("Horários, retorno e custos de 2027 ainda não estão confirmados.")


def project_base_insights(candidate: Mapping) -> dict:
    """Return stable evidence-backed display items without extrapolating."""
    reasons = set(candidate.get("reasons") or [])
    must_visit=candidate.get("must_visit") or {}
    has_must_visit=bool(must_visit.get("known") or must_visit.get("local") or
                        must_visit.get("missing"))
    documented = [
        {"code": code, "text": label}
        for code, label in DOCUMENTED.items()
        if code in reasons and (code!="imperdiveis_identificados" or has_must_visit)
    ]
    advantages = [
        {"code": code, "text": label}
        for code, label in ADVANTAGES.items() if code in reasons
    ]
    if must_visit.get("local"):
        advantages.append({"code":"imperdivel_local",
                           "text":"Destino imperdível na própria cidade; dispensa viagem entre cidades, acesso local a verificar."})
    cautions = [
        {"code": code, "text": label}
        for code, label in CAUTIONS.items() if code in reasons
    ]
    if candidate.get("missing_destination_ids") and "destinos_com_tempo_pendente" not in reasons:
        cautions.append({"code": "missing_destination_ids",
                         "text": "Existem destinos sem tempo de deslocamento pesquisado."})
    if candidate.get("local_destination_ids") and "acesso_local_a_verificar" not in reasons:
        cautions.append({"code": "local_destination_ids",
                         "text": "Acesso urbano e última milha precisam ser verificados."})
    cautions.append({"code": "rec02_limitations", "text": RETURN_CAUTION})
    neutral=([{"code": "no_proven_advantage",
               "text": "Ainda não há evidências suficientes para destacar esta cidade."}]
             if not advantages and not documented else [])
    return {"base_id": candidate["base_id"], "advantages": advantages,
            "documented": documented, "neutral": neutral, "cautions": cautions}



def logistics_card_facts(candidate, names, cities, *, candidates=None, priorities=None, selected=()):
    """Compact, read-only examples; detailed pairs remain on demand."""
    v = candidate.get("logistics")
    if v is None:
        return None
    from rail_reference_projection_model import format_minutes
    from base_recommendation_model import comparison_examples, comparison_routes
    from comparison_destinations_model import ORDER
    candidates = candidates or {}
    priorities = priorities or {}
    def name(d):
        return names.get(d,d)
    def city(b):
        return cities.get(b,{}).get("name",b)
    def brief(ids):
        return ", ".join(map(name,ids[:3])) + (f" e mais {len(ids)-3}" if len(ids)>3 else "")
    heading = {"demonstrated":"Menor mínimo ponderado no grupo completo",
               "partial":"Comparações parciais · sem vencedor geral",
               "investigate":"Alternativa para investigar · sem vantagem ampla demonstrada",
               "other":"Sem vantagem diferenciadora demonstrada"}[v["category"]]
    if v["complete_tied_peer_ids"]:
        heading = "Empate no menor mínimo ponderado do grupo completo"
    elif v["category"] == "partial" and not any(
            p["kind"] == "conditional" and p["outcome"] == "win" for p in v["pairs"]):
        heading = "Empate parcial · sem vencedor geral"
    bands = v["bands"]
    lines = [f'{len(bands["up_to_60"])} até 1h · {len(bands["61_to_120"])} de 1–2h · '
             f'{len(bands["121_to_180"])} de 2–3h · {len(bands["over_180"])} acima de 3h '
             f'· {len(bands["local"])} locais ({v["scope_count"]} destinos; mínimos de ida).']
    if v["complete_tied_peer_ids"]:
        lines.append("Empata com "+", ".join(map(city,v["complete_tied_peer_ids"][:2]))
                     + (f' e mais {len(v["complete_tied_peer_ids"])-2}' if len(v["complete_tied_peer_ids"])>2 else "")+".")
    if bands["local"]:
        lines.append("Na própria cidade: "+brief(bands["local"])+"; acesso urbano a verificar.")
    pairs = {p["peer_id"]:p for p in v["pairs"]}
    examples = comparison_examples(v["pairs"], selected)
    for peer in examples:
        p = pairs[peer]
        verb = {"win":"Menor mínimo ponderado", "tie":"Empate ponderado", "loss":"Maior mínimo ponderado"}[p["outcome"]]
        line = (f'{verb} ante {city(peer)}: {p["wins"]} menores, {p["ties"]} iguais, '
                f'{p["losses"]} maiores em {len(p["destination_ids"])} trajetos; '
                f'{len(p["omitted_destination_ids"])} fora do recorte'
                + (f' ({len(p["must_visit_omitted"])} imperdíveis)' if p["must_visit_omitted"] else "")+".")
        if peer in candidates and all(d in priorities for d in p["destination_ids"]):
            routes = comparison_routes(candidate,candidates[peer],p,priorities)
            matching = [x for x in routes if
                        ("win" if x["minutes"]<x["peer_minutes"] else
                         "loss" if x["minutes"]>x["peer_minutes"] else "tie")==p["outcome"]]
            if matching:
                x = min(matching,key=lambda x:(ORDER.get(x["priority"],99),
                        -abs(x["minutes"]-x["peer_minutes"]),x["destination_id"]))
                line += f' Ex.: {name(x["destination_id"])} {format_minutes(x["minutes"])} vs {format_minutes(x["peer_minutes"])}.'
        lines.append(line)
    if not examples:
        lines.append("Sem trajetos em comum suficientes para comparação.")
    if v["must_visit_pending"]:
        lines.append("Imperdíveis sem referência integral: "+brief(v["must_visit_pending"])+".")
    gaps = len(bands["unknown"])+len(bands["inconclusive"])
    lines.append(f'{len(bands["nonrail"])} outros modos · {gaps} sem referência integral comparável. '
                 'Retorno e 2027 não confirmados.')
    return {"heading":heading,"lines":lines}
