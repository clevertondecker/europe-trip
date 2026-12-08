"""DATA51C3 presentation of the live selected logistics scope."""
import streamlit as st
from formatting import html_safe as safe
from rail_reference_projection_model import format_minutes
from evidence_validation import is_https_url
from ux97_comparison_visual_ui import destination_country_label

EFFORT = {"low":"Baixo esforço","moderate":"Moderado","high":"Elevado",
          "consider_overnight":"Considerar pernoite"}
SEMANTICS = {"minimum":"mínimo","sample":"amostra","option":"opção publicada","unknown":"semântica incerta"}
ROLE = {"outbound":"Ida","inbound":"Retorno","roundtrip":"Ida + retorno"}
COLORS = {"low":"#16803d","moderate":"#827213","high":"#a65c08","consider_overnight":"#a44c30"}
OMISSIONS = {"local_access":"acesso local em alguma base","missing_direction":"sentido ausente",
             "not_quantitatively_comparable":"referências não equivalentes",
             "mixed_semantics":"semânticas diferentes","internal_roundtrip_incompatible":"ida/retorno incompatíveis",
             "different_semantic_stratum":"outro tipo de referência"}


def _direction_label(d):
    if d["state"]!="classified":
        return "Contexto insuficiente" if d["state"]=="context_insufficient" else "Sem tempo pesquisado"
    label = f'{format_minutes(d["minutes"])} · {SEMANTICS[d["semantics"]]}'
    return label


def _direction_html(d,role):
    label = safe(_direction_label(d))
    if d["state"]!="classified":
        return f'<div><small>{ROLE[role]} · {label}</small></div>'
    effort = d["effort"]
    warning = " · referências divergentes" if "material_context_divergence" in d["alerts"] else ""
    # Color supplements the text and is never a winner/loser indicator.
    return (f'<div><small>{ROLE[role]}</small> <strong>{label}</strong>'
            f'<div style="color:{COLORS[effort]}"><small>{safe(EFFORT[effort]+warning)}</small></div></div>')


def practical_matrix_html(projection,names):
    bases=projection["base_ids"]
    cells={(r["base_id"],c["destination_id"]):c for r in projection["rows"] for c in r["destinations"]}
    expected={(b,d["id"]) for b in bases for d in projection["destinations"]}
    if set(cells)!=expected:
        raise ValueError("Matriz prática incompleta")
    headers="".join(f'<th scope="col">{safe(names[b])}</th>' for b in bases)
    body=[]
    for dest in projection["destinations"]:
        star=('<span class="ux97-star" aria-label="Imperdível">★ </span>'
              if dest["priority"]=="must_visit" else "")
        label=destination_country_label(dest["name"],dest.get("country"))
        columns=[]
        for base in bases:
            c=cells[base,dest["id"]]
            if c["state"]=="local":
                content="Acesso local pendente"
            else:
                content=_direction_html(c["outbound"],"outbound")+_direction_html(c["inbound"],"inbound")
                if c["state"]=="two_directions_incompatible":
                    content+='<small>Sentidos não equivalentes</small>'
                elif c["state"]=="bilateral_approximate" and c["effort"] is None:
                    content+='<small>Classe conjunta indeterminada</small>'
            columns.append(f'<td><div class="ux97-cell">{content}</div></td>')
        body.append(f'<tr><th scope="row" class="ux97-destination">{star}{safe(label)}</th>'+''.join(columns)+'</tr>')
    return ('<div class="ux97-panel"><div class="ux97-section-title">Esforço por destino</div>'
            '<div class="ux97-scroll" role="region" tabindex="0" aria-label="Matriz de esforço por sentido">'
            f'<table class="ux97-table data51c3-table" style="min-width:{max(520,160+190*len(bases))}px">'
            '<thead><tr><th scope="col">Destino</th>'+headers+'</tr></thead><tbody>'+''.join(body)+
            '</tbody></table></div><p class="ux97-footnote">★ Imperdível · referências por sentido, não horários reais. '
            'Pernoite a considerar não significa obrigatório. Ausência de tempo não significa inviabilidade.</p></div>')


def _peer_examples(projection,base,priorities):
    advantages,limitations=[],[]
    for c in projection["comparisons"]:
        if base not in (c["left"],c["right"]):
            continue
        side="left" if c["left"]==base else "right"
        other="right" if side=="left" else "left"
        peer=c[other]
        for d in c[side+"_advantages"]:
            advantages.append({**d,"peer":peer})
        for d in c[other+"_advantages"]:
            limitations.append({**d,"peer":peer})
    # Prioritize mandatory destinations; then use largest documented contrast,
    # not a score. One example per destination to avoid redundant claims.
    def top(items):
        ordered=sorted(items,key=lambda d:(priorities[d["destination_id"]]!="must_visit",
                           -abs(d["delta_minutes"]),d["destination_id"],d["role"],d["peer"]))
        result={}
        for d in ordered:
            result.setdefault(d["destination_id"],d)
        return list(result.values())[:2]
    return top(advantages),top(limitations)


