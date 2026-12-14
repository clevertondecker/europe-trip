"""UX142: display canonical stay/shared groups, never reprice or redistribute."""
import streamlit as st
from data_model import money_brl
from budget_composition_model import PROVISION, MANUAL, HOUSING_ORIGINS
from financial_dashboard_model import ZERO, row_state
from formatting import brl, html_safe
from money_units import money_delta
from expense_disclosure_ui import expense_details, source_link, expense_row_markup, expense_subrow

STAY_KEYS = ("housing", "food", "transport", "outings")
SHARED_KEYS = ("flight", "other")
_LABELS = {"housing": "Moradia", "food": "Alimentação e consumo",
           "transport": "Transporte urbano", "outings": "Passeios europeus",
           "flight": "Passagens e deslocamentos aéreos",
           "other": "Instalação, seguro e demais despesas"}


def group_state(group):
    if group is None:
        return "unknown"
    if group.get("no_selection"):
        return "not_selected"
    rows = group["rows"]
    # FIN04A historical mode has a zero placeholder for outings with no prices.
    # The canonical group already flags this state; never promote it to free.
    if (group.get("key") == "outings" and group.get("missing") and
            group["amount_brl"] == ZERO and "A pesquisar" in group.get("states", ()) and
            not any(r.get("documented_free") for r in rows)):
        return "unknown"
    if rows and all(r.get("coverage") == "not_applicable" for r in rows):
        return "not_applicable"
    if not any(r["amount_brl"] is not None for r in rows):
        return "unknown"
    return "known"


def _group_pending(group, state):
    if state == "unknown":
        return True
    if state != "known":
        return False
    # Historical outings expose partial pricing via canonical states even when
    # the legacy row lacks coverage metadata.
    return group["missing"] or (group.get("key") == "outings" and
                                "Pesquisado parcialmente" in group.get("states", ()))


def stage_amount(projection, keys):
    if projection is None:
        return "Indisponível"
    groups = [projection["by_key"].get(key) for key in keys]
    states = [group_state(g) for g in groups]
    known = [g for g, state in zip(groups, states) if state == "known"]
    pending = any(_group_pending(g,state) for g, state in zip(groups, states))
    if not known:
        if pending:
            return "A pesquisar"
        return "Não selecionado" if "not_selected" in states else "Não aplicável"
    return money_brl(sum((g["amount_brl"] for g in known), ZERO)) + (" + pendências" if pending else "")


def _row_status(row, report):
    if row.get("coverage") == "not_applicable":
        return "Não aplicável"
    if row["amount_brl"] is None:
        return "A pesquisar"
    origin = row.get("decision_origin")
    if row.get("documented_free") and row["amount_brl"] == ZERO:
        return "Gratuidade documentada"
    if origin == "historical" or row["origin"] in (PROVISION, PROVISION+" reprecificada"):
        return "Provisão histórica"
    if origin == "manual" or row["origin"] == MANUAL:
        return "Hipótese manual"
    if origin == "adopted" or row["origin"] in (*HOUSING_ORIGINS.values(), "Hipótese de moradia adotada"):
        return "Hipótese adotada"
    state = row_state(row, report.get("price_state"))
    if origin == "automatic" and row.get("provenance") and row.get("evidence_kind") in (
            "estimate", "published_price", "quote"):
        state += " · referências pesquisadas"
    return state


def _status(group, report, key):
    state = group_state(group)
    adoption = report.get("adoption_status", {}).get(key, {})
    parts = []
    if adoption.get("state") == "review":
        parts.append("Hipótese incompatível · revisar")
    elif adoption.get("state") == "adopted":
        parts.append("Hipótese adotada")
    if state != "known":
        parts.append({"unknown":"A pesquisar", "not_applicable":"Não aplicável",
                      "not_selected":"Não selecionado"}[state])
    else:
        for row in group["rows"]:
            if row["amount_brl"] is None or row.get("coverage") == "not_applicable":
                continue
            parts.append(_row_status(row, report))
        if _group_pending(group,state):
            parts.append("Cobertura parcial")
        if group["amount_brl"] == ZERO and not any(r.get("documented_free") for r in group["rows"]):
            parts.append("Zero considerado")
        if key == "other" and any(r["key"].startswith("reference_") for r in group["rows"]):
            parts.append("Inclui valor agregado")
    if key == "housing" and report.get("housing_conditions_pending"):
        parts.append("Taxas e condições a validar")
    return " · ".join(dict.fromkeys(parts)) or "Origem a validar"


