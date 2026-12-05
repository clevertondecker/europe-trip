"""FIN03B: adopt a compatible Italy hypothesis in the existing simulator only."""
from hashlib import sha256
import json
import streamlit as st
from formatting import eur, brl, REQUIRED
from italy_honeymoon_model import (load_honeymoon, italy_budget_preview, ticket_sample,
                                  ITALY_COST_INPUTS)
from unified_budget import italy_reference_amount

REMAINING_LABEL="Provisão para despesas italianas ainda não cobertas (€ total casal)"


def render_italy_budget_hypothesis(scenario, plan, fx, *, disabled=False):
    with st.expander("Etapa Itália · substituir a provisão histórica (opcional)"):
        if disabled:
            st.caption("Personalize a simulação para testar uma hipótese italiana. A referência oficial não muda.")
            return None
        days=plan["italy_days"]
        if days not in (10,11):
            st.warning("A pesquisa atual cobre 10 dias ou 11 dias com uma noite extra na costa. "
                       "Para esta duração, mantenha a verba histórica até existir uma distribuição compatível.")
            return None
        try:
            reference=italy_reference_amount(scenario)
            data=load_honeymoon()
        except (ValueError, KeyError, OSError) as exc:
            st.warning("Não foi possível identificar a referência italiana: "+str(exc))
            return None
        st.caption("Casal · referência selecionada "+scenario["label"]+" · Itália "+brl(reference,missing=REQUIRED)
                   +" · câmbio "+brl(fx,decimals=5,missing=REQUIRED)+"/€. "
                   "Adoção somente nesta simulação; não altera datas, roteiro, planilha ou reservas.")
        variants={s["id"]:s for s in data["scenarios"]}
        proposed=(plan.get("italy_proposal") or {}).get("variant")
        default=proposed if proposed in variants else "balanced"
        scope=sha256(json.dumps([plan["plan_id"],plan["revision"],plan["departure_date"],days],
                                ensure_ascii=False).encode()).hexdigest()[:16]
        variant=st.selectbox("Proposta italiana hipotética",list(variants),
                             index=list(variants).index(default),
                             format_func=lambda k:variants[k]["label"],
                             key="fin03b_variant_"+scope)
        selected=variants[variant]
        key="fin03b_"+scope+"_"+variant+"_"
        nights=selected["nights"]+int(days==11)
        st.caption(f"{days} dias / {nights} noites · Roma {selected['rome_nights']} · "
                   f"Costa {selected['coast_nights']+int(days==11)} ({selected['coast_base'].title()}) · "
                   f"Nápoles {selected['naples_nights']}. Proposta hipotética, não valida todas as visitas do roteiro.")
        sample=ticket_sample(data,variant)
        st.write("Bilhetes históricos selecionados: "+eur(sample["known_sample_subtotal_eur"],missing=REQUIRED)
                 +" para dois. Tarifas 2026, algumas promocionais, sem garantia para 2027.")
        for row in sample["items"]:
            st.caption(row["name"]+" · "+eur(row["couple_sample_eur"],missing=REQUIRED)
                       +" · "+row["status"]+" · "+row["url"])
        st.caption("Informe apenas custos que ainda não estão nos bilhetes acima. "
                   "Inclua taxas de hotel na hipótese de hospedagem se não cobertas em outra verba. "
                   "Não inclua voos, seguro, reserva global ou despesas já provisionadas em outras rubricas. "
                   "Campo vazio é desconhecido; zero é uma hipótese explícita.")
        values={}
        for field,label in ITALY_COST_INPUTS.items():
            if field=="naples_hotel_night" and selected["naples_nights"]==0:
                continue
            values[field]=st.number_input(label,min_value=0.,max_value=100000.,value=None,step=10.,
                                          key=key+field,placeholder="Desconhecido")
        remaining=st.number_input(REMAINING_LABEL,min_value=0.,max_value=100000.,value=None,
                                  step=50.,key=key+"remaining_allowance",placeholder="Desconhecido",
                                  help="Estimativa dos gastos locais ainda ausentes e variações de tarifas; "
                                       "não é outra reserva de emergência. Zero só se nenhuma parcela faltar.")
        preview=italy_budget_preview(data,variant,values,fx,italy_days=days,remaining_allowance_eur=remaining)
        labels={**ITALY_COST_INPUTS,"known_tickets":"Bilhetes pesquisados (2026)",
                "remaining_allowance":"Provisão restante"}
        labels.update(rome_hotel_night="Hospedagem Roma · estadia",
                      coast_hotel_night="Hospedagem Costa · estadia",
                      naples_hotel_night="Hospedagem Nápoles · estadia",
                      food_couple_per_day="Alimentação · etapa completa")
        st.dataframe([{"Categoria":labels[k],"Subtotal (€)":eur(v,missing="Desconhecido")}
                      for k,v in preview["components_eur"].items()],hide_index=True,width="stretch")
        if not preview["eligible"]:
            st.info("Subtotal parcial: "+eur(preview["manual_plus_known_reference_eur"],missing=REQUIRED)
                    +". A verba histórica permanece integralmente; faltam "
                    +", ".join(labels[k] for k in preview["missing_inputs"])+".")
            return None
        total=preview["replacement_brl"]
        st.write("Hipótese da etapa: **"+brl(total,missing=REQUIRED)+"** · variação sobre a referência: "
                 +brl(total-reference,missing=REQUIRED)+". Não é economia confirmada nem custo fechado.")
        st.warning("Verifique transportes terrestres, bagagens, último trecho ao aeroporto, "
                   "atividades opcionais, taxas e diferença entre tarifas históricas e 2027. "
                   "A provisão restante deve cobrir as despesas italianas não incluídas acima.")
        fingerprint=sha256(json.dumps([scope,variant,values,remaining,fx,scenario["id"],reference,
                                       preview["source_date"],sample["items"]],
                                      sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:24]
        if st.checkbox("Confirmo a abrangência desta hipótese e quero substituir somente a verba italiana nesta simulação",
                       key="fin03b_apply_"+fingerprint):
            st.info("Hipótese italiana adotada. Voos, seguro, reserva e demais rubricas continuam separados.")
            return preview
        return None