def _profile(projection,row,names,dest_names,priorities):
    base=row["base_id"]
    local=[dest_names[c["destination_id"]] for c in row["destinations"] if c["state"]=="local"]
    missing=[dest_names[c["destination_id"]] for c in row["destinations"]
             if c["mandatory"] and c["state"]!="local" and c["inbound"]["state"]!="classified"]
    long=[dest_names[c["destination_id"]] for c in row["destinations"]
          if c["state"]!="local" and any(c[r]["effort"]=="consider_overnight"
             and "material_context_divergence" not in c[r]["alerts"] for r in ("outbound","inbound"))]
    n=row["coverage"]["nonlocal"]
    outbound=sum(c["state"]!="local" and c["outbound"]["state"]=="classified" for c in row["destinations"])
    inbound=sum(c["state"]!="local" and c["inbound"]["state"]=="classified" for c in row["destinations"])
    adv,limits=_peer_examples(projection,base,priorities)
    with st.container(border=True):
        st.markdown("**"+names[base]+"**")
        st.caption(f"Ida: {outbound}/{n} · retorno: {inbound}/{n} destinos não locais")
        low=sum(c["state"]!="local" and c["outbound"]["effort"]=="low"
                and "material_context_divergence" not in c["outbound"]["alerts"] for c in row["destinations"])
        st.caption(f"{low}/{n} destinos não locais com referência de ida de baixo esforço.")
        def example(d,better):
            verb="menor" if better else "maior"
            return (f'{dest_names[d["destination_id"]]} · {ROLE[d["role"]].lower()}: referência '
                    f'{format_minutes(abs(d["delta_minutes"]))} {verb} que {names[d["peer"]]} '
                    f'({SEMANTICS[d["semantics"]]}).')
        if adv:
            st.markdown("**Vantagens documentadas**")
            for d in adv:
                st.write(example(d,True))
        if limits:
            st.markdown("**Contrapartidas**")
            for d in limits:
                st.write(example(d,False))
        if not adv and not limits:
            st.caption("Sem diferença quantitativa material demonstrada neste escopo.")
        if local:
            st.caption("Local: "+", ".join(local))
        if long:
            st.caption("Considerar pernoite: "+", ".join(long))
        if missing:
            st.caption("Retorno imperdível ainda não avaliado: "+", ".join(missing))


def _render_basket(projection,names,dest_names):
    st.markdown("#### Esforço acumulado em destinos equivalentes")
    eligible=[b for b in projection["baskets"] if b["display_total"]]
    if not eligible:
        st.info("Não há cesta homogênea com ao menos dois destinos comparáveis entre todas as bases. Consulte os trajetos individualmente.")
        return
    # Prefer a bilateral basket when one exists; otherwise only outbound.
    preferred="roundtrip" if any(b["role"]=="roundtrip" for b in eligible) else "outbound"
    candidates=[b for b in eligible if b["role"]==preferred]
    basket=max(candidates,key=lambda b:len(b["destination_ids"]))
    label=SEMANTICS[basket["semantics"]]
    st.caption(f'{ROLE[basket["role"]]} · soma indicativa de referências ({label}) · '
               f'{len(basket["destination_ids"])}/{basket["scope_count"]} destinos comuns. Não é tempo típico nem duração da temporada.')
    st.write("Incluídos: "+", ".join(dest_names[d] for d in basket["destination_ids"]))
    maximum=max(basket["totals"].values())
    for base,minutes in basket["totals"].items():
        st.progress(minutes/maximum,text=f'{names[base]} · {format_minutes(minutes)}')
    if basket["mandatory_omitted"]:
        st.caption("Imperdíveis fora da soma: "+", ".join(dest_names[d] for d in basket["mandatory_omitted"]))
    if basket["omitted"]:
        with st.expander("Por que outros destinos não entram na soma?",expanded=False):
            for d,reason in basket["omitted"].items():
                st.write(dest_names[d]+": "+OMISSIONS[reason])
    if len(eligible)>1:
        with st.expander("Outras cestas homogêneas disponíveis",expanded=False):
            for b in eligible:
                if b is basket:
                    continue
                st.caption(ROLE[b["role"]]+" · "+SEMANTICS[b["semantics"]]+f' · {len(b["destination_ids"])}/{b["scope_count"]} destinos · '+
                           ", ".join(dest_names[d] for d in b["destination_ids"]))
                if b["mandatory_omitted"]:
                    st.caption("Imperdíveis fora desta soma: "+", ".join(dest_names[d] for d in b["mandatory_omitted"]))
                st.write(" · ".join(names[k]+": "+format_minutes(v) for k,v in b["totals"].items()))
    st.caption("Cada destino representa uma visita independente. Não inclui última milha, combinações de passeios ou horários futuros.")