def _compact_group_status(item):
    """Short scan label; the complete status remains in the disclosure.

    Keep unknown, zero, adoption and material conditions distinct. Do not
    infer coverage or evidence from the monetary amount.
    """
    full = item["status"]
    # These exact phrases already encode origin and partial coverage. Only
    # redundant wording is shortened, never the underlying state.
    short = full.replace("Estimativa automática parcial · referências pesquisadas", "Estimativa parcial")
    short = short.replace("Estimativa automática · referências pesquisadas", "Estimativa pesquisada")
    short = short.replace("Pesquisado parcialmente · referências pesquisadas", "Pesquisa parcial")
    short = short.replace("Estimativa automática parcial", "Estimativa parcial")
    rows=(item.get("group") or {}).get("rows", ())
    missing=any(row.get("amount_brl") is None and row.get("coverage")!="not_applicable"
                for row in rows)
    if missing and "Cobertura parcial" in short:
        short = short.replace("Cobertura parcial", "Valores a pesquisar")
    elif "Estimativa parcial" in short or "Pesquisa parcial" in short:
        short = short.replace(" · Cobertura parcial", "")
    return " · ".join(dict.fromkeys(short.split(" · ")))


def stage_distribution(projection, report, keys):
    if projection is None:
        return None
    items = []
    for key in keys:
        group = projection["by_key"].get(key)
        state = group_state(group)
        value = group["amount_brl"] if state == "known" else None
        if group is not None:
            if sum((money_delta(r["amount_brl"]) for r in group["rows"]
                    if r["amount_brl"] is not None), ZERO) != group["amount_brl"]:
                raise ValueError("Rubrica não reconciliada")
        items.append({"key": key, "label": _LABELS[key], "group": group,
                      "value": value, "status": _status(group, report, key),
                      "state": state, "not_applicable": state == "not_applicable",
                      "pending": _group_pending(group,state)})
    items.sort(key=lambda i: (i["value"] is None, -abs(i["value"] or ZERO), i["label"]))
    values = [i["value"] for i in items if i["value"] is not None]
    return {"expenses": items, "scale": max((abs(v) for v in values), default=ZERO),
            "signed": any(v < ZERO for v in values),
            "subtotal": sum(values, ZERO) if values else None}


def _p(value):
    return '<p style="margin:6px 0;overflow-wrap:anywhere">' + html_safe(value) + '</p>'


def _outing_component(row):
    label = row.get("item") or row.get("kind") or "Parcela"
    parts = [html_safe(label)]
    if row.get("quantity") is not None:
        parts.append(html_safe("Quantidade: "+str(row["quantity"])))
    if row.get("amount_brl") is not None:
        parts.append(html_safe(brl(row["amount_brl"], missing="A pesquisar")))
    if row.get("known_eur") is not None:
        parts.append(html_safe(str(row.get("currency", ""))+" "+str(row["known_eur"])+" · referência"))
    if row.get("condition"):
        parts.append(html_safe(row["condition"]))
    reference = row.get("reference") or {}
    urls = [row.get("source_url"), reference.get("source_url")] + list(row.get("source_urls") or ())
    for url in dict.fromkeys(urls):
        link = source_link(url)
        if link:
            parts.append(link)
        elif url:
            parts.append(html_safe("Referência de origem: "+str(url)))
    return '<p style="margin:6px 0;overflow-wrap:anywhere">' + " · ".join(parts) + '</p>'


