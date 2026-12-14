"""FIN05A: read-only presentation of the reconciled FIN04A ledger."""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from budget_composition_model import FLIGHT, PROVISION, MANUAL, HOUSING_ORIGINS
from money_units import money_delta, amount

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


def row_state(row, price_state):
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


# Compatibility for existing consumers of the original helper.
_state = row_state


def dashboard_projection(report):
    """Aggregate each source row once; never price or infer missing expenses."""
    if not report["available"] or report["partial_total_brl"] is None or report["rows"] is None:
        return None
    grouped = defaultdict(list)
    for row in report["rows"]:
        grouped[_group(row, report["italy_reference_days"])].append(row)
    groups = []
    for key, rows in grouped.items():
        states = tuple(dict.fromkeys(row_state(row, report["price_state"]) for row in rows))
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
        rent_state = row_state(rent, report["price_state"]) if rent is not None else "A pesquisar"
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
            "Abra Editar hipótese de custos italianos e confirme uma hipótese compatível.")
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


def _cents(value):
    return value.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)


def _outing_hotel_band(report, row):
    """Only the delta of an already included, explicitly scoped room/night."""
    down=up=ZERO
    issues=[]
    entries=row.get("provenance") or ()
    if not isinstance(entries,(list,tuple)) or any(not isinstance(e,dict) for e in entries):
        return down,up,("Passeios: proveniência inválida; dispersão de pernoites não quantificada.",)
    hotels=[e for e in entries if e.get("kind")=="extra_hotel"]
    if not hotels:
        return down,up,()
    try:
        if (row.get("decision_origin")!="automatic" or row.get("amount_brl") is None
                or sum((amount(e["amount_brl"]) for e in entries),ZERO)!=amount(row["amount_brl"])):
            raise ValueError("Pernoites não reconciliados")
        ids=[("group",e["group_id"]) if e.get("group_id") else ("destination",e["destination_id"]) for e in hotels]
        if len(set(ids))!=len(ids):
            raise ValueError("Pernoites duplicados por destino")
    except (ValueError,KeyError,TypeError,ArithmeticError):
        return down,up,("Passeios: pernoites sem reconciliação única; dispersão não quantificada.",)
    for entry in hotels:
        ref=entry.get("reference") or {}
        try:
            if (entry.get("decision_origin")!="automatic" or ref.get("included_in_budget") is not True
                    or entry["unit"]!="room_night" or ref["unit"]!="room_night"
                    or ref["currency"]!=entry["currency"] or ref["destination_id"]!=(
                        entry["overnight_location_id"] if entry.get("group_id") else entry["destination_id"])
                    or type(entry["quantity"]) is not int or entry["quantity"]<=0
                    or entry["quantity"]!=ref["planned_nights"]
                    or entry["quantity"]!=ref["quantity"]):
                raise ValueError("Escopo do pernoite incompatível")
            fx=amount(report[{"EUR":"fx_eur","CHF":"fx_chf"}[entry["currency"]]],strictly_positive=True)
            low=amount(ref["couple_unit_min"],strictly_positive=True)
            high=amount(ref["couple_unit_max"],strictly_positive=True)
            mid=amount(ref["planning_unit_amount"],strictly_positive=True)
            qty=entry["quantity"]
            if not low<=mid<=high or mid!=(low+high)/2 or amount(entry["known_eur"])!=mid*qty:
                raise ValueError("Faixa incompatível")
            if amount(entry["fx"])!=fx or abs(amount(entry["amount_brl"])-_cents(mid*qty*fx))>Decimal("0.01"):
                raise ValueError("Valor do pernoite incompatível")
            down+=_cents((mid-low)*qty*fx)
            up+=_cents((high-mid)*qty*fx)
        except (ValueError,KeyError,TypeError,AttributeError,ArithmeticError):
            issues.append("Passeios: faixa de pernoite incompatível; alta não quantificada para "+
                          str(entry.get("overnight_location_id",entry.get("destination_id","destino desconhecido")))+".")
    return down,up,tuple(issues)


