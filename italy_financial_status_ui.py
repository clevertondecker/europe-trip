"""One Italy status presentation shared by budget, simulations and quotes."""
import streamlit as st
from data_model import money_brl
from italy_financial_status import italy_status,open_italy_plan


def render_italy_projection_status(report, *, key, show_amount=False, show_action=False, show_components=False, compact=False):
    if not report.get("available"):
        st.caption("Estimativa italiana indisponível.")
        return
    status=italy_status(report)
    if status["blocked"]:
        st.warning(status["title"]+". "+status["detail"])
        if show_action and status["can_open_plan"]:
            st.button("Definir / revisar roteiro italiano",key=key+"_plan",
                      on_click=open_italy_plan,args=(st.session_state,))
        return
    if not show_amount:
        return
    st.markdown("**Lua de mel — "+status["short"]+"**")
    total=status["amount_brl"]
    rows=status["rows"]
    if total is None and not rows:
        from financial_dashboard_model import dashboard_projection
        group=dashboard_projection(report)["by_key"].get("italy")
        if group:
            rows=group["rows"]
            if not (group["missing"] and not group["amount_brl"]):
                total=group["amount_brl"]
    amount_text="Valor considerado: "+(money_brl(total) if total is not None else "A pesquisar")
    margin_text=None
    if report.get("italy_contingency_brl"):
        margin_text=("Base fundamentada "+money_brl(report["italy_contingency_base_brl"])+
            f' · Margem de segurança de {report["italy_contingency_pct"]}%: '+
            money_brl(report["italy_contingency_brl"])+". Provisão, não preço pesquisado.")
    if compact:
        st.caption(amount_text+(" · "+margin_text if margin_text else ""))
    else:
        st.caption(amount_text)
        if margin_text:
            st.caption(margin_text)
    st.caption("Despesas ainda sem preço permanecem pendentes; nenhuma referência confirma disponibilidade em 2027.")
    if show_components and rows:
        st.dataframe([{"Despesa":r["label"],"Valor considerado":money_brl(r["amount_brl"]) if r["amount_brl"] is not None else
                      "Não aplicável" if r.get("coverage")=="not_applicable" else "A pesquisar",
                      "Origem":r["origin"],"Condições":r["detail"]} for r in rows],
                     hide_index=True,width="stretch")
        evidence=[(r["label"],p) for r in rows for p in r.get("provenance",[]) if p.get("source_url")]
        if evidence:
            with st.expander("Fontes e memória de cálculo italianas"):
                for label,p in evidence:
                    st.caption(label+" · "+str(p.get("reference_id",""))+" · "+str(p.get("source_url"))+
                               " · "+str(p.get("conditions","")))
