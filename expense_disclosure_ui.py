"""Shared disclosure markup and evidence formatting; no financial classification."""
from urllib.parse import urlsplit
from data_model import money_brl
from financial_dashboard_model import ZERO
from financial_dashboard_ui import expense_bar
from formatting import html_safe
from money_units import money_delta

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


def source_link(url, label="Consultar fonte"):
    if not isinstance(url, str):
        return ""
    try:
        parsed = urlsplit(url)
    except ValueError:
        return ""
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return '<a href="' + html_safe(url) + '" target="_blank" rel="noopener noreferrer">' + html_safe(label) + '</a>'
    return ""


def expense_details(item, *, link_embedded_sources=False, unit_labels=None):
    row = item["row"]
    parts = []
    if item["aggregate"]:
        parts.append("O relatório considera um valor agregado; não há decomposição comprovada neste ledger.")
    for text in (row.get("origin"), row.get("detail"), row.get("source")):
        if text:
            if link_embedded_sources:
                # FIN03A includes an adopted property's URL as a delimited
                # segment of the detail. Preserve the rest of the evidence.
                parts.append(" · ".join(source_link(segment) or html_safe(segment)
                                        for segment in str(text).split(" · ")))
            else:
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
                    value = (unit_labels or {}).get(value, _UNITS.get(value, value))
                fields.append(html_safe(label) + ": " + html_safe(value))
        if entry.get("amount_brl") is not None:
            fields.append("Parcela: " + html_safe(money_brl(money_delta(entry["amount_brl"]))))
        source = entry.get("source_url")
        link = source_link(source)
        if link:
            fields.append(link)
        elif isinstance(source, str) and source.startswith("data/"):
            # This is an internal evidence identifier, not a public URL.
            # Preserve it without fetching or inventing a link.
            fields.append("Fonte interna: " + html_safe(source))
        elif isinstance(source, str) and source:
            fields.append("Referência de origem: " + html_safe(source))
        if fields:
            parts.append('<span style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:3px 12px;border-bottom:1px solid rgba(120,140,145,.2);padding:4px 0">'
                         + "".join('<span>'+field+'</span>' for field in fields) + "</span>")
    if row.get("provenance"):
        entries=row["provenance"]
        amounts=[money_delta(entry["amount_brl"]) for entry in entries if entry.get("amount_brl") is not None]
        if item["value"] is not None and (len(amounts)!=len(entries) or sum(amounts,ZERO)!=item["value"]):
            parts.append("Detalhamento parcial: as referências exibidas não decompõem integralmente a rubrica considerada.")
        parts.append("Referências explicam o valor da rubrica; não são despesas adicionais.")
    return "".join('<p style="margin:6px 0;overflow-wrap:anywhere">' + part + '</p>' for part in parts)


def expense_subrow(label, value_label, state):
    """Present a single ledger row; suppress only a literally redundant state."""
    state_markup = ('<span class="ux147-expense-subrow-state">' + html_safe(state) + '</span>'
                    if state and state != value_label else '')
    return ('<div class="ux147-expense-subrow"><span class="ux147-expense-subrow-label">'
            + html_safe(label) + '</span><span class="ux147-expense-subrow-value">'
            + html_safe(value_label) + '</span>' + state_markup + '</div>')


def expense_row_markup(item, distribution, *, value_label, details, css_class):
    value = item["value"]
    bar = ""
    if value is not None and not item["not_applicable"]:
        _, bar = expense_bar({"proportional": False, "bar_scale_brl": distribution["scale"],
                       "signed_bars": distribution["signed"], "total_brl": ZERO},
                      {"amount_brl": value, "no_selection": False, "missing": False})
    status = item["status"]
    status_markup = ('<span class="ux147-expense-status" style="display:block;margin-top:3px">'
                     + html_safe(status) + '</span>' if status and status != value_label else '')
    return ('<details class="' + html_safe(css_class) + '" style="border-bottom:1px solid rgba(120,140,145,.25);padding:6px 0;min-width:0;max-width:920px">'
            '<summary style="cursor:pointer;overflow-wrap:anywhere">'
            '<span style="display:inline-flex;width:calc(100% - 24px);justify-content:space-between;'
            'align-items:baseline;gap:4px 12px;flex-wrap:wrap;vertical-align:top">'
            '<strong>' + html_safe(item["label"]) + '</strong>'
            '<strong class="ux137f-money" style="font-variant-numeric:tabular-nums;white-space:nowrap">'
            + html_safe(value_label) + '</strong></span>'
            + status_markup + bar + '</summary><div style="font-size:.85em;padding:5px 10px;overflow-wrap:anywhere">'
            + details + '</div></details>')



# Compatibility for existing consumers of the original helpers.
_source_link = source_link
_details = expense_details
