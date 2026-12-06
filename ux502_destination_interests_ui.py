"""UX 5.0.2 — wishlist UI; single session authority projected into private archive."""
from __future__ import annotations
import streamlit as st
from hashlib import sha256
from ux502_destination_interests_model import (
    PRIORITIES, LABELS, empty_interests, validate_interests, set_interest,
    remove_interest, ordered_interests, reconcile_transient, export_interests,
    import_interests, selected_destinations_for_comparison,
)
from private_continuity_store import StorageConflict, StorageUnavailable
from ux_shared_ui_presentation import page_header, next_action
from base_research_expanded_model import COUNTRY_FLAGS


def _current(discovery):
    key = "ux502_interests"
    if key not in st.session_state:
        st.session_state[key] = empty_interests()
    try:
        return validate_interests(st.session_state[key], discovery)
    except ValueError:
        st.error("Lista incompatível; nenhuma preferência foi substituída.")
        return None


def _mark_exported(revision):
    st.session_state["ux502_local_exported_revision"] = revision
    st.session_state["ux502_status"] = "Arquivo local exportado; nuvem não confirmada"


def _change(document, discovery):
    from comparison_destinations_model import record_wishlist_edit
    record_wishlist_edit(st.session_state, document, discovery)
    st.session_state["ux502_interests"] = document
    st.session_state["ux36_cloud_dirty"] = True
    st.session_state["ux502_local_exported_revision"] = None
    st.session_state["ux502_status"] = "Alterações não salvas"


def add_destination(destination_id, discovery):
    current = _current(discovery)
    if current is not None:
        _change(set_interest(current, destination_id, "interested", discovery), discovery)


def _set_priority(destination_id, widget_key, discovery):
    current = _current(discovery)
    if current is not None:
        _change(set_interest(current, destination_id,
                             st.session_state[widget_key], discovery), discovery)


def _remove(destination_id, discovery):
    current = _current(discovery)
    if current is not None:
        _change(remove_interest(current, destination_id, discovery), discovery)


def _recover_previous_session_interests(state) -> None:
    """Move obsolete widget-owned selection to stable existing shadow storage.

    On the first render after upgrading from the old UI, Streamlit may delete
    the multiselect widget key at end-of-run. Mirror it before widget cleanup.
    Never overwrite a previously recovered nonempty list with an empty value.
    """
    previous=state.get("ux501_interest_session")
    shadow=state.get("ux502_transient_shadow")
    if isinstance(previous,(list,tuple)) and previous:
        state["ux502_transient_shadow"]=list(previous)
    elif shadow and "ux501_interest_session" not in state:
        state["ux501_interest_session"]=list(shadow)


def _discover_destinations():
    from ux64_navigation_model import select_public_task
    select_public_task(st.session_state, "Explorar", "Descobrir")