def _render_sources(projection,names,dest_names):
    with st.expander("Fontes de ida e retorno, contrastes e incerteza",expanded=False):
        # No new persistent selection; Streamlit reconciles this widget on
        # scope change through its identity.
        chosen=st.selectbox("Destino para consultar esforço",list(dest_names),
                            format_func=dest_names.__getitem__)
        for row in projection["rows"]:
            c=next(x for x in row["destinations"] if x["destination_id"]==chosen)
            st.markdown("**"+names[row["base_id"]]+"**")
            if c["state"]=="local":
                st.caption("Acesso urbano a verificar.")
                continue
            for role in ("outbound","inbound"):
                d=c[role]
                ref=d["reference"]
                st.write(ROLE[role]+": "+_direction_label(d))
                stations=[ref.get("origin_station"),ref.get("destination_station")]
                if all(stations):
                    st.caption(" → ".join(stations))
                for label,value in (("Modalidade",ref.get("mode")),("Data do serviço",ref.get("service_date")),
                                    ("Consulta",ref.get("checked_at")),("Baldeações",d["details"].get("transfers"))):
                    if value is not None:
                        st.caption(label+": "+str(value))
                if d["details"].get("notes"):
                    st.caption(d["details"]["notes"])
                if "material_context_divergence" in d["alerts"]:
                    st.caption("Referências divergentes: não usar como uma duração típica.")
                if "crosscheck_pending" in d["alerts"]:
                    st.caption("Confirmação cruzada pendente.")
                if "shared_feed_not_independent" in d["alerts"]:
                    st.caption("Fontes com feed compartilhado não são confirmações independentes.")
                if "weekday_sample_not_weekend_proof" in d["alerts"]:
                    st.caption("Amostra de dia útil; serviço de fim de semana não confirmado.")
                if "integral_option_check_last_mile" in d["alerts"]:
                    st.caption("Opção integral; verificar acesso local.")
                if "station_identity_incomplete" in d["alerts"] or "scope_unresolved" in d["alerts"]:
                    st.caption("Escopo/estações não completamente documentados.")
                label_prefix=names[row["base_id"]]+" · "+ROLE[role].lower()
                seen=set()
                if is_https_url(ref.get("source_url")):
                    st.link_button(label_prefix+" · fonte selecionada",ref["source_url"])
                    seen.add(ref["source_url"])
                for observation in d["context"]:
                    x=observation["observation"]
                    st.caption("Contexto não selecionado: "+format_minutes(x["duration_min"])+" · "+str(x.get("notes") or observation["reason"]))
                    url=x.get("source_url")
                    if is_https_url(url) and url not in seen:
                        st.link_button(label_prefix+" · contexto "+str(len(seen)+1),url)
                        seen.add(url)
                for url in ref.get("documentary_sources",[]):
                    if url not in seen and is_https_url(url):
                        st.link_button(label_prefix+" · documento "+str(len(seen)+1),url)
                        seen.add(url)
        contrasts=[]
        for c in projection["comparisons"]:
            for d in c["qualitative_contrasts"]:
                if d["destination_id"]==chosen:
                    contrasts.append(names[c["left"]]+" × "+names[c["right"]]+" · "+ROLE[d["role"]]+": "+
                                     EFFORT[d["left_effort"]]+" / "+EFFORT[d["right_effort"]])
        if contrasts:
            st.caption("Contrastes qualitativos (sem diferença numérica comparável):")
            for line in contrasts:
                st.write(line)
        comparisons=[x for x in projection["comparisons"] if x["common_directions"]]
        st.caption("Comparações por ocorrência e sentido: "+
                   f'{sum(x["quantitative_directions"] for x in comparisons)} quantitativas · '
                   f'{sum(x["qualitative_directions"] for x in comparisons)} qualitativas · '
                   f'{sum(x["descriptive_directions"] for x in comparisons)} apenas descritivas.')
        total=sum(len(c["stable_duration_advantages"]) for c in projection["stability"])
        bilateral=sum(len(c["lost_by_scenario"]["bilateral_only"]) for c in projection["stability"])
        samples=sum(len(c["lost_by_scenario"]["without_samples"]) for c in projection["stability"])
        st.caption(f'{total} diferenças materiais sob limites de classe ±30 min; '
                   f'{total-bilateral} mantidas no filtro bilateral e {total-samples} sem amostras/opções. '
                   'São ocorrências de comparações, não destinos únicos ou ranking.')


def render_practical_logistics(projection,names):
    dest_names={d["id"]:d["name"] for d in projection["destinations"]}
    priorities={d["id"]:d["priority"] for d in projection["destinations"]}
    st.markdown("#### Onde cada cidade se destaca?")
    st.caption("Referências de deslocamento, não garantia de bate-volta. Nenhuma cidade é declarada vencedora.")
    for index in range(0,len(projection["rows"]),2):
        group=projection["rows"][index:index+2]
        for column,row in zip(st.columns(len(group)),group):
            with column:
                _profile(projection,row,names,dest_names,priorities)
    st.markdown(practical_matrix_html(projection,names),unsafe_allow_html=True)
    _render_basket(projection,names,dest_names)
    _render_sources(projection,names,dest_names)
