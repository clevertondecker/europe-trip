"""FIN05A: read-only presentation of the reconciled FIN04A ledger."""
from collections import defaultdict
from decimal import Decimal
from budget_composition_model import FLIGHT, PROVISION, MANUAL, HOUSING_ORIGINS
from money_units import money_delta

GROUPS = {
    "flight": "Passagens e deslocamentos aéreos",
    "italy": "Lua de mel na Itália",
    "housing": "Moradia principal",
    "food": "Alimentação",
    "transport": "Transporte urbano",
    "outings": "Passeios europeus",
    "other": "Instalação, seguro e demais despesas",
    "reserve": "Reserva de emergência",
    "reconciliation": "Ajustes de cálculo (não são despesas)",
}
KEY_GROUP = {
    "flight_adjustment": "flight", "rent": "housing", "housing_fees": "housing",
    "utilities": "housing", "groceries": "food", "dining": "food",
    "transport": "transport", "excursions": "outings", "reserve": "reserve",
    "covered_fees": "reconciliation", "source_gap": "reconciliation",
    "split_gap": "reconciliation", "projection_gap": "reconciliation",
}
ZERO = Decimal("0.00")


def _group(row, reference_days):
    key, label = row["key"], row["label"]
    if row.get("category") in GROUPS:
        return row["category"]
    if key in KEY_GROUP:
        return KEY_GROUP[key]
    if key.startswith("reference_"):
        if label == FLIGHT:
            return "flight"
        if label in (f"Itália (~{reference_days} dias)", "Itália (hipótese adotada)"):
            return "italy"
    return "other"


def _state(row, price_state):
    key, origin = row["key"], row["origin"]
    if key == "excursions":
        return {"empty": "Não selecionado", "unknown": "A pesquisar",
                "partial": "Pesquisado parcialmente"}.get(price_state, "A pesquisar")
    if row.get("coverage")=="not_applicable":
        return "Não aplicável"
    if row["amount_brl"] is None:
        return "A pesquisar"
    if key == "italy_contingency":
        return "Margem de segurança (provisão)"
    if row.get("decision_origin")=="automatic":
        return "Estimativa automática parcial" if row.get("coverage")=="partial" else "Estimativa automática"
    if key == "reserve":
        return "Reserva incluída"
    if key in ("covered_fees", "source_gap", "split_gap", "projection_gap"):
        return "Ajuste de cálculo"
    if origin in (PROVISION, PROVISION + " reprecificada"):
        return "Provisão"
    if origin in (MANUAL, MANUAL + " + ajuste manual", *HOUSING_ORIGINS.values(),
                  "Hipótese de moradia adotada", "Cesta histórica comum REC08", "Cesta ilustrativa FIN06C1"):
        return "Hipótese utilizada"
    if origin in (MANUAL + " + provisão", "Hipótese manual + bilhetes históricos",
                  PROVISION + " + ajuste manual", PROVISION + " reprecificada + ajuste manual"):
        return "Provisão e/ou hipótese utilizada"
    # Unknown provenance must not be promoted to researched/adopted.
    return "Origem a validar"


