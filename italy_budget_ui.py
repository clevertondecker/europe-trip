"""FIN03B: adopt a compatible Italy hypothesis in the existing simulator only."""
from hashlib import sha256
import json
import streamlit as st
from formatting import eur, brl, REQUIRED
from italy_honeymoon_model import (load_honeymoon, italy_budget_preview, ticket_sample,
                                  ITALY_COST_INPUTS, AIRPORT_TICKET_IDS,
                                  italy_confirmation_fingerprint,priced_visit_scope)
from unified_budget import italy_reference_amount

REMAINING_LABEL="Provisão para despesas italianas ainda não cobertas (€ total casal)"
SUPPORT_DRAFT="fin03b_support_draft"


def italy_session_scope(plan):
    # Opaque existing account token prevents cross-account reuse, even if
    # the same plan id happens to be restored.
    return sha256(json.dumps([st.session_state.get("rec03a_identity"),
                              plan["plan_id"],plan["revision"],plan["departure_date"],
                              plan["italy_days"],plan.get("italy_proposal"),
                              plan.get("flexible_visits",[])],ensure_ascii=False).encode()).hexdigest()[:16]


def offer_support_draft(plan,variant,values,preview):
    """Explicit one-way copy of manual EUR inputs; no FX, scope approval or total."""
    snapshot=preview.get("snapshot")
    adopted=plan.get("italy_proposal")
    compatible=plan["italy_days"]==preview["window"]["calendar_days"]
    if adopted is not None:
        actual=[v for v in plan.get("flexible_visits",[]) if v["stage"]=="Itália"]
        compatible=compatible and snapshot==adopted and (
            preview.get("priced_visit_scope")==priced_visit_scope(actual))
    elif snapshot is not None:
        # Flexible previews may select different activities even with the
        # original lodging counts. Adopt the exact scope before transferring.
        compatible=False
    if not compatible:
        st.caption("Adote a configuração italiana correspondente antes de transferir os valores.")
        return
    if any(v is not None and not 0<=v<=100000 for v in values.values()):
        st.caption("Revise os valores antes de transferir para a simulação financeira.")
        return
    if st.button("Disponibilizar estes valores em Orçamento → Simulações",key="fin03b_export_support"):
        st.session_state[SUPPORT_DRAFT]={"scope":italy_session_scope(plan),
                                         "variant":variant,"values":dict(values)}
        st.success("Valores disponíveis nesta sessão. Importe-os explicitamente na proposta correspondente; "
                   "nenhum valor foi aplicado ao orçamento.")


def _copy_support_inputs(scope,variant,key,fields):
    draft=st.session_state.get(SUPPORT_DRAFT)
    if not isinstance(draft,dict):
        return
    if draft.get("scope")!=scope:
        st.session_state.pop(SUPPORT_DRAFT,None)
        return
    if draft.get("variant")!=variant:
        st.caption("Há valores da tela de apoio para outra proposta; selecione a proposta correspondente para copiá-los.")
        return
    if st.button("Copiar valores manuais da tela de apoio",key=key+"import_support"):
        for field in fields:
            st.session_state[key+field]=draft["values"].get(field)
        # Import never constitutes adoption, even when amounts happen to match.
        for name in list(st.session_state.keys()):
            if isinstance(name,str) and name.startswith("fin03b_apply_"):
                st.session_state.pop(name,None)
        st.session_state.pop(SUPPORT_DRAFT,None)
        st.session_state["fin03b_revoke_core_approval"]=True
        st.caption("Valores copiados. Revise traslados, provisão restante e confirme novamente.")


def needs_exploratory_italy(plan, days):
    """Keep the existing FIN03B editor whenever its distribution is compatible."""
    snapshot = plan.get("italy_proposal")
    return (days != plan["italy_days"] or
            (snapshot is None and days not in (10, 11)) or
            (snapshot is not None and snapshot["days"] != days))


