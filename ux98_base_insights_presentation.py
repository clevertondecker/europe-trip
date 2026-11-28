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



def logistics_card_facts(candidate, names, cities):
    """Compact concrete explanation of REC07's existing comparison projection."""
    v = candidate.get("logistics")
    if v is None:
        return None
    from rail_reference_projection_model import format_minutes
    def name(d):
        return names.get(d,d)
    headings = {"demonstrated":"Vantagem logística demonstrada no grupo equivalente",
                "partial":"Vantagem parcial · somente no subconjunto equivalente",
                "investigate":"Alternativa para investigar · sem vantagem ampla demonstrada",
                "other":"Sem vantagem diferenciadora demonstrada"}
    bands = v["bands"]
    lines = [f'{len(bands["up_to_60"])} até 1h · {len(bands["61_to_120"])} de 1–2h · '
             f'{len(bands["121_to_180"])} de 2–3h · {len(bands["over_180"])} acima de 3h '
             f'(mínimos de ida; {v["scope_count"]} destinos no escopo).']
    if bands["local"]:
        lines.append("Na própria cidade: "+", ".join(map(name,bands["local"]))+"; acesso urbano a verificar.")
    pairs = {p["peer_id"]:p for p in v["pairs"]}
    for peer in v["comparison_examples"]:
        p = pairs[peer]
        peer_name = cities.get(peer,{}).get("name",peer)
        # Keep the count of all compared routes, including losses and ties.
        lines.append(f'{peer_name}: {p["wins"]} menores, {p["ties"]} iguais, {p["losses"]} maiores '
                     f'em {len(p["destination_ids"])} trajetos de ida. '
                     f'{len(p["omitted_destination_ids"])} destinos fora do recorte.')
    if not v["pairs"]:
        lines.append("Sem trajetos em comum suficientes para comparação.")
    elif v["comparison_examples"]:
        p = pairs[v["comparison_examples"][0]]
        examples = sorted(p["routes"],key=lambda x:(x["priority"]!="must_visit",x["destination_id"]))
        x = examples[0]
        lines.append(f'Exemplo: {name(x["destination_id"])} — {format_minutes(x["minutes"])} '
                     f'contra {format_minutes(x["peer_minutes"])} a partir de '
                     f'{cities.get(p["peer_id"],{}).get("name",p["peer_id"])}.')
    if v["must_visit_pending"]:
        lines.append("Imperdíveis pendentes: "+", ".join(map(name,v["must_visit_pending"]))+".")
    lines.append(f'{len(bands["nonrail"])} outros modos · {len(bands["inconclusive"])} inconclusivos · '
                 f'{len(bands["unknown"])} sem referência integral. Retorno e 2027 não confirmados.')
    return {"heading":headings[v["category"]],"lines":lines}