def dashboard_projection(report):
    """Aggregate each source row once; never price or infer missing expenses."""
    if not report["available"] or report["partial_total_brl"] is None or report["rows"] is None:
        return None
    grouped = defaultdict(list)
    for row in report["rows"]:
        grouped[_group(row, report["italy_reference_days"])].append(row)
    groups = []
    for key, rows in grouped.items():
        states = tuple(dict.fromkeys(_state(row, report["price_state"]) for row in rows))
        known = sum((money_delta(row["amount_brl"]) for row in rows
                     if row["amount_brl"] is not None), ZERO)
        missing = any((row["amount_brl"] is None and row.get("coverage")!="not_applicable")
                      or row.get("coverage")=="partial" for row in rows) or (
            key == "outings" and report["price_state"] == "unknown")
        no_selection = key == "outings" and report["price_state"] == "empty"
        negative = sum((money_delta(row["amount_brl"]) for row in rows
                        if row["amount_brl"] is not None and money_delta(row["amount_brl"]) < 0), ZERO)
        groups.append({"key": key, "label": GROUPS[key], "amount_brl": known,
                       "negative_brl": negative,
                       "states": states, "missing": missing, "no_selection": no_selection,
                       "rows": tuple(rows)})
    total = money_delta(report["partial_total_brl"])
    reserve = money_delta(report["reserve_brl"])
    if sum((g["amount_brl"] for g in groups), ZERO) != total:
        raise ValueError("Distribuição não reconciliada com o subtotal")
    reserve_group = next((g for g in groups if g["key"] == "reserve"), None)
    if reserve_group is None or reserve_group["amount_brl"] != reserve:
        raise ValueError("Reserva não reconciliada com a distribuição")
    groups.sort(key=lambda g: (-g["amount_brl"], g["key"]))
    by_key = {g["key"]: g for g in groups}
    # A common scale remains meaningful even with deductions or missing costs.
    # Percentages of the subtotal are only shown when the composition is nonnegative.
    proportional = total > 0 and not any(g["missing"] or g["negative_brl"] < 0 for g in groups)
    scale = max((abs(g["amount_brl"]) for g in groups
                 if not g["no_selection"] and (not g["missing"] or g["amount_brl"])), default=ZERO)
    priorities = _insights(report, by_key)
    return {"groups": tuple(groups), "by_key": by_key, "total_brl": total,
            "expenses_brl": total - reserve, "reserve_brl": reserve,
            "proportional": proportional, "bar_scale_brl": scale,
            "signed_bars": any(g["amount_brl"] < 0 for g in groups),
            "priorities": priorities,
            # Existing FIN05A contract, derived from the same priority rules.
            "insights": tuple((p["title"], p["fact"], p["action"]) for p in priorities)}


