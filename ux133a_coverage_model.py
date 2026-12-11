"""Read-only presentation scopes; canonical domain models own evidence semantics."""
from data24_coverage_model import coverage_counts
from data26a_housing_evidence_model import summarize_monthly_offers
from data24_audit_model import attraction_counts
from data24_d004_audit_model import living_counts
from ux132_research_coverage_model import (
    project_coverage_view, integral_coverage_state, reverse_evidence_state, return_reference,
)
from ux132c1_attraction_coverage_model import attraction_gaps, gap_count, GAP_OPTIONS
from ux132_coverage_shared import search_key


def select_ids(available, requested=None):
    """None means all; an empty explicit selection remains empty."""
    return [key for key in available if requested is None or key in requested]


def scope_rail(view, bases, destinations, *, all_destinations=False):
    base_rows = [r for r in view["bases"] if r["id"] in bases]
    dest_rows = [r for r in view["destinations"] if r["id"] in destinations]
    base_names = {r["id"]: r["name"] for r in base_rows}
    dest_names = {r["id"]: r["name"] for r in dest_rows}
    pairs = {key: pair for key, pair in view["pairs"].items()
             if key[0] in base_names and key[1] in dest_names}
    scoped = project_coverage_view(
        {"base_ids": list(base_names), "destination_ids": list(dest_names),
         "pairs": pairs, "reverse_pairs": view.get("reverse_pairs", view["pairs"]),
         "recovered_returns": view.get("recovered_returns", {}),
         "global": coverage_counts(p["cell"]["category"] for p in pairs.values())},
        base_names, dest_names)
    scoped["pairs"] = pairs
    scoped["reverse_pairs"] = view.get("reverse_pairs", view["pairs"])
    scoped["recovered_returns"] = view.get("recovered_returns", {})
    scoped["all_destinations"] = all_destinations
    return scoped


def fare_in_scope(row, bases, destinations, *, all_destinations=False, reverse=False):
    """The tariff inventory has its own endpoints, including research-only cities."""
    from rail_evidence_unified_model import canonical_place
    a, b = canonical_place(row["origin_id"]), canonical_place(row["destination_id"])
    if reverse:
        a, b = b, a
    return a in bases and (all_destinations or b in destinations)


def scope_attractions(view, destinations):
    selected = [r for r in view["destinations"] if r["id"] in destinations]
    return {"destinations": selected,
            "counts": attraction_counts([r["destination"] for r in selected],
                                        [a for r in selected for a in r["rows"]])}


def scope_living(view, bases):
    names = {k: v for k, v in view["base_names"].items() if k in bases}
    def subset(mapping):
        return {k: v for k, v in mapping.items() if k in names}
    audited = [r for r in view["rows"] if r["id"] in names]
    monthly = view["housing_monthly_offers"]
    qualified = subset(monthly["by_base"])
    records = subset(monthly["records_by_base"])
    market = view["housing_market_indicators"]
    indicators = subset(market["by_base"])
    quotes = view["housing_quotes"]
    quote_bases = subset(quotes["by_base"])
    candidates = view["housing_candidate_inventory"]
    candidate_bases = subset(candidates["by_base"])
    return {**view, "base_names": names, "rows": audited, "counts": living_counts(audited),
            "dining_coverage": [r for r in view["dining_coverage"] if r["id"] in names],
            "urban_pass_references": subset(view["urban_pass_references"]),
            "coworking_references": subset(view.get("coworking_references", {})),
            "housing_monthly_offers": summarize_monthly_offers(qualified, records, names),
            "housing_market_indicators": {**market, "by_base": indicators,
                "covered": len(indicators), "total": len(names),
                "missing_base_ids": sorted(set(names) - set(indicators))},
            "housing_quotes": {**quotes, "by_base": quote_bases,
                "documented": sum(r["documented"] for r in quote_bases.values())},
            "housing_candidate_inventory": {**candidates, "by_base": candidate_bases,
                "documentary_candidates": sum(len(r) for r in candidate_bases.values())}}


