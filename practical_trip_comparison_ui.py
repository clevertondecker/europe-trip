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
    """Short presentation; the original semantic label stays in accessible detail."""
    prefix=ROLE[role]
    if d["state"]!="classified":
        label="Contexto insuficiente" if d["state"]=="context_insufficient" else "Sem referência"
        return f'<div style="display:flex;gap:6px;align-items:baseline"><small>{prefix}</small><small>{label}</small></div>'
    effort=d["effort"]
    caveat="Referências divergentes" if "material_context_divergence" in d["alerts"] else (
        "Tipo de referência não identificado" if d["semantics"]=="unknown" else "")
    detail=safe(_direction_label(d)+(f" · {caveat}" if caveat else ""))
    note=f'<small title="{detail}"> · {safe(caveat)}</small>' if caveat else ""
    return (f'<div title="{detail}" style="display:block;padding:2px 0">'
            f'<div style="display:flex;gap:7px;align-items:baseline"><small>{prefix}</small>'
            f'<strong style="font-size:1.02rem">{safe(format_minutes(d["minutes"]))}</strong>'
            f'<small style="color:{COLORS[effort]}">●</small></div>'
            f'<small style="color:{COLORS[effort]}">{safe(EFFORT[effort])}</small>{note}</div>')


def practical_matrix_html(projection,names,*,only_must=False,show_return=True):
    bases=projection["base_ids"]
    cells={(r["base_id"],c["destination_id"]):c for r in projection["rows"] for c in r["destinations"]}
    expected={(b,d["id"]) for b in bases for d in projection["destinations"]}
    if set(cells)!=expected:
        raise ValueError("Matriz prática incompleta")
    headers="".join(f'<th scope="col">{safe(names[b])}</th>' for b in bases)
    body=[]
    for dest in projection["destinations"]:
        if only_must and dest["priority"]!="must_visit":
            continue
        star=('<span class="ux97-star" aria-label="Imperdível">★ </span>'
              if dest["priority"]=="must_visit" else "")
        label=destination_country_label(dest["name"],dest.get("country"))
        columns=[]
        for base in bases:
            c=cells[base,dest["id"]]
            if c["state"]=="local":
                content="Acesso local pendente"
            else:
                content=_direction_html(c["outbound"],"outbound")
                if show_return:
                    content+=_direction_html(c["inbound"],"inbound")
                if show_return and c["state"]=="two_directions_incompatible":
                    content+='<small>Sentidos não equivalentes</small>'
                elif show_return and c["state"]=="bilateral_approximate" and c["effort"] is None:
                    content+='<small>Referências não somáveis</small>'
            columns.append(f'<td><div class="ux97-cell" style="display:flex;flex-direction:column;align-items:flex-start;gap:5px">{content}</div></td>')
        body.append(f'<tr><th scope="row" class="ux97-destination">{star}{safe(label)}</th>'+''.join(columns)+'</tr>')
    if not body:
        body.append(f'<tr><td colspan="{len(bases)+1}">Nenhum destino imperdível neste escopo.</td></tr>')
    return ('<div class="ux97-panel"><div class="ux97-section-title">Esforço por destino</div>'
            '<div class="ux97-scroll" role="region" tabindex="0" aria-label="Matriz de esforço por sentido">'
            f'<table class="ux97-table data51c3-table" style="min-width:{max(520,160+190*len(bases))}px">'
            '<thead><tr><th scope="col">Destino</th>'+headers+'</tr></thead><tbody>'+''.join(body)+
            '</tbody></table></div><p class="ux97-footnote">★ Imperdível · referências por sentido, não horários reais. '
            'Pernoite a considerar não significa obrigatório. Ausência de tempo não significa inviabilidade.</p></div>')


def distribution(row):
    """Partition every selected destination, without ranking or local-as-zero."""
    counts=dict.fromkeys(("near","far","divergent","unknown","local"),0)
    for c in row["destinations"]:
        if c["state"]=="local":
            key="local"
        else:
            d=c["outbound"]
            if d["state"]!="classified":
                key="unknown"
            elif "material_context_divergence" in d["alerts"]:
                key="divergent"
            else:
                key="near" if d["effort"]=="low" else "far"
        counts[key]+=1
    return counts


def contrast_rows(projection):
    """One claim per actual pair, destination and direction; no mirrored cards."""
    priorities={d["id"]:d["priority"] for d in projection["destinations"]}
    rows={}
    for c in projection["comparisons"]:
        for side,other in (("left","right"),("right","left")):
            for d in c[side+"_advantages"]:
                key=(c["left"],c["right"],d["destination_id"],d["role"])
                rows[key]={**d,"favored":c[side],"peer":c[other],
                           "mandatory":priorities[d["destination_id"]]=="must_visit"}
    return sorted(rows.values(),key=lambda d:(not d["mandatory"],-abs(d["delta_minutes"]),
                  d["destination_id"],d["role"],d["favored"],d["peer"]))


