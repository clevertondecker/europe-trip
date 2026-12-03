"""Read-only presentation scopes; canonical domain models own evidence semantics."""
from data24_coverage_model import coverage_counts
from data24_audit_model import attraction_counts
from data24_d004_audit_model import living_counts
from ux132_research_coverage_model import project_coverage_view
from ux132c1_attraction_coverage_model import attraction_gaps, gap_count, GAP_OPTIONS
from ux132_coverage_shared import search_key
from rec10_recommendation_policy import select_integral_option


def select_ids(available, requested=None):
    """None means all; an empty explicit selection remains empty."""
    return [key for key in available if requested is None or key in requested]


def scope_rail(view, bases, destinations):
    base_rows = [r for r in view["bases"] if r["id"] in bases]
    dest_rows = [r for r in view["destinations"] if r["id"] in destinations]
    base_names = {r["id"]: r["name"] for r in base_rows}
    dest_names = {r["id"]: r["name"] for r in dest_rows}
    pairs = {key: pair for key, pair in view["pairs"].items()
             if key[0] in base_names and key[1] in dest_names}
    scoped = project_coverage_view(
        {"base_ids": list(base_names), "destination_ids": list(dest_names),
         "pairs": pairs, "global": coverage_counts(p["cell"]["category"] for p in pairs.values())},
        base_names, dest_names)
    scoped["pairs"] = pairs
    return scoped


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
    # Count already-qualified groups, never re-evaluate listing evidence here.
    nq = sum(g["count"] for groups in qualified.values() for g in groups)
    nd = sum(len(items) for items in records.values())
    market = view["housing_market_indicators"]
    indicators = subset(market["by_base"])
    quotes = view["housing_quotes"]
    quote_bases = subset(quotes["by_base"])
    candidates = view["housing_candidate_inventory"]
    candidate_bases = subset(candidates["by_base"])
    return {**view, "base_names": names, "rows": audited, "counts": living_counts(audited),
            "dining_coverage": [r for r in view["dining_coverage"] if r["id"] in names],
            "urban_pass_references": subset(view["urban_pass_references"]),
            "housing_monthly_offers": {**monthly, "by_base": qualified, "records_by_base": records,
                "covered": len(records), "qualified_covered": len(qualified), "total": len(names),
                "documented": nd, "qualified": nq, "preliminary": nd - nq,
                "with_three_same_scope": sum(any(g["count"] >= 3 for g in groups)
                                             for groups in qualified.values()),
                "missing_qualified_base_ids": sorted(set(names) - set(qualified))},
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
                       "coworking": "Não auditado" if w is None else
                                    "Referência" if w["coworking"] or w.get("pack_reference") else "Pendente",
                       "climate": "Não auditado" if d is None else
                                  "Normais históricas" if (d["climate"] or {}).get("months_9_10_11") is not None else "Pendente"})
    return result


_GAP_LABELS = {value: label for label, value in GAP_OPTIONS.items()}


def pending_rows(living=None, rail=None, attractions=None):
    """Only actual model gaps; relevance outside D-004 is left unclassified."""
    result = []
    def add(domain, ident, name, information, state, relevance, evidence="", action="", source=None, detail_id=None):
        result.append({"domain": domain, "id": ident, "name": name, "information": information,
                       "state": state, "relevance": relevance, "evidence": evidence,
                       "action": action or information, "source": source, "detail_id": detail_id})
    if living is not None:
        audits = {r["id"]: r for r in living["rows"]}
        month = living["housing_monthly_offers"]
        for row in base_rows(living):
            ident, name = row["id"], row["name"]
            refs = month["records_by_base"].get(ident, [])
            if not row["qualified"]:
                add("Cidades-base", ident, name, "Hospedagem mensal qualificada",
                    "A confirmar" if refs else "Sem registro", "Não classificada",
                    f'{row["documented"]} anúncios documentados', "Confirmar unidade, ocupação e duração",
                    refs[0]["source_url"] if refs else None)
            if not row["audited"]:
                add("Cidades-base", ident, name, "Auditoria histórica de vida cotidiana e trabalho",
                    "Não auditado", "Não classificada", "Fora do recorte histórico",
                    "Consultar referências atuais; ampliar auditoria se necessário")
                if not row["complete_quotes"]:
                    add("Cidades-base", ident, name, "Cotação para as datas da viagem",
                        "A confirmar", "Não classificada", f'{row["quotes"]} cotações documentadas')
            if not row["food_usable"]:
                add("Cidades-base", ident, name, "Referência mínima de alimentação",
                    "A confirmar", "Não classificada", row["food"])
            if ident in audits:
                audit = audits[ident]
                for key, relevance in (("decision_blockers", "Para decidir"), ("complementary", "Complementar")):
                    for gap in audit["research_gaps"][key]:
                        # Historical D-004 is not a live quote evaluation.
                        if "cotações" in gap:
                            q = living["housing_quotes"]["by_base"].get(ident, {})
                            add("Cidades-base", ident, name, "Cotações comparáveis nas datas da viagem",
                                "A confirmar", relevance,
                                f'{q.get("documented", 0)} documentadas; maior grupo completo: '
                                f'{q.get("largest_comparable_documented_group", 0)}',
                                "Conferir a janela, moeda e condições; contador histórico não é comprovação")
                        else:
                            add("Cidades-base", ident, name, gap, "A confirmar", relevance,
                                "Classificação da auditoria histórica", gap)
    if rail is not None:
        names_b = {r["id"]: r["name"] for r in rail["bases"]}
        names_d = {r["id"]: r["name"] for r in rail["destinations"]}
        for (base, dest), pair in rail["pairs"].items():
            cell = pair["cell"]
            if cell["category"] == "local":
                continue
            status = cell.get("status")
            # A complete nonrail option is documented even without a train minimum.
            if cell["category"] == "no_time" and select_integral_option(cell) is not None:
                continue
            if cell["category"] == "no_time" or status in ("modality_inconclusive", "unreproduced_snapshot", "crosscheck_pending") or cell.get("contradiction_confirmed"):
                add("Transporte", base, names_b[base] + " → " + names_d[dest],
                    "Referência ferroviária de ida", "A confirmar" if status in ("modality_inconclusive", "unreproduced_snapshot", "crosscheck_pending") or cell.get("contradiction_confirmed") else "Sem tempo ferroviário",
                    "Não classificada", cell.get("label", ""),
                    "Pesquisar ou conferir opção integral; sem tempo ferroviário não significa ausência de transporte",
                    cell.get("source_url"), detail_id=dest)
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