def base_rows(view):
    audited = {r["id"]: r for r in view["rows"]}
    dining = {r["id"]: r for r in view["dining_coverage"]}
    monthly = view["housing_monthly_offers"]
    result = []
    for ident, name in sorted(view["base_names"].items(), key=lambda p: (search_key(p[1]), p[0])):
        row = audited.get(ident)
        refs = monthly["records_by_base"].get(ident, [])
        qualified = sum(g["count"] for g in monthly["by_base"].get(ident, []))
        quote = view["housing_quotes"]["by_base"].get(ident, {})
        w = row["remote_work"] if row else None
        d = row["daily_life"] if row else None
        internet = ("Não auditado" if w is None else "Confirmada" if w["residential_internet_2027"] is True
                    else "Evidência negativa" if w["residential_internet_2027"] is False else "Não confirmada")
        result.append({"id": ident, "name": name, "audited": row is not None,
                       "qualified": qualified, "preliminary": len(refs) - qualified,
                       "documented": len(refs), "quotes": quote.get("documented", 0),
                       "complete_quotes": quote.get("complete_documentation", 0),
                       "food": dining.get(ident, {}).get("status", "Sem referência"),
                       "food_usable": dining.get(ident, {}).get("usable", False),
                       "internet": internet,
                       "coworking": ("Referência documental" if ident in view.get("coworking_references", {})
                                     and view["coworking_references"][ident].get("price_basis") == "per_person_month_excluding_vat" else
                                     "Não auditado" if w is None else
                                     "Referência" if w["coworking"] or w.get("pack_reference") else "Pendente"),
                       "climate": "Não auditado" if d is None else
                                  "Normais históricas" if (d["climate"] or {}).get("months_9_10_11") is not None else "Pendente"})
    return result


_GAP_LABELS = {value: label for label, value in GAP_OPTIONS.items()}


def quote_window_summary(quote, window):
    """Documentation for the exact canonical stay; never independent verification."""
    groups = [g for g in quote.get("groups", [])
              if (g["checkin"], g["checkout"]) == (window["checkin"], window["checkout"])]
    return {"documented": sum(g["documented"] for g in groups),
            "complete": max((g["complete_documentation"] for g in groups), default=0)}


def rail_pending_state(cell):
    state = integral_coverage_state(cell)
    if state == "inconclusive":
        return "A confirmar"
    if state == "gap":
        return "Sem tempo ferroviário"
    return None


def living_summary(view, window):
    m = view["housing_monthly_offers"]
    quotes = view["housing_quotes"]["by_base"]
    exact = [quote_window_summary(q, window) for q in quotes.values()]
    return {"bases": m["total"], "monthly_documented": m["covered"],
            "monthly_qualified": m["qualified_covered"], "monthly_comparable": m["with_three_same_scope"],
            "market": view["housing_market_indicators"]["covered"],
            "dining": sum(r["usable"] for r in view["dining_coverage"]),
            "quoted": sum(q["documented"] > 0 for q in exact),
            "three_complete": sum(q["complete"] >= 3 for q in exact)}