def outing_details(report, canonical):
    """Explain FIN10 using disjoint shared and destination amounts, never group totals twice."""
    destinations = report.get("destination_details") or {}
    groups = report.get("group_details") or {}
    if not destinations and not groups:
        return ""
    parts = []
    seen = set()
    invalid = False
    currency_only = False

    def check_breakdown(detail):
        nonlocal invalid, currency_only
        rows = detail.get("breakdown", ())
        if not rows:
            if detail.get("known_brl") not in (None,ZERO):
                invalid = True
            return
        if any(row.get("amount_brl") is None for row in rows):
            currency_only = True
            return
        if detail.get("known_brl") is None or sum(
                (money_delta(row["amount_brl"]) for row in rows),ZERO) != detail["known_brl"]:
            invalid = True

    def destination(d):
        check_breakdown(d)
        return (_p(d["name"]+" · parcelas do destino: "+brl(d.get("known_brl"), missing="A pesquisar")) +
                "".join(_outing_component(r) for r in d.get("breakdown", ())) +
                "".join(_p("Pendente: "+p) for p in d.get("pending", ())) +
                "".join(_p("Condição: "+p) for p in d.get("conditional", ())) +
                "".join(_p("Sem ingresso aplicável: "+p) for p in d.get("free_visits", ())))
    for gid, group in groups.items():
        members = group.get("scope", {}).get("destinations", ())
        shared = group.get("known_brl")
        specific = group.get("destination_known_brl")
        total = group.get("total_known_brl")
        check_breakdown(group)
        parts.append(_p(group.get("name", gid)+" · viagem agrupada ("+gid+")"))
        parts.append(_p("Compartilhado: "+brl(shared, missing="A pesquisar")+" · Destinos: "+brl(specific, missing="A pesquisar")+
                        " · Subtotal parcial do grupo: "+brl(total, missing="A pesquisar")))
        parts.extend(_outing_component(r) for r in group.get("breakdown", ()))
        # Missing legs are identified by the producer, not synthesized.
        for leg in group.get("legs", ()):
            if not leg.get("reference"):
                parts.append(_p("Trecho a verificar: "+leg["origin_id"]+" → "+leg["destination_id"]))
        parts.extend(_p("Pendente: "+p) for p in group.get("pending", ()))
        member_amounts = []
        for dest in members:
            if dest in seen or dest not in destinations:
                invalid = True
                continue
            seen.add(dest)
            detail = destinations[dest]
            if detail.get("group_id") != gid:
                invalid = True
            if detail.get("known_brl") is not None:
                member_amounts.append(money_delta(detail["known_brl"]))
            parts.append(destination(detail))
        expected = sum(member_amounts, ZERO) if member_amounts else None
        if specific != expected or total != (sum(member_amounts, shared or ZERO)
                                             if member_amounts or shared is not None else None):
            invalid = True
    for dest, detail in destinations.items():
        if dest not in seen:
            if detail.get("group_id"):
                invalid = True
            parts.append(destination(detail))
    known = [money_delta(d["known_brl"]) for d in (*destinations.values(), *groups.values())
             if d.get("known_brl") is not None]
    if invalid or canonical is None or sum(known, ZERO) != canonical:
        parts.append(_p("Detalhamento parcial ou incompatível com a rubrica; prevalece o valor do ledger."))
    elif currency_only:
        parts.append(_p("Alguns itens têm apenas referência em moeda original; a decomposição em reais não está demonstrada por item."))
    parts.append(_p("Detalhes explicativos: compartilhado e destinos já estão contemplados na rubrica quando reconciliados; não são despesas adicionais."))
    return "".join(parts)


