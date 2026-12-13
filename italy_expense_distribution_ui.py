"""UX141: read-only presentation of the already reconciled Italian group."""
from decimal import Decimal, ROUND_HALF_UP
from formatting import html_safe, eur, brl
import streamlit as st
from data_model import money_brl
from financial_dashboard_model import ZERO
from expense_disclosure_ui import source_link as _source_link, expense_details, expense_row_markup
from money_units import money_delta

_LABELS = {
    "italy_lodging": "Hospedagem",
    "italy_food": "Alimentação e bebidas",
    "italy_intercity": "Transporte entre hospedagens",
    "italy_local_transport": "Transporte local",
    "italy_attractions": "Passeios e ingressos",
    "italy_taxes": "Taxas e encargos",
    "italy_airport_transfer": "Traslados atribuídos à Itália",
    "italy_other": "Demais despesas italianas",
    "italy_historical_fallback": "Provisão histórica não distribuída",
}
_ORIGINS = {
    "published_price": "Preço publicado",
    "estimate": "Estimativa automática",
    "quote": "Cotação de referência",
    "provision": "Provisão",
}


def _expense(row):
    raw = row["amount_brl"]
    value = money_delta(raw) if raw is not None else None
    coverage = row.get("coverage")
    decision = row.get("decision_origin")
    aggregate = row["key"].startswith("reference_") or row["key"] == "italy_historical_fallback"
    if decision == "adopted":
        origin = "Hipótese adotada"
    elif decision == "manual":
        origin = "Hipótese manual"
    elif aggregate:
        origin = "Provisão histórica"
    else:
        origin = _ORIGINS.get(row.get("evidence_kind"), row["origin"])
    if coverage == "not_applicable":
        status = "Não aplicável"
    elif value is None:
        status = "A pesquisar"
    elif value == ZERO and row.get("documented_free"):
        status = "Gratuidade documentada" + (" · cobertura parcial" if coverage == "partial" else "")
    elif coverage == "partial":
        status = origin + " · cobertura parcial"
    else:
        status = origin
    if aggregate and value is not None:
        status += " · valor agregado"
    label = _LABELS.get(row["key"], row["label"])
    return {"key": row["key"], "label": label, "value": value, "status": status,
            "pending": coverage != "not_applicable" and (value is None or coverage in ("partial", "unknown")),
            "not_applicable": coverage == "not_applicable", "aggregate": aggregate, "row": row}


def italy_distribution(projection):
    """Partition rows once; None stays None. Never read a price catalog or draft."""
    group = (projection or {}).get("by_key", {}).get("italy")
    if group is None:
        return None
    expenses, margins = [], []
    for row in group["rows"]:
        item = _expense(row)
        (margins if row["key"] == "italy_contingency" else expenses).append(item)
    expenses.sort(key=lambda item: (item["value"] is None,
                                    -abs(item["value"] or ZERO), item["label"]))
    known = [item["value"] for item in expenses if item["value"] is not None]
    margin_values = [item["value"] for item in margins if item["value"] is not None]
    expense_not_applicable = bool(expenses) and all(item["not_applicable"] for item in expenses)
    not_applicable = bool(expenses or margins) and all(
        item["not_applicable"] for item in expenses + margins)
    expense_total = sum(known, ZERO) if known else None
    margin = sum(margin_values, ZERO) if margin_values else None
    if (expense_total or ZERO) + (margin or ZERO) != group["amount_brl"]:
        raise ValueError("Distribuição italiana não reconciliada")
    return {"expenses": expenses, "margins": margins, "expense_total": expense_total,
            "margin": margin, "subtotal": group["amount_brl"] if known or margin_values or not_applicable else None,
            "expense_not_applicable": expense_not_applicable, "not_applicable": not_applicable,
            "pending": [item for item in expenses + margins if item["pending"]],
            "missing": group["missing"], "scale": max((abs(v) for v in known), default=ZERO),
            "signed": any(v < ZERO for v in known)}


def _value_label(item):
    if item["not_applicable"]:
        return "Não aplicável"
    if item["value"] is None:
        return "A pesquisar"
    return money_brl(item["value"])



