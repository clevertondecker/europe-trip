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
    "reconciliation": "Conciliação e ajustes da fonte",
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
    if row["amount_brl"] is None:
        return "A pesquisar"
    if key == "reserve":
        return "Reserva incluída"
    if key in ("covered_fees", "source_gap", "split_gap", "projection_gap"):
        return "Conciliação"
    if origin in (PROVISION, PROVISION + " reprecificada"):
        return "Provisão"
    if origin in (MANUAL, *HOUSING_ORIGINS.values(), "Hipótese de moradia adotada"):
        return "Hipótese utilizada"
    if origin in (MANUAL + " + provisão", "Hipótese manual + bilhetes históricos",
                  PROVISION + " + ajuste manual", PROVISION + " reprecificada + ajuste manual"):
        return "Origem mista"
    # Unknown provenance must not be promoted to researched/adopted.
    return "Revisar origem"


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
        missing = any(row["amount_brl"] is None for row in rows) or (
            key == "outings" and report["price_state"] == "unknown")
        no_selection = key == "outings" and report["price_state"] == "empty"
        groups.append({"key": key, "label": GROUPS[key], "amount_brl": known,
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
    # Signed deductions must remain visible; don't use a proportional graphic.
    proportional = total > 0 and all(
        row["amount_brl"] is not None and money_delta(row["amount_brl"]) >= 0
        for row in report["rows"])
    return {"groups": tuple(groups), "by_key": by_key, "total_brl": total,
            "expenses_brl": total - reserve, "reserve_brl": reserve,
            "proportional": proportional, "insights": _insights(report, by_key)}


def _insights(report, groups):
    items = []
    housing = groups.get("housing")
    if housing and "Provisão" in housing["states"]:
        items.append(("Validar a moradia",
                      "A moradia ainda inclui provisão de referência. Compare imóveis para a janela real; taxas e condições podem mudar o valor.",
                      "Simulações → Personalizar gastos → referências de hospedagem."))
    elif any(p.startswith(("Moradia:", "Moradia adotada:")) for p in report["other_pending"]):
        items.append(("Revisar condições da moradia",
                      "Ainda há taxas, contas ou condições a verificar.",
                      "Revise a hipótese de moradia em Simulações."))
    if not report["italy_hypothesis_adopted"]:
        days = report["italy_days"]
        reference = report["italy_reference_days"]
        items.append(("Revisar custos da Itália",
                      f"Roteiro de {days} dias; provisão histórica de cerca de {reference} dias. "
                      + ("O valor não foi recalculado para a nova duração." if days != reference
                         else "Hospedagem, alimentação e bilhetes ainda precisam ser validados."),
                      "Simulações → Personalizar gastos → hipótese italiana."))
    if report["destination_ids"] and report["price_state"] in ("unknown", "partial"):
        items.append(("Completar custos dos passeios",
                      f'{len(report["destination_ids"])} destinos selecionados; '
                      + ("preços a pesquisar." if report["price_state"] == "unknown"
                         else "há somente referências parciais, sem cobertura integral."),
                      "Consulte custos pendentes na memória de cálculo."))
    flight = groups.get("flight")
    if flight and "Provisão" in flight["states"]:
        items.append(("Cotar passagens",
                      "A verba aérea é uma provisão, não uma tarifa confirmada para o casal.",
                      "Compare itinerários completos, incluindo deslocamentos entre etapas."))
    return tuple(items[:4])
