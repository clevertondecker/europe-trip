"""Small presentation helpers shared by Resumo and Custos (UX136BC)."""
import streamlit as st
from formatting import eur
from ux44_finance_comparison_model import CATEGORIES, LABELS
from math import isfinite


def equivalent_amounts(summary,bases):
    if not summary or not summary.get("shared_categories") or set(summary.get("rows",{}))!=set(bases):
        return {}
    amounts={b:summary["rows"][b].get("shared_eur") for b in bases}
    return amounts if all(type(v) in (int,float) and isfinite(v) and v>=0 for v in amounts.values()) else {}


def scope_label(summary,bases):
    if not equivalent_amounts(summary,bases):
        return "Sem subtotal equivalente"
    if (summary.get("all_baskets_complete") and set(summary["shared_categories"])==set(CATEGORIES)
            and not summary.get("excluded_non_equivalent")):
        return "Cesta hipotética equivalente"
    return "Subtotal equivalente parcial"


def render_scope(summary,bases):
    if summary is None:
        st.caption("Prévia DATA47E indisponível. Não há conclusão sobre custos.")
        return
    included=summary["shared_categories"]
    omitted=[k for k in CATEGORIES if k not in included]
    st.caption("Incluídas: "+(", ".join(LABELS[k] for k in included) or "nenhuma")
               +" · Fora do subtotal: "+(", ".join(LABELS[k] for k in omitted) or "nenhuma")+".")
    if scope_label(summary,bases)!="Cesta hipotética equivalente":
        st.caption("Comparação parcial: despesas ausentes ou não equivalentes podem inverter a diferença. Não é custo completo.")
    if summary.get("excluded_non_equivalent"):
        st.caption("Moradia/contas não equivalentes: inclusões diferentes ou desconhecidas; valores individuais permanecem separados.")
    st.caption("Prévia DATA47E · "+summary["label"]+f' · {summary["dinners"]} jantares do casal. Não altera o orçamento oficial.')


def housing_range_text(sample):
    bounds=(sample or {}).get("stay_range_eur")
    if not bounds:
        return "Sem faixa pesquisada"
    low,high=bounds
    return eur(low,missing="Pendente") if low==high else eur(low,missing="Pendente")+" – "+eur(high,missing="Pendente")


def render_housing_value(summary,base,origins=None):
    sample=(summary or {}).get("housing_sensitivity",{}).get(base,{})
    st.markdown("**"+housing_range_text(sample)+"**")
    st.caption(f'{sample.get("count",0)} anúncio(s) qualificado(s) · aluguel para o período')
    value=(summary or {}).get("rows",{}).get(base,{}).get("housing_eur")
    if value is not None:
        basis=(origins or {}).get(base)
        label="manual" if basis=="manual_hypothesis" else "anúncio selecionado" if basis=="planning_estimate" else "selecionada"
        st.caption("Hipótese DATA47E · "+label+": "+eur(value,missing="Pendente"))