def pending_rows(living=None, rail=None, attractions=None, *, window=None):
    """Only actual model gaps; relevance outside D-004 is left unclassified."""
    from rec08_economic_comparison_model import housing_window
    window = housing_window() if window is None else window
    result = []
    def add(domain, ident, name, information, state, relevance, evidence="", action="", source=None, detail_id=None, topic=None):
        result.append({"domain": domain, "id": ident, "name": name, "information": information,
                       "state": state, "relevance": relevance, "evidence": evidence,
                       "action": action or information, "source": source, "detail_id": detail_id,
                       "topic": topic or domain})
    if living is not None:
        audits = {r["id"]: r for r in living["rows"]}
        month = living["housing_monthly_offers"]
        for row in base_rows(living):
            ident, name = row["id"], row["name"]
            refs = month["records_by_base"].get(ident, [])
            q = living["housing_quotes"]["by_base"].get(ident, {})
            exact = quote_window_summary(q, window)
            if not row["qualified"]:
                add("Cidades-base", ident, name, "Hospedagem mensal qualificada",
                    "A confirmar" if refs else "Sem registro", "Não classificada",
                    f'{row["documented"]} anúncios documentados', "Confirmar unidade, ocupação e duração",
                    refs[0]["source_url"] if refs else None, topic="Hospedagem")
            if not row["audited"]:
                add("Cidades-base", ident, name, "Auditoria histórica de vida cotidiana e trabalho",
                    "Não auditado", "Não classificada", "Fora do recorte histórico",
                    "Consultar referências atuais; ampliar auditoria se necessário", topic="Trabalho remoto")
                if exact["complete"] < 3:
                    add("Cidades-base", ident, name, "Cotações comparáveis na janela da viagem",
                        "A confirmar", "Não classificada", f'{exact["documented"]} na janela; {exact["complete"]} no maior grupo completo', topic="Hospedagem")
                else:
                    add("Cidades-base", ident, name, "Confirmar cotações documentadas",
                        "A confirmar", "Não classificada", f'{exact["complete"]} completas no mesmo grupo; confirmação independente não demonstrada',
                        "Reconfirmar disponibilidade e condições", topic="Hospedagem")
            if not row["food_usable"]:
                add("Cidades-base", ident, name, "Referência mínima de alimentação",
                    "A confirmar", "Não classificada", row["food"], topic="Alimentação e custos")
            if ident in audits:
                audit = audits[ident]
                for key, relevance in (("decision_blockers", "Para decidir"), ("complementary", "Complementar")):
                    for gap in audit["research_gaps"][key]:
                        # D-004 classification remains historical; current exact-window
                        # documentation resolves the documentary task, not independent verification.
                        if "cotações" in gap:
                            if exact["complete"] >= 3:
                                add("Cidades-base", ident, name, "Confirmar cotações documentadas",
                                    "A confirmar", relevance,
                                    f'{exact["complete"]} completas no mesmo grupo; confirmação independente não demonstrada',
                                    "Reconfirmar disponibilidade e condições", topic="Hospedagem")
                            else:
                                add("Cidades-base", ident, name, "Cotações comparáveis nas datas da viagem",
                                    "A confirmar", relevance,
                                    f'{exact["documented"]} na janela; maior grupo completo: {exact["complete"]}',
                                    "Conferir janela, moeda e condições", topic="Hospedagem")
                        elif gap == "internet no imóvel":
                            add("Cidades-base", ident, name, gap, row["internet"], relevance,
                                "Auditoria histórica", "Confirmar internet no imóvel", topic="Trabalho remoto")
                        else:
                            topics = {"ampliar amostra histórica de moradia": "Hospedagem",
                                      "alternativa de coworking para expediente completo": "Trabalho remoto",
                                      "pesquisar coworking e condições de acesso": "Trabalho remoto",
                                      "confirmar acesso de coworking no expediente": "Trabalho remoto",
                                      "cesta local comparável": "Alimentação e custos",
                                      "tarifa e condições do transporte urbano": "Alimentação e custos",
                                      "validar passe urbano para 2027": "Alimentação e custos",
                                      "restaurante para dois": "Alimentação e custos",
                                      "normais climáticas": "Clima"}
                            if gap == "restaurante para dois" and row["food_usable"]:
                                continue
                            add("Cidades-base", ident, name, gap, "A confirmar", relevance,
                                "Classificação da auditoria histórica", gap, topic=topics.get(gap, "Auditoria histórica"))
    if rail is not None:
        names_b = {r["id"]: r["name"] for r in rail["bases"]}
        names_d = {r["id"]: r["name"] for r in rail["destinations"]}
        for (base, dest), pair in rail["pairs"].items():
            cell = pair["cell"]
            state = rail_pending_state(cell)
            if state is not None:
                add("Transporte", base, names_b[base] + " → " + names_d[dest],
                    "Referência utilizável de ida", state, "Não classificada", cell.get("label", ""),
                    "Pesquisar ou conferir opção integral; sem tempo ferroviário não significa ausência de transporte",
                    cell.get("source_url"), detail_id=dest, topic="Conexões")
            reverse_state = reverse_evidence_state(rail.get("reverse_pairs", rail["pairs"]),
                                                   base, dest, cell, rail.get("recovered_returns"))
            if reverse_state in ("gap", "inconclusive", "not_assessed"):
                ref = return_reference(rail, base, dest) or {}
                source = (ref.get("rail") or {}).get("source_url") if ref.get("matrix") else ref.get("source_url")
                add("Transporte", base, names_d[dest] + " → " + names_b[base],
                    "Referência utilizável de retorno",
                    "A confirmar" if reverse_state == "inconclusive" else "Sem tempo ferroviário",
                    "Não classificada", "Sentido inverso " + {"gap": "sem referência qualificada",
                        "inconclusive": "inconclusivo", "not_assessed": "não avaliado"}[reverse_state],
                    "Pesquisar retorno independente; não inverter a duração de ida",
                    source, detail_id=dest, topic="Conexões")
    if attractions is not None:
        for dest in attractions["destinations"]:
            for key in ("catalog", "context_photo"):
                if gap_count(dest, key):
                    add("Atrações", dest["id"], dest["name"], _GAP_LABELS[key], "Sem registro",
                        "Não classificada", source=dest["destination"].get("source_url"))
            for attr in dest["rows"]:
                for key in attraction_gaps(attr):
                    add("Atrações", dest["id"], dest["name"] + " · " + attr["name"],
                        _GAP_LABELS[key], "Desconhecido" if key == "ticket_unknown" else "Sem registro",
                        "Não classificada", source=attr.get("source_url"), detail_id=attr["id"])
    order = {"Para decidir": 0, "Complementar": 1, "Não classificada": 2}
    return sorted(result, key=lambda r: (order[r["relevance"]], r["domain"], search_key(r["name"]), r["information"]))