def _insights(report, groups):
    """Prioritize actionable gaps in this report, never estimated savings."""
    items = []
    def add(key, level, title, fact, action):
        group = groups.get(key)
        value = None
        if group and not group["no_selection"] and group["negative_brl"] >= ZERO:
            if not group["missing"] or group["amount_brl"] > ZERO:
                value = group["amount_brl"]
        if key == "outings" and report["price_state"] == "unknown":
            value = None
        if key == "housing" and any(r["key"] == "covered_fees" and r["amount_brl"] != ZERO
                                    for r in groups.get("reconciliation", {}).get("rows", ())):
            # Do not rank a gross housing amount as its net financial impact.
            value = None
        # A missing amount is not zero. Only order known amounts by materiality
        # within a class; missing prices are not ranked by invented impact.
        items.append((level, value is not None, -value if value is not None else ZERO, key,
                      {"key": key, "level": level,
                       "status": ("Incompatível", "Cobertura pendente", "Provisão a validar",
                                  "Hipótese utilizada · validar condições")[level],
                       "title": title, "fact": fact, "action": action,
                       "amount_brl": value}))

    housing = groups.get("housing")
    if housing:
        rent = next((r for r in housing["rows"] if r["key"] == "rent"), None)
        rent_state = _state(rent, report["price_state"]) if rent is not None else "A pesquisar"
        conditions = report.get("housing_conditions_pending")
        if conditions is None:
            conditions = any(p.startswith(("Moradia:", "Moradia adotada:", "Taxas manuais informadas"))
                             for p in report["other_pending"])
        deposit_unknown = report["deposit_brl"] is None
        deposit_note = (" Caução ainda não informada: verificar recursos de caixa, fora das despesas."
                        if deposit_unknown else "")
        if rent_state in ("A pesquisar", "Origem a validar"):
            add("housing", 1, "Validar a moradia",
                "O aluguel não tem valor ou origem suficiente para esta janela." + deposit_note,
                "Consulte Cotações para a cidade e período deste relatório.")
        elif "Provisão" in rent_state:
            add("housing", 2, "Validar a moradia",
                "O aluguel ainda inclui provisão de referência, não uma cotação da cidade para estas datas; "
                "o valor pode subestimar a despesa real. Taxas e condições também precisam ser confirmadas." + deposit_note,
                "Consulte Cotações para a cidade e período deste relatório.")
        else:
            expense_pending = conditions or housing["missing"] or any(
                "Provisão" in s or s == "Origem a validar" for s in housing["states"])
            if expense_pending or deposit_unknown:
                add("housing", 3, "Revisar condições da moradia",
                    ("O aluguel já usa uma hipótese; ainda há parcelas, taxas ou condições a verificar."
                     if expense_pending else "O aluguel já usa uma hipótese.") + deposit_note,
                    "Em Simulações, abra Pesquisar e utilizar referências de hospedagem e confira as condições.")

    if report.get("italy_decision_origin")=="automatic":
        coverage=report.get("italy_estimate_coverage")
        from italy_financial_status import italy_status
        status=italy_status(report)
        if status["blocked"]:
            add("italy",0,status["title"],status["detail"],status["action"])
        else:
            add("italy", 1 if coverage!="complete" else 3, "Revisar estimativa da Itália",
                "Estimativa automática do roteiro; "+("há componentes não quantificados." if coverage!="complete"
                                                    else "validar preços e condições para 2027."),
                "Confira os componentes e suas fontes; personalize a hipótese se necessário.")
    elif not report.get("italy_hypothesis_applied",report["italy_hypothesis_adopted"]):
        days = report["italy_days"]
        reference = report["italy_reference_days"]
        add("italy", 0 if days != reference else 2, "Revisar custos da Itália",
            f"Roteiro de {days} dias; provisão histórica de cerca de {reference} dias. "
            + ("O valor não foi recalculado para a nova duração." if days != reference
               else "Hospedagem, alimentação e bilhetes ainda precisam ser validados."),
            "Abra Etapa Itália · substituir a provisão histórica (opcional) e confirme uma hipótese compatível.")
    elif not report.get("confirmed_2027", False):
        add("italy", 3, "Validar preços da hipótese italiana",
            "A hipótese italiana já foi utilizada; ainda não é uma cotação confirmada para 2027.",
            "Confira a hipótese italiana e suas pendências em Etapa Itália.")

    if report["destination_ids"] and report["price_state"] in ("unknown", "partial"):
        add("outings", 1, "Completar custos dos passeios",
            f'{len(report["destination_ids"])} destinos selecionados; '
            + ("preços a pesquisar." if report["price_state"] == "unknown"
               else "há somente referências parciais, sem cobertura integral."),
            "Abra Custos pendentes e condições para identificar as despesas ainda não cobertas.")

    flight = groups.get("flight")
    if flight and any("Provisão" in state for state in flight["states"]):
        add("flight", 2, "Cotar passagens",
            "A verba aérea inclui uma provisão, não uma tarifa confirmada para o casal.",
            "Compare itinerários completos; revise Variação em voos (R$) em Alterações adicionais às outras verbas.")

    return tuple(item[4] for item in sorted(items)[:4])


