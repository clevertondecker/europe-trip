"""UX141: read-only presentation of the already reconciled Italian group."""
from urllib.parse import urlsplit

import streamlit as st
from data_model import money_brl
from financial_dashboard_model import ZERO
from financial_dashboard_ui import _bar
from formatting import html_safe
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


_UNITS = {
    "couple_night": "noite para o casal",
    "person_night": "noite por pessoa",
    "couple_stay": "estadia do casal",
    "couple_day": "dia para o casal",
    "person_ticket": "bilhete por pessoa",
    "couple_ticket": "bilhete para o casal",
    "vehicle_oneway": "veículo por trecho",
    "public_access": "acesso público",
    "person": "pessoa",
    "couple": "casal",
    "boat": "barco",
    "night": "noite",
    "quantified_subtotal": "subtotal quantificado",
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


def _source_link(url, label="Consultar fonte"):
    if not isinstance(url, str):
        return ""
    try:
        parsed = urlsplit(url)
    except ValueError:
        return ""
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return '<a href="' + html_safe(url) + '" target="_blank" rel="noopener noreferrer">' + html_safe(label) + '</a>'
    return ""


def _details(item):
    row = item["row"]
    parts = []
    if item["aggregate"]:
        parts.append("O relatório considera um valor agregado; não há decomposição comprovada neste ledger.")
    for text in (row.get("origin"), row.get("detail"), row.get("source")):
        if text:
            parts.append(html_safe(text))
    for entry in row.get("provenance") or ():
        fields = []
        for key, label in (("reference_id", "Referência"), ("quantity", "Quantidade"),
                           ("unit", "Unidade"), ("unit_amount", "Preço unitário"),
                           ("currency", "Moeda"), ("fx", "Câmbio"), ("period", "Período"),
                           ("checked_at", "Consulta"), ("conditions", "Condições")):
            if entry.get(key) is not None:
                value = entry[key]
                if key == "unit":
                    value = _UNITS.get(value, value)
                fields.append(html_safe(label) + ": " + html_safe(value))
        if entry.get("amount_brl") is not None:
            fields.append("Parcela: " + html_safe(money_brl(money_delta(entry["amount_brl"]))))
        source = entry.get("source_url")
        link = _source_link(source)
        if link:
            fields.append(link)
        elif isinstance(source, str) and source.startswith("data/"):
            # This is an internal evidence identifier, not a public URL.
            # Preserve it without fetching or inventing a link.
            fields.append("Fonte interna: " + html_safe(source))
        elif isinstance(source, str) and source:
            fields.append("Referência de origem: " + html_safe(source))
        if fields:
            parts.append(" · ".join(fields))
    if row.get("provenance"):
        entries=row["provenance"]
        amounts=[money_delta(entry["amount_brl"]) for entry in entries if entry.get("amount_brl") is not None]
        if item["value"] is not None and (len(amounts)!=len(entries) or sum(amounts,ZERO)!=item["value"]):
            parts.append("Detalhamento parcial: as referências exibidas não decompõem integralmente a rubrica considerada.")
        parts.append("Referências explicam o valor da rubrica; não são despesas adicionais.")
    return "".join('<p style="margin:6px 0;overflow-wrap:anywhere">' + part + '</p>' for part in parts)


def _row_markup(item, distribution):
    value = item["value"]
    bar = ""
    if value is not None and not item["not_applicable"]:
        _, bar = _bar({"proportional": False, "bar_scale_brl": distribution["scale"],
                       "signed_bars": distribution["signed"], "total_brl": ZERO},
                      {"amount_brl": value, "no_selection": False, "missing": False})
    return ('<details class="ux141-expense" style="border-bottom:1px solid rgba(120,140,145,.25);padding:6px 0;min-width:0">'
            '<summary style="cursor:pointer;overflow-wrap:anywhere">'
            '<span style="display:inline-flex;width:calc(100% - 24px);justify-content:space-between;'
            'align-items:baseline;gap:4px 12px;flex-wrap:wrap;vertical-align:top">'
            '<strong>' + html_safe(item["label"]) + '</strong>'
            '<strong class="ux137f-money" style="font-variant-numeric:tabular-nums;white-space:nowrap">'
            + html_safe(_value_label(item)) + '</strong></span>'
            '<span style="display:block;font-size:.85em;margin-top:3px">' + html_safe(item["status"]) + '</span>'
            + bar + '</summary><div style="font-size:.85em;padding:5px 10px;overflow-wrap:anywhere">'
            + _details(item) + '</div></details>')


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
        st.markdown(_row_markup(item, distribution), unsafe_allow_html=True)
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