def lodging_city_view(item, report, housing):
    """Explain applied room-only parcels; ranges are contextual, not ledger inputs."""
    if (not report or report.get("italy_decision_origin") != "automatic"
            or item["row"].get("decision_origin") != "automatic"
            or item["value"] is None or item["value"] < ZERO):
        return None
    entries = item["row"].get("provenance") or ()
    if not entries:
        return None
    offers = {o["id"]: (p, o) for p in housing["properties"] for o in p["offers"]}
    cities = {}
    def cents(value):
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    try:
        for entry in entries:
            if entry.get("unit") != "couple_night" or entry.get("currency") != "EUR":
                return None
            prop, offer = offers[entry["reference_id"]]
            nights = Decimal(str(entry["quantity"]))
            daily = Decimal(str(entry["unit_amount"]))
            fx = Decimal(str(entry["fx"]))
            value = money_delta(entry["amount_brl"])
            if (not nights.is_finite() or nights <= 0 or nights != nights.to_integral_value()
                    or not daily.is_finite() or not fx.is_finite()
                    or daily < 0 or fx <= 0 or value != cents(daily * nights * fx)):
                return None
            city = cities.setdefault(prop["city"], {"city": prop["city"], "nights": 0,
                "value": ZERO, "low": ZERO, "high": ZERO, "segments": [], "complete": True})
            city["nights"] += int(nights)
            city["value"] += value
            band = offer.get("planning_range")
            segment = {"property": prop["name"], "daily": daily, "nights": int(nights),
                       "value": value, "period": entry.get("period"), "band": band, "fx": fx,
                       "source": entry.get("source_url")}
            if band:
                lo = Decimal(str(band["economy_eur"]))
                hi = Decimal(str(band["conservative_eur"]))
                if not lo.is_finite() or not hi.is_finite() or not 0 <= lo <= hi:
                    return None
                # Raw substitution references only, NOT the FIN09D expense envelope.
                # Taxes remain in their own ledger row.
                city["low"] += cents(lo * nights * fx)
                city["high"] += cents(hi * nights * fx)
            else:
                city["complete"] = False
            city["segments"].append(segment)
    except (KeyError, ValueError, TypeError, ArithmeticError):
        return None
    values = list(cities.values())
    if sum((c["value"] for c in values), ZERO) != item["value"]:
        return None
    nights = sum(c["nights"] for c in values)
    complete = nights == report.get("italy_days", 0) - 1 and all(c["complete"] for c in values)
    for c in values:
        if not c["complete"]:
            c["low"] = c["high"] = None
    return {"cities": values, "nights": nights, "complete": complete,
            "total": item["value"], "low": sum((c["low"] for c in values), ZERO) if complete else None,
            "high": sum((c["high"] for c in values), ZERO) if complete else None}


def lodging_city_markup(view):
    """Compact common-scale ranges; text remains informative without colors."""
    def p(text):
        return '<p style="margin:4px 0">' + html_safe(text) + '</p>'
    def money(value):
        return money_brl(value)
    if view is None:
        return p("Distribuição por cidade não demonstrada pelas referências desta hipótese.")
    cities = view["cities"]
    scale = max((max(c["value"], c["high"] or ZERO) for c in cities), default=ZERO)
    parts = ['<div class="ux143-lodging-cities">', p("Hospedagem por cidade · quartos para o casal, sem taxas separadas.")]
    if view["complete"]:
        parts.append(p("Faixa indicativa de substituição: " + money(view["low"]) + " – " + money(view["high"])))
        delta = view["high"] - view["total"]
        if delta > ZERO:
            parts.append(p("Limite superior das alternativas: " + money(delta) + " acima do valor considerado."))
        elif delta < ZERO:
            parts.append(p("Valor considerado: " + money(-delta) + " acima do limite superior das alternativas."))
        else:
            parts.append(p("Valor considerado igual ao limite superior das alternativas."))
    else:
        parts.append(p("Faixa total incompleta; não representa todas as noites e referências do roteiro."))
    for c in cities:
        name = {"rome": "Roma", "naples": "Nápoles"}.get(c["city"], c["city"].title())
        share = c["value"] / view["total"] * 100 if view["total"] else None
        label = name + " · " + str(c["nights"]) + (" noite" if c["nights"] == 1 else " noites")
        parts.append('<div class="ux143-lodging-city" style="padding:8px 0;border-top:1px solid rgba(120,140,145,.25)">'
                     '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 12px"><strong>'
                     + html_safe(label) + '</strong><strong class="ux137f-money" style="white-space:nowrap">'
                     + html_safe(money(c["value"])) + '</strong></div>')
        if share is not None:
            parts.append(p(f"{share:.1f}% do subtotal conhecido de hospedagem".replace(".", ",")))
        if c["complete"]:
            parts.append(p("Alternativas indicativas: " + money(c["low"]) + " – " + money(c["high"])))
            if c["value"] > c["high"]:
                parts.append(p("Valor considerado acima da faixa de alternativas."))
            elif c["value"] < c["low"]:
                parts.append(p("Valor considerado abaixo da faixa de alternativas."))
            if scale > ZERO:
                left = c["low"] / scale * 100
                width = (c["high"] - c["low"]) / scale * 100
                point = c["value"] / scale * 100
                parts.append(f'<div role="img" aria-label="{html_safe("Faixa e valor considerado em escala monetária comum")}" '
                             'style="height:18px;position:relative;margin:5px 5px">'
                             '<div style="position:absolute;top:7px;left:0;right:0;height:4px;background:rgba(120,140,145,.2);border-radius:2px"></div>'
                             f'<div style="position:absolute;top:5px;left:{left:.4f}%;width:{width:.4f}%;height:8px;background:#8db8be;border-radius:4px"></div>'
                             f'<div style="position:absolute;top:0;left:{point:.4f}%;height:18px;width:3px;background:#397b85;transform:translateX(-50%)"></div></div>')
        else:
            parts.append(p("Faixa incompleta para esta cidade."))
        for seg in c["segments"]:
            parts.append(p(seg["property"] + " · " + str(seg["nights"]) + " noite(s) · "
                           + brl(seg["daily"] * seg["fx"], missing="—") + "/noite · "
                           + eur(seg["daily"], missing="—") + "/noite na moeda original · parcela " + money(seg["value"])))
            if seg["band"]:
                links = [_source_link(url, "Fonte da faixa") for url in seg["band"]["sources"]]
                parts.append('<details class="ux143-evidence"><summary>Premissas e fontes da faixa</summary>' + p(seg["band"]["reason"]) + p("Período da tarifa considerada: " + str(seg["period"] or "não informado") + " · câmbio: " + str(seg["fx"])) + '<p style="margin:4px 0">' + " · ".join(link for link in links if link) + '</p></details>')
        parts.append("</div>")
    parts.append(p("Alternativas documentadas, não cenários econômico/conservador da reserva nem teto. Algumas alternativas incluem uma premissa de café; consulte as fontes. Mesmo com faixa para todas as noites, preços, café, taxas e disponibilidade continuam sujeitos a confirmação. Nenhuma diferença é somada ao orçamento."))
    parts.append(p("Barra clara: alternativas documentadas · marcador escuro: valor considerado · mesma escala em reais."))
    return "".join(parts) + "</div>"