def planning_reserve_summary(report,plan):
    """Complementary cash envelope from the same reconciled ledger.
    
    Existing reserve is excluded from expenses then included once. Italy
    contingency absorbs its lodging upside before adding any extra. A missing
    outing price never becomes zero: use the inherited outing allowance as
    a provisional floor, reduced by already priced outings.
    """
    if report.get("projection_mode")!="grounded" or not report.get("available") or not report.get("rows"):
        return None
    rows={r["key"]:r for r in report["rows"]}
    base_total=money_delta(report["partial_total_brl"])
    general_reserve=money_delta(report["reserve_brl"])
    italy_margin=money_delta(report.get("italy_contingency_brl",0))
    likely=base_total-general_reserve-italy_margin
    pending_outings=ZERO
    if report.get("pending") or not report.get("destination_ids"):
        pending_outings=max(ZERO,money_delta(report.get("removed_outing_amount_brl",0))-
                            money_delta(report.get("known_outings_brl") or 0))
    likely+=pending_outings
    issues=[]
    housing=None
    rent=rows.get("rent",{})
    if rent.get("decision_origin")=="automatic" and rent.get("amount_brl") is not None:
        from stay_financial_projection import housing_planning_summary
        from rec08_economic_comparison_model import housing_window
        from base_research_expanded_model import load_research
        from data26a_housing_evidence_model import project_housing_evidence
        from rec06_base_research_model import load_rec06
        from housing_finance_model import housing_finance_options
        window=housing_window(plan)
        research=load_research(include_candidates=True)
        evidence=project_housing_evidence(research=research)
        ref=housing_planning_summary(plan["base_city"],window,
            housing_finance_options(window,research,evidence,load_rec06()),evidence,report["fx_eur"],report["fx_chf"])
        gross=sum((money_delta(rows[k]["amount_brl"]) for k in ("rent","housing_fees","utilities")
                   if k in rows and rows[k]["amount_brl"] is not None),ZERO)
        # Do not attach a fresh public estimate to an edited or stale ledger.
        if ref and ref["expense_brl"]==gross and ref.get("band_brl"):
            housing=ref
    if not housing:
        issues.append("Moradia: sem faixa automática reconciliada; manter escolha manual ou investigar fallback histórico.")
    elif not housing["rent_dispersion_supported"]:
        issues.append("Moradia: faixa de encargos não cobre indisponibilidade do imóvel.")
    from italy_financial_projection import italy_lodging_planning_summary
    italy=italy_lodging_planning_summary(report,plan)
    if not italy or italy["missing_ranges"]:
        issues.append("Itália: faixa de hospedagem incompleta ou escolha manual; não presumir custo zero.")
    else:
        issues.append("Itália: alternativas limitadas, reajustes e encargos ainda possíveis.")
    housing_up=max(ZERO,housing["band_brl"]["conservative"]-housing["expense_brl"]) if housing else ZERO
    housing_down=max(ZERO,housing["expense_brl"]-housing["band_brl"]["economy"]) if housing else ZERO
    italy_up=max(ZERO,italy["conservative_brl"]-italy["likely_brl"]) if italy else ZERO
    italy_down=max(ZERO,italy["likely_brl"]-italy["economy_brl"]) if italy else ZERO
    # Historical general fees are not decomposed. Restore the provisional
    # tourism-tax allocation only in the stress envelope, not the ledger.
    credit=rows.get("covered_fees",{})
    credit_risk=(max(ZERO,-money_delta(credit["amount_brl"]))
                 if credit.get("origin")=="Conciliação de planejamento" and credit.get("amount_brl") is not None else ZERO)
    conservative=likely+housing_up+italy_up+credit_risk
    recommended=conservative+general_reserve+max(ZERO,italy_margin-italy_up)
    deposit=report.get("deposit_brl")
    if housing and housing["conservative_deposit_brl"] is not None:
        deposit=max(money_delta(deposit or 0),housing["conservative_deposit_brl"])
    if deposit is None:
        issues.append("Caução: valor desconhecido, disponibilidade de caixa ainda a confirmar.")
    if pending_outings:
        issues.append("Passeios: complemento da provisão histórica, não preço dos trechos pendentes.")
    issues.append("Câmbio: valores na hipótese atual; simule EUR e CHF mais altos na tela de Simulações. "
                  "Passagens, pernoites, última milha e despesas sem preço podem elevar o total.")
    return {"ledger_total_brl":base_total,"economy_brl":max(ZERO,likely-housing_down-italy_down),
            "likely_brl":likely,"conservative_brl":conservative,
            "recommended_brl":recommended,"deposit_brl":deposit,
            "cash_with_known_deposit_brl":recommended+money_delta(deposit) if deposit is not None else None,
            "pending_outings_provision_brl":pending_outings,"general_reserve_brl":general_reserve,
            "italy_margin_remaining_brl":max(ZERO,italy_margin-italy_up),
            "tax_allocation_risk_brl":credit_risk,"housing":housing,"italy":italy,
            "issues":issues,"complete":False}