def currency_sensitivity(report):
    """Partial stress of reconciled automatic foreign-currency expenses only.

    No repricing of adopted/manual, BRL, reserves, reconciliation or unpriced
    amounts. Outing provenance carries allocated cents, not unit prices.
    """
    exposure={"EUR":ZERO,"CHF":ZERO}
    excluded=[]
    included=[]
    unknown=[]
    exposed_brl=ZERO
    fixed_brl=ZERO
    unassessed_brl=ZERO
    for row in report.get("rows") or ():
        key=row["key"]
        value=row.get("amount_brl")
        if key in ("reserve","italy_contingency") or _group(row,report["italy_reference_days"])=="reconciliation":
            continue
        if value is None:
            if row.get("coverage")!="not_applicable":
                unknown.append(key)
            continue
        value=money_delta(value)
        if value==ZERO:
            continue
        if row.get("decision_origin")!="automatic" or value<ZERO:
            excluded.append(key)
            unassessed_brl+=value
            continue
        entries=row.get("provenance") or ()
        row_exposure={"EUR":ZERO,"CHF":ZERO}
        row_exposed_brl=row_fixed_brl=row_unassessed_brl=ZERO
        try:
            if not entries or sum((amount(p["amount_brl"]) for p in entries),ZERO)!=money_delta(value):
                raise ValueError("Proveniência não reconciliada")
            skipped=False
            for p in entries:
                cur=p["currency"]
                if cur=="BRL":
                    if (amount(p["fx"])!=1 or key=="excursions" or
                            _cents(amount(p["unit_amount"])*amount(p["quantity"]))!=amount(p["amount_brl"])):
                        raise ValueError("Parcela BRL não reconciliada")
                    row_fixed_brl+=amount(p["amount_brl"])
                    skipped=True
                    continue
                if p.get("decision_origin","automatic")!="automatic":
                    row_unassessed_brl+=amount(p["amount_brl"])
                    skipped=True
                    continue
                # A missing origin on outings is not evidence of automatic pricing.
                if key=="excursions" and p.get("decision_origin")!="automatic":
                    row_unassessed_brl+=amount(p["amount_brl"])
                    skipped=True
                    continue
                fx=amount(report[{"EUR":"fx_eur","CHF":"fx_chf"}[cur]],strictly_positive=True)
                if amount(p["fx"])!=fx:
                    raise ValueError("Câmbio divergente")
                native=(amount(p["known_eur"]) if key=="excursions" else
                        amount(p["unit_amount"])*amount(p["quantity"]))
                if abs(amount(p["amount_brl"])-_cents(native*fx))>Decimal("0.01"):
                    raise ValueError("Parcela cambial não reconciliada")
                row_exposure[cur]+=native
                row_exposed_brl+=amount(p["amount_brl"])
            if skipped:
                excluded.append(key)
            if any(row_exposure.values()):
                included.append(key)
            for cur in exposure:
                exposure[cur]+=row_exposure[cur]
            exposed_brl+=row_exposed_brl
            fixed_brl+=row_fixed_brl
            unassessed_brl+=row_unassessed_brl
        except (ValueError,KeyError,TypeError,AttributeError,ArithmeticError):
            excluded.append(key)
            unassessed_brl+=value
    rates={"EUR":amount(report["fx_eur"],strictly_positive=True),"CHF":amount(report["fx_chf"],strictly_positive=True)}
    cases=[]
    for pct in (5,10):
        deltas={cur:_cents(exposure[cur]*rates[cur]*Decimal(pct)/100) for cur in exposure}
        cases.append({"percent":pct,"rates":{cur:rates[cur]*(1+Decimal(pct)/100) for cur in exposure},
                      "delta_by_currency_brl":deltas,"delta_brl":sum(deltas.values(),ZERO)})
    return {"native_exposure":exposure,"included_keys":tuple(included),"excluded_keys":tuple(dict.fromkeys(excluded)),
            "exposed_brl":exposed_brl,"fixed_brl":fixed_brl,"unassessed_brl":unassessed_brl,
            "unknown_keys":tuple(unknown),"cases":tuple(cases),"complete":False}


