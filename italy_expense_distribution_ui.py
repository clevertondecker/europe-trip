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


def _compact_line(label, value, *, meta=""):
    return ('<div style="display:flex;align-items:baseline;justify-content:space-between;'
            'gap:3px 12px;flex-wrap:wrap;margin:3px 0"><span><strong>'
            + html_safe(label) + '</strong>'
            + (' <span style="opacity:.8">'+html_safe(meta)+'</span>' if meta else '')
            + '</span><strong class="ux137f-money" style="white-space:nowrap">'
            + html_safe(value) + '</strong></div>')


def lodging_city_markup(view):
    """Documentary substitution ranges on a common BRL scale."""
    def p(text):
        return '<p style="margin:3px 0">' + html_safe(text) + '</p>'
    if view is None:
        return p("Distribuição por cidade não demonstrada pelas referências desta hipótese.")
    cities = view["cities"]
    scale = max((max(c["value"], c["high"] or ZERO) for c in cities), default=ZERO)
    parts = ['<div class="ux143-lodging-cities" style="max-width:800px">']
    if view["complete"]:
        parts.append(_compact_line("Faixa indicativa de substituição", money_brl(view["low"])+" – "+money_brl(view["high"])))
        delta = view["high"] - view["total"]
        parts.append(_compact_line("Diferença até o limite superior", ("+" if delta > ZERO else "")+money_brl(delta)))
    else:
        parts.append(p("Faixa total incompleta; não cobre todas as noites ou referências."))
    parts.append(p("Quartos para o casal · taxas e disponibilidade a confirmar."))
    for c in cities:
        name = {"rome":"Roma","naples":"Nápoles"}.get(c["city"],c["city"].title())
        share = c["value"] / view["total"] * 100 if view["total"] else None
        meta = str(c["nights"]) + (" noite" if c["nights"] == 1 else " noites")
        if share is not None:
            meta += " · "+f"{share:.1f}%".replace(".",",")
        parts.append('<div class="ux143-lodging-city" style="padding:7px 0;border-top:1px solid rgba(120,140,145,.25)">'
                     + _compact_line(name,money_brl(c["value"]),meta=meta))
        for seg in c["segments"]:
            label = seg["property"]
            if len(c["segments"]) > 1:
                label += " · "+str(seg["nights"])+" noite(s) · "+money_brl(seg["value"])
            parts.append(_compact_line(label,brl(seg["daily"]*seg["fx"],missing="—")+"/noite"))
        if c["complete"]:
            parts.append(p("Alternativas: "+money_brl(c["low"])+" – "+money_brl(c["high"])))
            if c["value"] > c["high"]:
                parts.append(p("Valor considerado acima da faixa de alternativas."))
            elif c["value"] < c["low"]:
                parts.append(p("Valor considerado abaixo da faixa de alternativas."))
            if scale > ZERO:
                left=c["low"]/scale*100
                width=(c["high"]-c["low"])/scale*100
                point=c["value"]/scale*100
                parts.append('<div role="img" aria-label="'+html_safe("Faixa e valor considerado em escala monetária comum")+'" '
                             'style="height:18px;position:relative;margin:4px 5px;max-width:560px">'
                             '<div style="position:absolute;top:7px;left:0;right:0;height:4px;background:rgba(120,140,145,.2);border-radius:2px"></div>'
                             f'<div style="position:absolute;top:5px;left:{left:.4f}%;width:{width:.4f}%;height:8px;background:#8db8be;border-radius:4px"></div>'
                             f'<div style="position:absolute;top:0;left:{point:.4f}%;height:18px;width:3px;background:#397b85;transform:translateX(-50%)"></div></div>')
        else:
            parts.append(p("Faixa incompleta para esta cidade."))
        parts.append('<details class="ux143-evidence"><summary>Detalhes e fontes · '+html_safe(name)+'</summary>')
        for seg in c["segments"]:
            parts.append(p(seg["property"]+" · "+str(seg["nights"])+" noite(s) · "+eur(seg["daily"],missing="—")+"/noite · câmbio: "+str(seg["fx"])))
            parts.append(p("Período: "+str(seg["period"] or "não informado")))
            link=_source_link(seg["source"],"Fonte da tarifa")
            if link:
                parts.append('<p>'+link+'</p>')
            if seg["band"]:
                parts.append(p(seg["band"]["reason"]))
                links=[_source_link(url,"Fonte da faixa "+str(i+1)) for i,url in enumerate(seg["band"]["sources"])]
                parts.append('<p>'+" · ".join(link for link in links if link)+'</p>')
        parts.append("</details></div>")
    parts.append(p("% do subtotal conhecido · barra clara: alternativas · marcador: valor considerado."))
    parts.append('<details class="ux143-evidence"><summary>Como interpretar os valores</summary>'
                 +p("Alternativas documentadas, não cenários econômico/conservador da reserva FIN09D nem teto. Algumas alternativas incluem uma premissa de café; consulte as fontes. Mesmo com faixa para todas as noites, preços, café, taxas e disponibilidade continuam sujeitos a confirmação. Nenhuma diferença é somada ao orçamento.")
                 +p("A diferença é o limite superior documental menos o valor considerado. A escala em reais é comum entre as cidades.")+"</details>")
    return "".join(parts)+"</div>"


