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



# Labels and counts are a display of REC07's exclusive buckets, not a score.
LOGISTICS_BANDS = (
    ("up_to_60", "Até 1h"),
    ("61_to_120", "Mais de 1h até 2h"),
    ("121_to_180", "Mais de 2h até 3h"),
    ("over_180", "Mais de 3h"),
    ("local", "Na própria cidade"),
    ("nonrail", "Outros modos"),
    ("inconclusive", "Modalidade a confirmar"),
    ("unknown", "Sem referência"),
)


def logistics_card_facts(candidate, names, cities, *, candidates=None, priorities=None, selected=()):
    """UX135: practical, bounded observations from REC07; no city classification.

    The selected peer set is an editorial filter only. Without a selected peer,
    show facts about this city's destinations, never arbitrary comparisons.
    """
    v = candidate.get("logistics")
    if v is None:
        return None
    from base_recommendation_model import comparison_examples, comparison_routes
    from comparison_destinations_model import ORDER
    from rail_reference_projection_model import format_minutes

    candidates = candidates or {}
    priorities = priorities or {}
    q = candidate.get("qualification")
    # REC10 main cards display only usable rail times and segregate other
    # modes/critical caveats. REC07's original bands remain for details.
    bands = q["practical_bands"] if q else v["bands"]
    labels = LOGISTICS_BANDS
    if q:
        labels = tuple((k, "Outros modos integrais" if k == "nonrail" else label)
                       for k,label in LOGISTICS_BANDS)
        labels += (("disputed", "Referências disputadas"), ("partial", "Conexão parcial"))
    scope = v["scope_count"]
    counts = {key: len(bands[key]) for key, _ in labels}
    rail = sum(counts[k] for k, _ in LOGISTICS_BANDS[:4])
    near = counts["up_to_60"]
    long = counts["121_to_180"] + counts["over_180"]
    gaps = counts["unknown"] + counts["inconclusive"] + counts.get("disputed",0) + counts.get("partial",0)

    def name(d):
        return names.get(d, d)

    def ordered(ids):
        return sorted(ids, key=lambda d: (ORDER.get(priorities.get(d), 99), name(d), d))

    def examples(ids):
        return ", ".join(name(d) for d in ordered(ids)[:2])

    if scope and gaps == scope:
        heading = "Ainda faltam referências de transporte"
    elif rail and long * 2 > rail:
        heading = "Deslocamentos longos nos trajetos pesquisados"
    elif rail and near * 2 > rail:
        heading = "Trajetos de ida frequentemente curtos na pesquisa"
    elif counts["local"] and not rail:
        heading = "Destino local identificado"
    elif not rail:
        heading = "Conexões ainda a investigar"
    else:
        heading = "Tempos de ida variados"
    # Never extrapolate a sparse sample to the entire wishlist.
    if gaps:
        summary = f"{gaps} de {scope} destinos ainda precisam de evidências de transporte."
    elif scope:
        summary = "Há referências iniciais para todos os destinos; a viabilidade ainda não foi confirmada."
    else:
        summary = "Nenhum destino neste escopo."

    # Only actual selected peers; no fallback to an unrelated city. Choose
    # representative pairs with REC07's existing editorial helper.
    peers = set(selected) - {candidate["base_id"]}
    def usable_pair(p):
        if not q:
            return True
        other_q = candidates.get(p["peer_id"], {}).get("qualification")
        route_ids = set(p["destination_ids"])
        return (other_q is not None and route_ids <= set(q["rail_ids"])
                and route_ids <= set(other_q["rail_ids"]))

    pairs = {p["peer_id"]: p for p in v["pairs"] if p["peer_id"] in peers and usable_pair(p)}
    selected_examples = comparison_examples(list(pairs.values()), selected)

    def comparison_fact(outcome):
        for peer in selected_examples:
            p = pairs[peer]
            if p["outcome"] != outcome or peer not in candidates:
                continue
            size = len(p["destination_ids"])
            wins, losses, ties = p["wins"], p["losses"], p["ties"]
            other = cities.get(peer, {}).get("name", peer)
            if size and outcome == "win" and wins == size:
                return f"Idas mais curtas que {other} nos {size} trajetos em comum."
            if size and outcome == "loss" and losses == size:
                return f"{other} tem idas mais curtas nos {size} trajetos em comum."
            if size and outcome == "tie" and ties == size:
                return f"Mesmos tempos de ida que {other} nos {size} trajetos em comum."
            if not all(d in priorities for d in p["destination_ids"]):
                continue
            routes = comparison_routes(candidate, candidates[peer], p, priorities)
            matching = [x for x in routes if
                        ("win" if x["minutes"] < x["peer_minutes"] else
                         "loss" if x["minutes"] > x["peer_minutes"] else "tie") == outcome]
            if not matching:
                continue
            x = min(matching, key=lambda x: (
                ORDER.get(x["priority"], 99),
                -abs(x["minutes"] - x["peer_minutes"]), x["destination_id"]))
            # A mixed pair is a concrete example, never a general victory.
            return (f'{name(x["destination_id"])}: {format_minutes(x["minutes"])} '
                    f'de ida, contra {format_minutes(x["peer_minutes"])} desde {other}.')
        return None

    if bands["local"]:
        advantage = "Na própria cidade: " + examples(bands["local"]) + ". Acesso urbano a verificar."
    else:
        advantage = comparison_fact("win") or comparison_fact("tie")
        if not advantage and near:
            advantage = "Idas de até 1h para " + examples(bands["up_to_60"]) + "."
        if not advantage and q:
            other_near = set(q["short_ids"]) & set(q["integral_other_minutes"])
            if other_near:
                advantage = "Opções integrais por outros modos de até 2h para " + examples(other_near) + ". Condições a verificar."
        elif not advantage and bands["nonrail"]:
            advantage = "Outras conexões identificadas para " + examples(bands["nonrail"]) + "."

    pending = q["must_pending_ids"] if q else v["must_visit_pending"]
    if pending:
        limitation = "Imperdíveis com transporte a investigar: " + examples(pending) + "."
    elif q and q["must_long_ids"]:
        limitation = "Imperdíveis distantes: " + examples(q["must_long_ids"]) + ". Pernoite a avaliar; retorno não confirmado."
    elif q and q["long_ids"]:
        limitation = "Deslocamentos acima de 3h: " + examples(q["long_ids"]) + ". Pernoite a avaliar; retorno não confirmado."
    else:
        limitation = comparison_fact("loss")
        if not limitation and (bands["over_180"] or bands["121_to_180"]):
            far = ordered(bands["over_180"] + bands["121_to_180"])[0]
            minutes = candidate["evidence"].get(far, {}).get("display_min")
            if minutes is not None:
                limitation = f"{name(far)}: {format_minutes(minutes)} de ida; retorno não confirmado."
        if not limitation and gaps:
            missing = bands["unknown"] + bands["inconclusive"] + bands.get("disputed",[]) + bands.get("partial",[])
            limitation = "Faltam referências utilizáveis para " + examples(missing) + "."

    return {"heading": heading, "summary": summary, "scope_count": scope,
            "bands": [{"key": key, "label": label, "count": counts[key]}
                      for key, label in labels],
            "rail_count": rail, "local_count": counts["local"],
            "nonrail_count": counts["nonrail"], "gap_count": gaps,
            "advantage": advantage, "limitation": limitation}