def _group_details(item, report):
    group = item["group"]
    if group is None:
        return _p("Rubrica ausente no relatório; nenhum valor presumido.")
    parts = []
    status = report.get("adoption_status", {}).get(item["key"], {})
    if status.get("state") == "review":
        parts.append(_p(status.get("reason", "Hipótese precisa de revisão.")))
    if status.get("state") == "adopted" and status.get("name"):
        parts.append(_p(status["name"]))
    for row in group["rows"]:
        state = _row_status(row, report)
        if group.get("no_selection"):
            value = state = "Não selecionado"
        elif row.get("coverage") == "not_applicable":
            value = "Não aplicável"
        elif item["state"] == "unknown" and item["key"] == "outings":
            value = state = "A pesquisar"
        else:
            value = brl(row["amount_brl"], missing="A pesquisar")
        parts.append(expense_subrow(row["label"], value, state))
        if item["key"] == "outings" and (report.get("group_details") or report.get("destination_details")):
            if row.get("detail"):
                parts.append(_p(row["detail"]))
        else:
            evidence=expense_details({"row":row,"value":row["amount_brl"],
                                   "aggregate":row["key"].startswith("reference_")},
                                  link_embedded_sources=True,
                                  unit_labels={"month":"mês","30_nights":"30 noites",
                                               "weighted_stay_rent":"aluguel da estadia ponderado",
                                               "refundable_deposit":"caução reembolsável",
                                               "planning_deposit":"caução de planejamento",
                                               "person_main_dish":"prato principal por pessoa",
                                               "person_consumption":"consumo por pessoa"})
            if evidence:
                parts.append('<details class="ux144-evidence"><summary>Fontes e condições</summary>'+evidence+'</details>')
    if item["key"] == "outings" and not group.get("no_selection"):
        parts.append(outing_details(report, item["value"]))
    return "".join(parts)


def render_stage_distribution(projection, report, keys, *, custom, show_context=True):
    title = ("Para onde vai o dinheiro na temporada europeia?" if keys == STAY_KEYS
             else "Distribuição das despesas compartilhadas")
    st.markdown("##### "+title)
    if show_context:
        st.caption("Valores considerados na alternativa financeira" if custom else "Valores considerados no roteiro salvo")
    elif custom:
        # The two stage totals above refer to different ledgers; the bars
        # below represent the alternative, not the saved itinerary.
        st.caption("Distribuição da alternativa financeira")
    try:
        distribution = stage_distribution(projection, report or {}, keys)
    except ValueError:
        st.warning("Distribuição indisponível: valores não reconciliados.")
        return
    if distribution is None:
        st.caption("Distribuição indisponível.")
        return
    if distribution["scale"]:
        st.caption("Barras relativas à maior despesa conhecida; não representam cobertura integral.")
    for item in distribution["expenses"]:
        value = (brl(item["value"], missing="A pesquisar") if item["state"] == "known" else
                 {"unknown":"A pesquisar","not_selected":"Não selecionado","not_applicable":"Não aplicável"}[item["state"]])
        short = _compact_group_status(item)
        details = _group_details(item, report)
        if short != item["status"]:
            details = _p("Origem e cobertura: "+item["status"]) + details
        st.markdown(expense_row_markup({**item, "status":short}, distribution, value_label=value,
                    details=details, css_class="ux142-expense"),unsafe_allow_html=True)
    pending = [i["label"] for i in distribution["expenses"] if i["pending"]]
    if pending:
        st.caption("Despesas pendentes: "+", ".join(pending)+". Valores desconhecidos não somados.")
    if keys == STAY_KEYS:
        adjustments = projection["by_key"].get("reconciliation", {}).get("rows", ())
        if any(r["key"] == "covered_fees" and r["amount_brl"] for r in adjustments):
            st.caption("Moradia pelo valor bruto das rubricas. Taxas já provisionadas têm ajuste separado em Geral; não deduzidas novamente aqui.")


def deposit_label(projection, report):
    if projection is None:
        return "Indisponível"
    value = report.get("deposit_brl")
    if value is not None:
        return brl(value, missing="A pesquisar")
    if (report.get("stay_deposit_reference") or {}).get("coverage") == "not_applicable":
        return "Não aplicável"
    return "A pesquisar"