_FOOD_LABELS = {"breakfast_per_couple":"Café da manhã","lunch_per_couple":"Almoço",
                "dinner_per_couple":"Jantar","snacks_drinks_per_couple":"Cafés, lanches e bebidas"}


def food_parts(item):
    """Only identify canonical positive meal parcels; never infer covered meals."""
    row = item["row"]
    if (item["key"] != "italy_food" or item["aggregate"] or item["not_applicable"]
            or row.get("decision_origin") != "automatic" or item["value"] is None):
        return None
    parts, seen, profiles = [], set(), set()
    try:
        for entry in row.get("provenance") or ():
            ref = entry.get("reference_id","").split(":")
            if (len(ref) != 3 or ref[0] != "food" or ref[1] not in {"economy","balanced","comfortable"}
                    or ref[2] not in _FOOD_LABELS or ref[2] in seen or entry.get("unit") != "couple_day"
                    or entry.get("currency") != "EUR"):
                return None
            value=money_delta(entry["amount_brl"])
            quantity=Decimal(str(entry["quantity"]))
            daily=Decimal(str(entry["unit_amount"]))
            fx=Decimal(str(entry["fx"]))
            if (not all(x.is_finite() for x in (quantity,daily,fx,value)) or value <= ZERO
                    or quantity <= 0 or quantity != quantity.to_integral_value() or daily <= 0 or fx <= 0
                    or (quantity*daily*fx).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)!=value):
                return None
            seen.add(ref[2])
            profiles.add(ref[1])
            parts.append((_FOOD_LABELS[ref[2]], int(quantity), value))
    except (KeyError,TypeError,ValueError,ArithmeticError,AttributeError):
        return None
    total=sum((p[2] for p in parts),ZERO)
    if not parts or len(profiles)!=1 or total > item["value"]:
        return None
    return parts,total


def food_parts_markup(item):
    result=food_parts(item)
    if result is None:
        return ""
    parts,total=result
    out=['<div class="ux144-food-parts" style="max-width:800px">']
    if total != item["value"] or item["pending"]:
        out.append('<p>Composição parcial · subtotal explicado: '+html_safe(money_brl(total))+'</p>')
    for label,days,value in parts:
        out.append(_compact_line(label,money_brl(value),meta=str(days)+(" dia" if days==1 else " dias")+" · casal"))
        share=value/item["value"]*100
        out.append(f'<div aria-hidden="true" style="height:4px;background:rgba(120,140,145,.2);max-width:560px;margin:2px 0 6px"><div style="height:4px;width:{share:.4f}%;background:#397b85"></div></div>')
    return "".join(out)+"</div>"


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
        details = food_parts_markup(item) + '<details class="ux143-evidence"><summary>Composição, fontes e condições</summary>' + details + '</details>'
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