def exploratory_italy_plan(plan, data, days, variant, rome, naples, coast_base):
    """Build an unpersisted snapshot only for the financial editor."""
    from italy_honeymoon_model import flexible_proposal_snapshot
    if type(days) is not int or not 8 <= days <= 15:
        raise ValueError("Duração italiana exploratória inválida")
    snapshot = flexible_proposal_snapshot(data, variant, rome_nights=rome,
        coast_nights=days-1-rome-naples, naples_nights=naples,
        coast_base=coast_base, reset_editorial=True, simulation_only=True)
    return {**plan, "italy_days": days, "total_days": plan["total_days"]-plan["italy_days"]+days,
            "italy_proposal": snapshot}


def render_alternative_italy_budget(scenario, plan, fx, days, *, french_budget=None, expanded=False):
    """Explicit distribution and fresh consent; no saved itinerary edits."""
    from financial_quote_handoff import revoke_italy_approval
    try:
        data = load_honeymoon()
    except (ValueError, KeyError, OSError) as exc:
        revoke_italy_approval(st.session_state)
        st.warning("Pesquisa italiana indisponível: " + str(exc))
        return None
    variants = {s["id"]: s for s in data["scenarios"]}
    token = italy_session_scope(plan) + "_" + str(days)
    prefix = "fin05c_distribution_" + token
    saved = st.session_state.get("fin05c_distribution_draft", {})
    values = saved.get("values", {}) if saved.get("scope") == token else {}
    rendered = {}
    def tracked(widget, *args, **kwargs):
        key = kwargs["key"]
        if key not in st.session_state and key in values:
            st.session_state[key] = values[key]
        value = widget(*args, **kwargs)
        rendered[key] = value
        return value
    with st.expander("Configurar distribuição italiana alternativa",expanded=expanded):
        st.caption("Distribuição exclusivamente financeira. As visitas salvas são mantidas como cesta "
                   "de referência; revise sua viabilidade e custos não cobertos. Nenhuma data ou reserva será alterada.")
        variant = tracked(st.selectbox,"Estilo da alternativa italiana", list(variants),
            index=list(variants).index("balanced"), format_func=lambda k: variants[k]["label"], key=prefix+"_variant")
        selected = variants[variant]
        rome = tracked(st.number_input,"Noites em Roma (alternativa)", 1, days-2,
            min(selected["rome_nights"], days-2), 1, key=prefix+"_rome")
        max_naples = days-2-rome
        naples_key = prefix+"_naples"
        previous = st.session_state.get(naples_key, values.get(naples_key, min(selected["naples_nights"], max_naples)))
        if previous > max_naples:
            st.session_state[naples_key] = max_naples
        naples = tracked(st.number_input,"Noites em Nápoles (alternativa)", 0, max_naples,
            min(selected["naples_nights"], max_naples), 1, key=naples_key)
        bases = {b["id"]: b["label"] for b in data["coast_bases"]}
        coast = tracked(st.selectbox,"Base da costa (alternativa)", list(bases),
            index=list(bases).index(selected["coast_base"]), format_func=bases.get, key=prefix+"_coast")
        st.caption(f"{days-1-rome-naples} noites na costa; {days-1} noites no total.")
    if values and rendered != values:
        revoke_italy_approval(st.session_state)
    st.session_state["fin05c_distribution_draft"] = {"scope":token, "values":rendered}
    alternative = exploratory_italy_plan(plan, data, days, variant, rome, naples, coast)
    # Never transfer a FIN03B support draft for a saved plan into a financial alternative.
    return render_italy_budget_hypothesis(scenario, alternative, fx,
        french_budget=french_budget, exploratory=True, expanded=expanded)