def render_wishlist(discovery, *, stage=None) -> bool:
    """Render controls and return True when 'Minha lista' is the selected view."""
    from itinerary_flow_model import FRANCE_STAGE, ITALY_STAGE
    current = _current(discovery)
    if current is None:
        return False
    _recover_previous_session_interests(st.session_state)
    by_id = {row["id"]: row for row in discovery["destinations"]}
    def remember_discovery_filters():
        keys = ("ux501_country", "ux501_categories", "ux501_search", "ux501_page")
        # Streamlit removes keys for controls not mounted in the alternate view.
        # Only recover pre-UX126B widget state. New filter callbacks already
        # own the snapshot, including explicit navigation handoffs.
        if (st.session_state.get("ux501_active_stage") != ITALY_STAGE
                and "ux502_discovery_filters" not in st.session_state):
            snapshot = {key: st.session_state[key] for key in keys if key in st.session_state}
            if snapshot:
                st.session_state["ux502_discovery_filters"] = snapshot
        _recover_previous_session_interests(st.session_state)

    if "ux64_public_task" in st.session_state:
        remember_discovery_filters()
        # Public task tabs are authoritative; keep the old state key only
        # for bookmarks, compatibility and focused handoffs.
        view = ("Minha lista" if st.session_state["ux64_public_task"] == "Minha lista"
                else "Descobrir lugares")
        st.session_state["ux502_view"] = view
    else:
        view = st.radio("Visualização", ("Descobrir lugares", "Minha lista"),
                        horizontal=True, key="ux502_view",
                        on_change=remember_discovery_filters)
    if view == "Descobrir lugares":
        if "ux501_interest_session" not in st.session_state and "ux502_transient_shadow" in st.session_state:
            st.session_state["ux501_interest_session"] = list(st.session_state["ux502_transient_shadow"])
    if view == "Minha lista":
        st.markdown(page_header(
            "Minha lista", "NOSSA EUROPA 2027 · EXPLORAR",
            "Classifique os destinos que queremos conhecer e transforme desejos em roteiro.",
            tag="Da descoberta ao planejamento", variant="compact",
        ),unsafe_allow_html=True)
    # The discovery route owns its own visible interface. Do not render
    # wishlist statistics, backups, or save tools above the photo gallery.
    if view != "Minha lista":
        return False

    items = [row for row in ordered_interests(current, discovery)
             if stage is None or by_id[row["destination_id"]].get("stage", FRANCE_STAGE) == stage]
    active = [r for r in items if r["priority"] != "discarded"]
    st.caption(f'{len(active)} destino(s) desejados · '
               f'{sum(r["priority"] == "must_visit" for r in items)} imperdível(is) · '
               f'{sum(r["priority"] == "interested" for r in items)} quero conhecer · '
               f'{sum(r["priority"] == "maybe" for r in items)} talvez. '
               'Confirme visitas em Planejar → Meus destinos.')
    transient = st.session_state.get("ux501_interest_session",
                                     st.session_state.get("ux502_transient_shadow", []))
    try:
        _, pending = reconcile_transient(current, transient, discovery)
    except ValueError:
        pending = []
    pending = [key for key in pending if stage is None or by_id[key].get("stage", FRANCE_STAGE) == stage]
    if pending:
        st.info(f"{len(pending)} interesse(s) da seleção temporária anterior ainda não "
                "foram adicionados à lista salva.")
        if st.button("Trazer seleção temporária para minha lista", key="ux502_migrate"):
            new = current
            for destination in pending:
                new = set_interest(new, destination, "interested", discovery)
            _change(new, discovery)
            st.rerun()

    if current["revision"] == st.session_state.get("ux502_private_saved_revision") and not st.session_state.get("ux36_cloud_dirty"):
        st.success("Lista salva no armazenamento privado nesta sessão.")
    elif current["revision"] == st.session_state.get("ux502_local_exported_revision"):
        st.info("Arquivo local preparado para download; não há salvamento em nuvem confirmado.")
    else:
        st.warning(st.session_state.get("ux502_status", "Alterações apenas nesta sessão. Salve ou exporte para recuperá-las."))

    from rec03a_session import request_navigation
    from ux_planning_journey_ui import request_planning
    from ux_planning_journey_model import project_planning
    from planning_session import active_plan
    from attractions_model import load_attractions
    plan=active_plan()
    catalog=load_attractions()
    planning=project_planning(plan,current,discovery,catalog)
    eligible_count = (planning["eligible_count"] if stage is None else
                      len(planning["batches"][stage]["eligible"]))
    planned_rows = [row for row in planning["rows"] if stage is None or row["stage"] == stage]
    if stage == ITALY_STAGE:
        from ita04_stage_navigation import open_italian_task
        st.button("Configurar lua de mel",key="ita05a_wishlist_proposal",type="primary",
                  on_click=open_italian_task,args=(st.session_state,"Configurar lua de mel"))
        st.caption("Use a proposta para distribuir as noites e aproveitar os destinos desejados; incluir visitas manualmente continua opcional.")
    if active or planned_rows:
        # This is presentation of the same authoritative action used by the
        # existing CTA; do not recompute eligibility or introduce another state.
        if eligible_count:
            headline="Destinos compatíveis prontos para o roteiro"
            detail=f'{eligible_count} destino(s) podem ser incluídos sem definir datas.'
        elif planned_rows:
            headline="Seu rascunho está pronto para revisão"
            detail="Confira os destinos incluídos e salve suas escolhas."
        else:
            headline="Continue descobrindo destinos"
            detail="Os desejos atuais ainda estão disponíveis somente para pesquisa."
        st.markdown(next_action(headline, detail, variant="compact"), unsafe_allow_html=True)
        primary, secondary = st.columns([2, 1]) if stage != ITALY_STAGE else (st.container(), None)
        if eligible_count:
            primary.button("Montar roteiro com meus destinos",key="flow_journey_from_wishlist",type="secondary" if stage==ITALY_STAGE else "primary",
                      on_click=request_planning,args=(st.session_state,"build",stage))
        elif planned_rows:
            primary.button("Revisar meu roteiro",key="flow_journey_from_wishlist",type="primary",
                      on_click=request_planning,args=(st.session_state,"review",stage))
        else:
            primary.button("Abrir planejamento",key="ux130_open_planning",
                      on_click=request_planning,args=(st.session_state,"build",stage))
            # Discovery remains accessible in the existing task tabs.
        # The canonical comparator is reachable through the public task.
        if secondary is not None:
            secondary.button("Comparar cidades-base", key="rec03a_open_from_wishlist", type="primary" if not eligible_count and not planned_rows else "secondary",
                             on_click=request_navigation,args=(st.session_state,"suggestions"))

    if not active:
        st.info("Nenhum destino desejado por enquanto. Explore as fotos e escolha o que interessa.")
        from ux64_navigation_model import select_public_task
        st.button("Descobrir destinos",key="ux91_discover_first",type="primary",
                  on_click=select_public_task,args=(st.session_state,"Explorar","Descobrir"))
    # The widget identity is derived from the canonical document snapshot.
    # Import/restore may replace values even if revision numbers coincide.
    # Never reuse a stale selectbox key from a previous document.
    fingerprint = sha256(export_interests(current, discovery)).hexdigest()[:16]
    from itinerary_eligibility import itinerary_eligibility, eligibility_index, availability_label
    index = eligibility_index(catalog)
    # Discovery owns the existing renderer and cached lookup. Import here
    # because that view also delegates to render_wishlist during navigation.
    from ux501_destination_discovery_ui import (
        resolve_destination_photos, _render_destination_media,
    )
    photos = resolve_destination_photos([by_id[row["destination_id"]] for row in items])
    for offset in range(0, len(items), 2):
        group = items[offset:offset + 2]
        columns = st.columns(2, gap="medium") if len(group) == 2 else (st.container(),)
        for column, row in zip(columns, group):
            destination_id = row["destination_id"]
            destination = by_id[destination_id]
            with column:
                with st.container(border=True):
                    media, details = st.columns([2, 3], gap="small")
                    with media:
                        _render_destination_media(destination, photos.get(destination_id))
                    with details:
                        flag = COUNTRY_FLAGS.get(destination["country"], "")
                        st.markdown("**" + destination["name"] + "**")
                        st.caption((flag + " " + destination["country"]).strip())
                        status = itinerary_eligibility(destination_id, catalog, destination.get("stage", FRANCE_STAGE), index=index)
                        st.caption(availability_label(status, plan))
                        widget_key = "ux502_priority_" + destination_id + "_" + fingerprint
                        st.selectbox("Prioridade", PRIORITIES,
                                     index=PRIORITIES.index(row["priority"]),
                                     format_func=lambda p: LABELS[p], key=widget_key,
                                     on_change=_set_priority,
                                     args=(destination_id, widget_key, discovery))
                        st.button("Remover", key="ux502_remove_" + destination_id,
                                  on_click=_remove, args=(destination_id, discovery),
                                  help="Remover " + destination["name"] + " da minha lista")
    with st.expander("Salvar minha lista", expanded=(view == "Minha lista")):
        from continuity_ui import _private_store, save_private_now
        from attractions_model import load_attractions
        store = _private_store()
        if store is None:
            st.warning("Sem armazenamento privado disponível. Para não perder a lista, "
                       "guarde uma cópia JSON local abaixo.")
        else:
            if st.button("Salvar lista na nuvem privada", key="ux502_cloud_save"):
                try:
                    save_private_now(st.session_state["advisor_plan"], load_attractions())
                except StorageConflict:
                    st.session_state["ux36_cloud_dirty"] = True
                    st.session_state["ux502_status"] = "Conflito de versão; alterações não salvas"
                    st.error("Conflito de versão: outra sessão modificou o arquivo privado. "
                             "Exporte suas alterações e reconcilie antes de salvar.")
                except (StorageUnavailable, ValueError, KeyError, TypeError):
                    st.session_state["ux36_cloud_dirty"] = True
                    st.session_state["ux502_status"] = "Falha de salvamento; alterações não salvas"
                    st.error("Falha de salvamento. Seus interesses continuam nesta sessão.")
                else:
                    st.session_state["ux502_private_saved_revision"] = current["revision"]
                    st.session_state["ux502_status"] = "Salvo no armazenamento privado"
                    st.success("Salvamento privado confirmado pelo servidor.")
            st.caption("Backup ou recuperação de emergência do planejamento completo: "
                       "Planejar → Meus destinos → Recuperar ou guardar uma cópia privada.")
        # Saving to a configured store is not proof of a successful write.
        # Keep a lossless emergency export for confirmed failures/conflicts.
        status = st.session_state.get("ux502_status", "")
        emergency = (store is None or status.startswith(("Conflito", "Falha")))
        if emergency:
            st.warning("Alterações não confirmadas no armazenamento privado. "
                       "Baixe uma cópia local antes de sair desta sessão.")
            raw = export_interests(current, discovery)
            st.download_button("Exportar lista JSON", raw, "nossa-europa-destinos-desejados.json",
                               "application/json", key="ux502_download",
                               on_click=_mark_exported, args=(current["revision"],))
            st.caption("O arquivo exportado não significa que a nuvem foi atualizada.")

        # Standalone wishlist JSON from older releases is not a whole-plan
        # archive. Preserve validated, confirmed imports without showing a
        # routine second save/restore workflow.
        advanced = (store is None or st.checkbox(
            "Recuperar arquivo antigo da lista (avançado)",
            key="ux502_legacy_import_open"))
        if advanced:
            st.caption("Arquivo .json exportado por este app")
            uploaded = st.file_uploader("Importar lista JSON", type=["json"],
                                        key="ux502_upload", max_upload_size=5)
            if uploaded is not None and st.button("Analisar arquivo", key="ux502_import_preview"):
                try:
                    incoming = import_interests(uploaded.getvalue(), discovery)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.session_state["ux502_import_pending"] = incoming
            pending_import = st.session_state.get("ux502_import_pending")
            if pending_import is not None:
                st.warning(f"O arquivo contém {len(pending_import['items'])} preferências. "
                           "Confirmar substituirá a lista atual nesta sessão (não na nuvem).")
                if st.button("Confirmar substituição da lista", key="ux502_import_confirm"):
                    # A replaced document is still a local revision, not a remote save.
                    restored = validate_interests(pending_import, discovery)
                    restored["revision"] = max(current["revision"], restored["revision"]) + 1
                    _change(restored, discovery)
                    from rec03a_session import clear_recommendation_context
                    clear_recommendation_context(st.session_state)
                    from ux_planning_journey_model import clear_planning_context
                    clear_planning_context(st.session_state)
                    st.session_state.pop("ux502_import_pending", None)
                    st.rerun()


    return True