def _profile(row,names,dest_names):
    n=row["coverage"]["nonlocal"]
    counts=distribution(row)
    inbound=sum(c["state"]!="local" and c["inbound"]["state"]=="classified" for c in row["destinations"])
    long=[dest_names[c["destination_id"]] for c in row["destinations"]
          if c["state"]!="local" and any(c[r]["effort"]=="consider_overnight"
             and "material_context_divergence" not in c[r]["alerts"] for r in ("outbound","inbound"))]
    local=[dest_names[c["destination_id"]] for c in row["destinations"] if c["state"]=="local"]
    with st.container(border=True):
        st.markdown("**"+names[row["base_id"]]+"**")
        st.markdown(f'**{counts["near"]} de {n}** destinos não locais até 1h30 de ida')
        st.caption(f"{inbound}/{n} retornos pesquisados · {len(long)} a considerar pernoite")
        if local:
            st.caption("Local: "+", ".join(local))
        if long:
            st.caption("Pernoite: "+", ".join(long))


DISTRIBUTION = (("near","Até 1h30","#39846b"),("far","Mais distantes","#8796a7"),
                ("divergent","Divergentes","#bb8b38"),("unknown","Sem referência","#d1d5db"),
                ("local","Local","#3973a8"))


def distribution_html(rows,names):
    parts=[]
    for row in rows:
        values=distribution(row)
        total=sum(values.values())
        label=" · ".join(f"{name}: {values[key]}" for key,name,_ in DISTRIBUTION)
        segments="".join(f'<span title="{safe(name)}: {values[key]}" style="flex:{values[key]};background:{color};min-width:0"></span>'
                         for key,name,color in DISTRIBUTION if values[key])
        parts.append(f'<div style="margin:7px 0"><strong>{safe(names[row["base_id"]])}</strong>'
                     f'<div role="img" aria-label="{safe(label)}" style="height:12px;display:flex;gap:2px;border-radius:4px;overflow:hidden">{segments}</div>'
                     f'<small>{safe(label)} · {total} destinos</small></div>')
    return '<div class="ux136-distribution">'+''.join(parts)+'</div>'


def _render_contrasts(projection,names,dest_names):
    rows=contrast_rows(projection)
    st.markdown("**Principais diferenças**")
    if not rows:
        st.caption("Ainda não há diferenças quantitativas materiais demonstradas entre estas cidades. Compare as referências individuais abaixo.")
    def line(d):
        return (f'{dest_names[d["destination_id"]]} · {ROLE[d["role"]].lower()}: '
                f'{names[d["favored"]]} tem referência {format_minutes(abs(d["delta_minutes"]))} menor '
                f'que {names[d["peer"]]} ({SEMANTICS[d["semantics"]]}).')
    # Avoid a long series of the same regional advantage. Group only identical
    # pair, direction, duration difference and semantic kind; never add them.
    groups={}
    jungfrau={"interlaken","wengen","lauterbrunnen"}
    for d in rows:
        key=(d["favored"],d["peer"],d["role"],abs(d["delta_minutes"]),d["semantics"],
             "jungfrau" if d["destination_id"] in jungfrau else d["destination_id"])
        groups.setdefault(key,[]).append(d)
    for group in list(groups.values())[:3]:
        d=group[0]
        if len(group)==1:
            st.write(line(d))
        else:
            labels=", ".join(dest_names[x["destination_id"]] for x in group)
            st.write(f'{labels} · {ROLE[d["role"]].lower()}: {names[d["favored"]]} tem referências '
                     f'{format_minutes(abs(d["delta_minutes"]))} menores que {names[d["peer"]]} '
                     f'({SEMANTICS[d["semantics"]]}; diferenças individuais, não somadas).')
    if rows:
        with st.expander("Todas as diferenças comparáveis",expanded=False):
            for d in rows:
                st.write(line(d))


def _render_basket(projection,names,dest_names):
    st.markdown("#### Esforço acumulado em destinos equivalentes")
    eligible=[b for b in projection["baskets"] if b["display_total"]]
    if not eligible:
        st.caption("Sem conjunto comum suficiente para somar deslocamentos. Compare cada destino individualmente.")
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
    st.markdown("#### Onde cada cidade se destaca?")
    st.caption("Tempos indicativos por sentido. Não confirmam horários ou bate-volta em 2027.")
    for index in range(0,len(projection["rows"]),3):
        group=projection["rows"][index:index+3]
        for column,row in zip(st.columns(len(group)),group):
            with column:
                _profile(row,names,dest_names)
    st.markdown(distribution_html(projection["rows"],names),unsafe_allow_html=True)
    _render_contrasts(projection,names,dest_names)
    # Widget identity includes the real scope and priorities. Filters never
    # alter the underlying projections, summaries, basket or official plan.
    import hashlib
    token=hashlib.sha256(repr((projection["base_ids"],
        [(d["id"],d["priority"]) for d in projection["destinations"]])).encode()).hexdigest()[:16]
    left,right=st.columns(2)
    only_must=left.checkbox("Somente imperdíveis",key="ux136_must_"+token)
    show_return=right.checkbox("Mostrar retorno",value=True,key="ux136_return_"+token)
    st.markdown(practical_matrix_html(projection,names,only_must=only_must,
                                     show_return=show_return),unsafe_allow_html=True)
    st.caption("● Até 1h30: baixo esforço · até 2h30: moderado · até 3h30: elevado · acima: considerar pernoite. Tipo da referência e fontes nos detalhes.")
    _render_basket(projection,names,dest_names)
    _render_sources(projection,names,dest_names)