def render_italy_budget_hypothesis(scenario, plan, fx, *, disabled=False, french_budget=None, exploratory=False, allow_current_adoption=False, expanded=False,
                                  projection_data=None, projection_live=False,
                                  projection_eur_fx=None, projection_chf_fx=None):
    scope=italy_session_scope(plan)
    draft_key="fin03b_core_draft"
    stored=st.session_state.get(draft_key,{})
    saved=stored.get("values",{}) if stored.get("scope")==scope else {}
    if expanded and not exploratory and not saved:
        from financial_adoption_model import decisions
        previous=decisions(st.session_state,plan).get("italy",{}).get("inputs",{})
        if previous:
            variant=previous["variant"]
            prefix="fin03b_"+scope+"_"+variant+"_"
            saved={"fin03b_variant_"+scope:variant,
                   **{prefix+k:float(v) for k,v in previous["values"].items() if v is not None},
                   **{prefix+"airport_"+k:v for k,v in previous["allocations"].items()},
                   prefix+"remaining_allowance":float(previous["remaining"])}
    rendered={}
    st.session_state[draft_key]={"scope":scope,"values":rendered}
    def tracked(widget,*args,**kwargs):
        key=kwargs["key"]
        if key not in st.session_state and key in saved:
            st.session_state[key]=saved[key]
        value=widget(*args,**kwargs)
        rendered[key]=value
        st.session_state[draft_key]={"scope":scope,"values":dict(rendered)}
        return value
    with st.expander("Editar hipótese de custos italianos",expanded=expanded):
        if expanded and not exploratory and not disabled:
            from financial_adoption_model import decisions
            prior=decisions(st.session_state,plan).get("italy",{}).get("inputs")
            if prior:
                fx=tracked(st.number_input,"Câmbio da hipótese italiana (R$/€)",min_value=0.01,max_value=1000.,
                           value=float(prior["fx"]),step=0.05,key="fin03b_review_fx_"+scope)
                st.caption("Câmbio próprio da hipótese italiana; não altera as demais rubricas.")
        if disabled:
            st.caption("Personalize a simulação para testar uma hipótese italiana. A referência oficial não muda.")
            return None
        days=plan["italy_days"]
        snapshot=plan.get("italy_proposal")
        if snapshot is not None and snapshot["days"]!=days:
            st.warning("A proposta salva diverge da duração atual. Revise e adote novamente a configuração italiana.")
            return None
        if snapshot is None and days not in (10,11):
            st.warning("A pesquisa atual cobre 10 dias ou 11 dias com uma noite extra na costa. "
                       "Para esta duração, mantenha a verba histórica até existir uma distribuição compatível.")
            return None
        try:
            reference=italy_reference_amount(scenario)
            data=load_honeymoon()
        except (ValueError, KeyError, OSError) as exc:
            st.warning("Não foi possível identificar a referência italiana: "+str(exc))
            return None
        st.caption("Casal · referência "+scenario["label"]+" · Itália "+brl(reference,missing=REQUIRED)
                   +" · câmbio "+brl(fx,decimals=5,missing=REQUIRED)+"/€. Personalizar é opcional: revise e confirme antes de aplicar à simulação ou ao roteiro salvo.")
        variants={s["id"]:s for s in data["scenarios"]}
        proposed=(plan.get("italy_proposal") or {}).get("variant")
        default=proposed if proposed in variants else "balanced"
        if snapshot is None:
            variant=tracked(st.selectbox,"Proposta italiana hipotética",list(variants),
                                 index=list(variants).index(default),
                                 format_func=lambda k:variants[k]["label"],
                                 key="fin03b_variant_"+scope)
            selected=variants[variant]
            nights=selected["nights"]+int(days==11)
            coast_nights=selected["coast_nights"]+int(days==11)
            coast_base=selected["coast_base"]
        else:
            variant=snapshot["variant"]
            selected=snapshot
            nights=snapshot["nights"]
            coast_nights=snapshot["coast_nights"]
            coast_base=snapshot["coast_base_proposed"]
            st.caption(("Distribuição exploratória: " if exploratory else "Configuração adotada no roteiro: ")+snapshot["label"])
        visits=[v for v in plan.get("flexible_visits",[]) if v["stage"]=="Itália"]
        if snapshot is not None:
            outside=[v["destination_id"] for v in visits
                     if v["destination_id"] not in snapshot["itinerary_place_ids"]]
            if outside:
                names={p["id"]:p["name"] for p in data["itinerary_places"]}
                st.caption("Visitas mantidas no roteiro, também consideradas nos custos: "+
                           ", ".join(names.get(x,x) for x in outside)+".")
        key="fin03b_"+scope+"_"+variant+"_"
        st.caption(f"{days} dias / {nights} noites · Roma {selected['rome_nights']} · "
                   f"Costa {coast_nights} ({coast_base.title()}) · "
                   f"Nápoles {selected['naples_nights']}. Hipótese, sem validar reservas.")
        sample=ticket_sample(data,variant,snapshot=snapshot,visits=visits)
        fields=[f for f in ITALY_COST_INPUTS if f!="naples_hotel_night" or selected["naples_nights"]>0]
        if not exploratory:
            _copy_support_inputs(scope,variant,key,fields)
        # Restore manual values before ITA03 may overwrite them explicitly.
        # An import/copy that clears approvals must not restore a saved approval.
        for field in (*fields,"remaining_allowance"):
            name=key+field
            if name not in st.session_state and name in saved:
                st.session_state[name]=saved[name]
        try:
            from italy_housing_ui import (render_housing_inputs,render_base_comparison,
                                          render_duration_comparison,render_exit_comparison,
                                          render_comparison_airports)
        except (ImportError,ValueError,OSError) as exc:
            st.warning("Pesquisa de hospedagem indisponível; você ainda pode informar os custos manualmente: "+str(exc))
            # Do not silently restore an approval when the supporting editor
            # cannot revalidate the copied evidence.
            for name in list(st.session_state):
                if isinstance(name,str) and name.startswith("fin03b_apply_"):
                    st.session_state.pop(name,None)
            st.session_state["fin03b_revoke_core_approval"]=True
            render_housing_inputs=render_base_comparison=render_duration_comparison=render_exit_comparison=None
        distribution={"days":days,"rome_nights":selected["rome_nights"],
                      "coast_nights":coast_nights,"naples_nights":selected["naples_nights"],
                      "coast_base_proposed":coast_base}
        housing_draft_changed=render_housing_inputs(plan,distribution,key,fields,simulation_only=exploratory) if render_housing_inputs else False
        if st.session_state.pop("fin03b_revoke_core_approval",False) or housing_draft_changed:
            saved={k:v for k,v in saved.items() if not k.startswith("fin03b_apply_")}
        if snapshot is not None and not exploratory:
            from italy_financial_projection import fin03b_reference_inputs
            if st.button("Preencher campos vazios com referências do roteiro",key=key+"fill_researched"):
                suggested=fin03b_reference_inputs(plan,fx,honeymoon=data)
                copied=0
                for field,value in suggested.items():
                    if field in fields and st.session_state.get(key+field) is None:
                        st.session_state[key+field]=value
                        copied+=1
                if copied:
                    from financial_quote_handoff import revoke_italy_approval
                    revoke_italy_approval(st.session_state)
                    saved={k:v for k,v in saved.items() if not k.startswith("fin03b_apply_")}
                    housing_draft_changed=True
                    st.success(f"{copied} campos preenchidos para revisão, sem alterar o orçamento.")
                else:
                    st.info("Nenhum campo vazio com referência compatível.")
            st.caption("Diárias médias de hospedagem sem taxas e alimentação média do casal, a partir da pesquisa atual. "
                       "Revise as inclusões e os cafés; traslados, taxas, demais gastos e ingressos complementares continuam sujeitos à confirmação.")
        allocations={}
        st.markdown("**Traslados e demais custos**")
        st.caption("Informe em qual rubrica cada traslado está incluído. Atribuir a Passagens é sua declaração de cobertura, não uma validação automática da verba aérea. Não conte a mesma despesa duas vezes.")
        for row in sample["items"]:
            if row["id"] not in AIRPORT_TICKET_IDS:
                continue
            st.caption(row["name"]+" · "+eur(row["couple_sample_eur"],missing=REQUIRED)+" para o casal (referência, não cotação).")
            allocations[row["id"]]=tracked(st.radio,row["name"]+" · onde contabilizar?",
                ("italy","airfare"),index=None,key=key+"airport_"+row["id"],
                format_func=lambda v:{"italy":"Na Itália (não está nas passagens)",
                                      "airfare":"Já contemplado em Passagens; excluir da Itália"}[v])
        st.caption("Inclua taxas de hotel somente se não estiverem em outra verba. Não some voos, seguro ou reserva global. Campo vazio = desconhecido; zero = hipótese explícita.")
        st.markdown("**Valores a revisar antes de aplicar**")
        values={}
        for field,label in ITALY_COST_INPUTS.items():
            if field=="naples_hotel_night" and selected["naples_nights"]==0:
                continue
            values[field]=tracked(st.number_input,label,min_value=0.,max_value=100000.,value=None,step=10.,
                                          key=key+field,placeholder="Desconhecido")
        remaining=tracked(st.number_input,REMAINING_LABEL,min_value=0.,max_value=100000.,value=None,
                                  step=50.,key=key+"remaining_allowance",placeholder="Desconhecido",
                                  help="Estimativa dos gastos locais ainda ausentes e variações de tarifas; "
                                       "não é outra reserva de emergência. Zero só se nenhuma parcela faltar.")
        preview=italy_budget_preview(data,variant,values,fx,italy_days=days,
                                     remaining_allowance_eur=remaining,airport_allocations=allocations,
                                     snapshot=snapshot,visits=visits)
        if render_base_comparison and not exploratory:
            comparison_allocations=render_comparison_airports(data,allocations,key)
            render_base_comparison(data,variant,distribution,values,remaining,comparison_allocations,visits,fx,key)
            render_duration_comparison(data,variant,distribution,values,remaining,comparison_allocations,visits,fx,key,plan,scenario,french_budget,
                projection_data=projection_data,projection_live=projection_live,
                projection_eur_fx=projection_eur_fx,projection_chf_fx=projection_chf_fx)
            render_exit_comparison(distribution,key)
        labels={**ITALY_COST_INPUTS,"known_tickets":"Bilhetes atribuídos à Itália (referências publicadas)",
                "remaining_allowance":"Provisão restante","airport_scope":"atribuição dos traslados de aeroporto"}
        labels.update(rome_hotel_night="Hospedagem Roma · estadia",
                      coast_hotel_night="Hospedagem Costa · estadia",
                      naples_hotel_night="Hospedagem Nápoles · estadia",
                      food_couple_per_day="Alimentação · etapa completa")
        st.caption("Prévia dos campos em edição; somente a confirmação válida atualiza a alternativa financeira.")
        st.dataframe([{"Categoria":labels[k],"Subtotal (€)":eur(v,missing="Desconhecido")}
                      for k,v in preview["components_eur"].items()],hide_index=True,width="stretch")
        if preview["airfare_covered_sample_eur"]:
            st.caption("Amostra de traslados excluída da Itália por declaração de cobertura em Passagens: "
                       +eur(preview["airfare_covered_sample_eur"],missing=REQUIRED)+
                       ". A verba aérea existente permanece inalterada.")
        st.markdown("**Cobertura a revisar para esta proposta**")
        for item in preview["coverage_items"]:
            st.caption("• "+item)
        st.caption("As lacunas precisam estar cobertas pelos valores manuais ou pela provisão restante, "
                   "ou ser explicitamente excluídas quando opcionais. Não é necessário lançar a mesma despesa em dois campos.")
        with st.expander("Referências de bilhetes e fontes (amostras, não despesas adicionais)"):
            st.write("Referências de bilhetes selecionadas: "+eur(sample["known_sample_subtotal_eur"],missing=REQUIRED)
                     +" para dois. Tarifas históricas e grades publicadas para 2027, algumas promocionais, sem garantia para a data.")
            from urllib.parse import urlsplit
            for title,is_activity in (("Transporte terrestre e ferries",False),("Ingressos e atividades",True)):
                st.markdown("**"+title+"**")
                for row in sample["items"]:
                    if (row["unit"]=="person_ticket")!=is_activity:
                        continue
                    st.caption(row["name"]+" · "+eur(row["couple_sample_eur"],missing=REQUIRED)
                               +" · "+row["status"])
                    url=row["url"]
                    if urlsplit(url).scheme in ("http","https") and urlsplit(url).netloc:
                        st.markdown("[Consultar fonte]("+url+")")
        if exploratory:
            from italy_housing_model import comparison_calendar_conflicts
            from financial_quote_handoff import revoke_italy_approval
            conflicts = comparison_calendar_conflicts(snapshot, visits, plan["departure_date"])
            if conflicts:
                revoke_italy_approval(st.session_state)
                st.warning("Conflitos de calendário: " + "; ".join(conflicts) +
                           ". Ajuste a duração ou a distribuição da alternativa; a provisão histórica "
                           "permanece até resolver os conflitos. Nenhuma visita salva foi alterada.")
                return None
        if not preview["eligible"]:
            st.info("Subtotal parcial: "+eur(preview["manual_plus_known_reference_eur"],missing=REQUIRED)
                    +". A verba histórica permanece integralmente; faltam "
                    +", ".join(labels[k] for k in preview["missing_inputs"])+".")
            return None
        if housing_draft_changed:
            st.info("Revise os valores alterados antes de confirmar novamente os custos da Itália.")
            return None
        total=preview["replacement_brl"]
        st.write("Hipótese da etapa: **"+brl(total,missing=REQUIRED)+"** · variação sobre a referência: "
                 +brl(total-reference,missing=REQUIRED)+". Não é economia confirmada nem custo fechado.")
        st.warning("Verifique transportes terrestres, bagagens, último trecho ao aeroporto, "
                   "atividades opcionais, taxas e diferença entre tarifas históricas e 2027. "
                   "A provisão restante deve cobrir as despesas italianas não incluídas acima.")
        if remaining==0:
            st.warning("Provisão restante zero é uma hipótese explícita: confirme que todas as despesas "
                       "necessárias listadas estão nos outros valores e que as opcionais excluídas não serão realizadas.")
        fingerprint=italy_confirmation_fingerprint(scope,scenario,reference,values,remaining,preview,sample)
        if tracked(st.checkbox,"Revisei cada pendência acima: custos necessários cobertos, opcionais excluídos quando não planejados, "
                       "sem sobreposição com Passagens ou outras rubricas. Substituir somente a verba italiana nesta simulação",
                       key="fin03b_apply_"+fingerprint):
            st.info("Hipótese italiana adotada. Voos, seguro, reserva e demais rubricas continuam separados.")
            if allow_current_adoption and not exploratory:
                from financial_adoption_model import adopt_italy
                st.caption("A adoção atualiza a verba italiana no orçamento da viagem nesta sessão. Não é contratação.")
                if st.button("Adotar Itália no orçamento da viagem", key="fin06b_italy_" + fingerprint):
                    try:
                        adopt_italy(st.session_state, plan, {
                            "snapshot": snapshot, "days": days, "visits": visits,
                            "variant": variant, "values": values, "fx": fx,
                            "remaining": remaining, "allocations": allocations,
                        })
                    except ValueError as exc:
                        st.warning(str(exc))
                    else:
                        st.success("Hipótese italiana adotada no orçamento atual: "+brl(total,missing=REQUIRED)+
                                   ". Diferença para a provisão histórica: "+brl(total-reference,missing=REQUIRED)+".")
            return preview
        return None