def planning_reserve_summary(report,plan):
    """Complementary cash envelope from the same reconciled ledger.
    
    Existing reserve is excluded from expenses then included once. Italy
    contingency absorbs its lodging upside before adding any extra. A missing
    outing price never becomes zero: use the inherited outing allowance as
    a provisional floor, reduced by already priced outings.
    """
    if report.get("projection_mode")!="grounded" or not report.get("available") or not report.get("rows"):
        return None
    if (report.get("base_id")!=plan["base_city"] or report.get("italy_days")!=plan["italy_days"]
            or report.get("base_days")!=plan["total_days"]-plan["italy_days"]
            or ("departure_date" in report and report["departure_date"]!=plan["departure_date"])
            or ("budget_scenario" in report and report["budget_scenario"]!=plan["budget_scenario"])):
        raise ValueError("Escopo do envelope incompatível com roteiro")
    rows={r["key"]:r for r in report["rows"]}
    base_total=amount(report["partial_total_brl"])
    general_reserve=amount(report["reserve_brl"])
    italy_margin=amount(report.get("italy_contingency_brl",0))
    if (len(rows)!=len(report["rows"]) or sum((money_delta(r["amount_brl"]) for r in rows.values()
            if r["amount_brl"] is not None),ZERO)!=base_total
            or money_delta(rows["reserve"]["amount_brl"])!=general_reserve
            or money_delta(rows.get("italy_contingency",{}).get("amount_brl",0))!=italy_margin):
        raise ValueError("Envelope não reconciliado com o ledger")
    expenses=base_total-general_reserve-italy_margin
    if expenses<ZERO:
        raise ValueError("Reservas excedem o subtotal")
    known_outings=report.get("known_outings_brl")
    outing_row=rows.get("excursions",{})
    if (known_outings is not None and amount(known_outings)!=amount(outing_row.get("amount_brl") or 0)
            or known_outings is None and outing_row.get("amount_brl") not in (None,ZERO)):
        raise ValueError("Passeios não reconciliados com o envelope")
    likely=expenses
    pending_outings=ZERO
    if report.get("pending") or not report.get("destination_ids"):
        pending_outings=max(ZERO,money_delta(report.get("inherited_outing_provision_brl",
                            report.get("removed_outing_amount_brl",0)))-
                            money_delta(report.get("known_outings_brl") or 0))
    likely+=pending_outings
    issues=[]
    if report.get("removed_manual_outing_delta_brl") or report.get("removed_catalog_excess_brl"):
        issues.append("Ajustes manuais/excesso de catálogo removidos do ledger não são restaurados automaticamente; use a faixa explícita para adicionais.")
    housing=None
    paid_month_alternative=None
    rent=rows.get("rent",{})
    if (rent.get("decision_origin")=="automatic" and rent.get("amount_brl") is not None
            and all(rows[k].get("decision_origin")=="automatic" or
                    rows[k].get("coverage")=="not_applicable"
                    for k in ("housing_fees","utilities") if k in rows)):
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
        if ref and ref["expense_brl"]==gross:
            if ref.get("band_brl"):
                housing=ref
            paid_month_alternative=ref.get("paid_month_alternative")
    if not housing:
        if any(p.get("unit") == "displayed_monthly" for p in rent.get("provenance", ())):
            issues.append("Moradia: preço mensal exibido usado como referência parcial de planejamento, "
                          "não total integral. Encargos adicionais, caução e conforto para duas pessoas "
                          "a confirmar; sem faixa integral de despesas comprovada.")
        elif rent.get("decision_origin")=="historical" and "rent" in rows:
            issues.append("Moradia: aluguel histórico genérico, sem preço compatível com esta janela. "
                          "A recomendação não cobre necessariamente a moradia real; "
                          "não interpretar a diferença para outra duração com referência pesquisada como economia.")
        else:
            issues.append("Moradia: sem faixa automática reconciliada; manter escolha manual ou investigar fallback histórico.")
    elif not housing["rent_dispersion_supported"]:
        issues.append("Moradia: faixa de encargos não cobre indisponibilidade do imóvel.")
    if paid_month_alternative:
        alt=paid_month_alternative
        issues.append(f'Moradia: alternativa condicional de mês completo pago até {alt["paid_checkout"]}: '
                      f'R$ {alt["band_brl"]["likely"]:.2f} provável, R$ {alt["band_brl"]["conservative"]:.2f} conservador '
                      "(sem caução). Não incluída na recomendação atual nem substitui a referência parcial.")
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
    hotel_down,hotel_up,hotel_issues=_outing_hotel_band(report,outing_row)
    issues.extend(hotel_issues)
    conservative=likely+housing_up+italy_up+hotel_up+credit_risk
    italy_remaining=max(ZERO,italy_margin-italy_up)
    recommended=conservative+general_reserve+italy_remaining
    explicit=None
    if report.get("conditional_range_brl") is not None:
        if not report.get("destination_ids") or not report.get("pending"):
            raise ValueError("Faixa adicional sem passeios pendentes")
        low,high=(money_delta(x)-base_total for x in report["conditional_range_brl"])
        if not ZERO<=low<=high:
            raise ValueError("Faixa adicional incompatível com subtotal")
        # No proof that a FIN04A range prices every pending outing. Present
        # it as a separate alternative, replacing (not stacking) the floor.
        explicit={"additional_brl":(low,high),
                  "recommended_brl":(recommended-pending_outings+low,recommended-pending_outings+high)}
        issues.append("Faixa FIN04A: alternativa à provisão histórica, não confirmação de cobertura de todas as pendências.")
    deposit=report.get("deposit_brl")
    if housing and housing["conservative_deposit_brl"] is not None:
        deposit=max(money_delta(deposit or 0),housing["conservative_deposit_brl"])
    if deposit is None:
        issues.append("Caução: valor desconhecido, disponibilidade de caixa ainda a confirmar.")
    else:
        deposit=amount(deposit)
    if explicit is not None:
        explicit["cash_with_known_deposit_brl"]=tuple(v+deposit for v in explicit["recommended_brl"]) if deposit is not None else None
        explicit["below_historical_provision"]=explicit["additional_brl"][0]<pending_outings
    if not report.get("destination_ids"):
        outing_provision_kind="future_choices"
        issues.append("Passeios: cesta vazia; verba histórica residual para futuras escolhas, "
                      "não despesa de passeios selecionados.")
    elif report.get("pending"):
        outing_provision_kind="unpriced_selected"
        issues.append("Passeios: complemento da provisão histórica, não preço dos trechos pendentes. "
                      "Mesmo quando o complemento é zero, os custos sem preço continuam desconhecidos.")
    else:
        outing_provision_kind="none"
    issues.append("Câmbio: stress parcial das despesas automáticas com moeda demonstrável; "
                  "não inclui reajustes de faixas, reservas, decisões adotadas, cauções ou preços desconhecidos. "
                  "Passagens, pernoites e última milha ainda podem elevar o total.")
    return {"ledger_total_brl":base_total,"expenses_before_margins_brl":expenses,
            "economy_brl":max(ZERO,likely-housing_down-italy_down-hotel_down),
            "likely_brl":likely,"conservative_brl":conservative,
            "recommended_brl":recommended,"deposit_brl":deposit,
            "cash_with_known_deposit_brl":recommended+money_delta(deposit) if deposit is not None else None,
            "pending_outings_provision_brl":pending_outings,"general_reserve_brl":general_reserve,
            "outing_provision_kind":outing_provision_kind,
            "italy_margin_remaining_brl":italy_remaining,"italy_margin_in_ledger_brl":italy_margin,
            "housing_upside_brl":housing_up,"italy_upside_brl":italy_up,"outing_hotel_upside_brl":hotel_up,
            "outing_hotel_downside_brl":hotel_down,"explicit_outing_alternative":explicit,
            "currency_sensitivity":currency_sensitivity(report),
            "tax_allocation_risk_brl":credit_risk,"housing":housing,"italy":italy,
            "paid_month_alternative":paid_month_alternative,
            "issues":issues,"complete":False}