def _row_markup(item, distribution, report=None):
    details = expense_details(item)
    if item["key"] == "italy_lodging" and report and report.get("italy_decision_origin") == "automatic":
        from italy_housing_model import load_italy_housing
        try:
            city_view = lodging_city_view(item, report, load_italy_housing())
        except (ValueError, KeyError, OSError, TypeError):
            city_view = None
        details = lodging_city_markup(city_view) + (
            '<details class="ux143-evidence"><summary>Fontes, condições e composição detalhada</summary>'
            + details + '</details>')
    elif item["row"].get("provenance"):
        details = '<details class="ux143-evidence"><summary>Composição, fontes e condições</summary>' + details + '</details>'
    return expense_row_markup(item, distribution, value_label=_value_label(item),
                              details=details, css_class="ux141-expense")


def render_italy_distribution(projection, report, *, custom):
    st.markdown("##### Para onde vai o dinheiro na Itália?")
    st.caption("Valores considerados na alternativa financeira" if custom else "Valores considerados no roteiro salvo")
    try:
        distribution = italy_distribution(projection)
    except ValueError:
        st.warning("Distribuição italiana indisponível: valores não reconciliados.")
        return
    if distribution is None:
        st.caption("Distribuição italiana indisponível.")
        return
    if distribution["scale"]:
        st.caption("Barras relativas à maior despesa conhecida; não representam cobertura integral.")
    # Native HTML disclosure, not a second set of Streamlit widgets or state.
    for item in distribution["expenses"]:
        st.markdown(_row_markup(item, distribution, report), unsafe_allow_html=True)
    known = distribution["expense_total"]
    expense_label = ("Não aplicável" if distribution["expense_not_applicable"] else
                     money_brl(known) if known is not None else "A pesquisar")
    # An aggregate is not proof of a margin-free decomposition.
    aggregate = any(item["aggregate"] for item in distribution["expenses"])
    expense_title = ("Despesas consideradas (valor agregado)" if aggregate and not distribution["margins"]
                     else "Despesas consideradas antes da margem")
    st.markdown("**" + expense_title + ":** " + expense_label)
    margin = distribution["margin"]
    if margin is not None:
        pct = (report or {}).get("italy_contingency_pct")
        label = "Margem de segurança italiana" + (f" ({pct}%)" if pct else "")
        st.markdown("**" + label + ":** " + money_brl(margin))
        base=(report or {}).get("italy_contingency_base_brl")
        if base is not None and pct:
            st.caption("Base da margem registrada: "+money_brl(money_delta(base))+".")
        st.caption("Provisão de planejamento, não preço pesquisado nem reserva de emergência global.")
    else:
        st.caption("Margem italiana: não identificada separadamente no relatório.")
    if distribution["pending"]:
        st.markdown("**Despesas pendentes:** " + ", ".join(item["label"] for item in distribution["pending"]) + ".")
        st.caption("Valores desconhecidos não somados; a margem não garante sua cobertura.")
    elif distribution["not_applicable"]:
        st.caption("Todas as rubricas deste relatório são não aplicáveis; não há preços pendentes nesta composição.")
    elif distribution["missing"]:
        st.caption("O relatório sinaliza cobertura pendente; não há valor adicional quantificado.")
    elif aggregate:
        st.caption("Cobertura por rubrica não demonstrada pelo valor agregado; consulte a origem e revise a hipótese.")
    else:
        st.caption("Nenhuma lacuna de preço sinalizada nestas rubricas; não é confirmação de disponibilidade ou custo final.")
