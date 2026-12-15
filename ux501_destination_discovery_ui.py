"""UX 5.0.1 — browse European places before choosing a city-base.

The interest basket lives only in transient session state in this PR.
Persisted destination priorities and comparison are intentionally deferred
to UX 5.0.2 / 5.0.3, avoiding a second source of truth.
"""
from __future__ import annotations

import streamlit as st
from html import escape
from ux501_destination_photo_service import lookup_destination_photos, curated_destination_photo
from destination_photo_assets import preferred_destination_photo, display_photo_url

from ux501_destination_discovery_model import (
    build_destination_discovery, filter_destinations,
)
from trip01_supplemental_discovery import build_trip_discovery, journey_observation_metrics
from datetime import date
from ux502_destination_interests_ui import render_wishlist,add_destination
from ux_shared_ui_presentation import page_header
from data8_tourism_ui import render_data8_destination_preview



@st.cache_data(show_spinner=False)
def _cached_discovery():
    return build_trip_discovery()




from time import monotonic
from commons_client import NEGATIVE_TTL

_visible_photo_cache = {}

def _cached_visible_photos(identity: tuple[tuple[str, str], ...]) -> dict:
    now = monotonic()
    pending = [(i, n) for i, n in identity
               if (i, n) not in _visible_photo_cache or _visible_photo_cache[i, n][1] <= now]
    if pending:
        found = lookup_destination_photos([{"id": i, "name": n} for i, n in pending])
        for i, n in pending:
            result = found.get(i)
            _visible_photo_cache[i, n] = (result, float("inf") if result else monotonic() + NEGATIVE_TTL)
    return {i: _visible_photo_cache[i, n][0] for i, n in identity
            if _visible_photo_cache[i, n][0] is not None}


def resolve_destination_photos(destinations: list[dict]) -> dict:
    """Reuse the same local, editorial and cached online media on both views."""
    photos = {}
    missing = []
    for item in destinations:
        destination_id = item["id"]
        # The preferred resolver already checks local bytes before editorial
        # and curated sources. Do not query Wikimedia for covered destinations.
        photo = preferred_destination_photo(
            item, curated_destination_photo(destination_id))
        if photo:
            photos[destination_id] = photo
        elif item.get("research_status") != "supplemental_attractions_documented":
            missing.append((destination_id, item["name"]))
    # A wishlist can exceed the API's per-request title limit.
    for offset in range(0, len(missing), 25):
        photos.update(_cached_visible_photos(tuple(missing[offset:offset + 25])))
    return photos


def _render_destination_media(destination: dict, photo: dict | None) -> None:
    """Same size for every card, licensed provenance or honest fallback."""
    if photo and photo.get("local_path"):
        st.image(photo["local_path"], caption=None, width="stretch")
        author = escape(photo["author"])
        license_label = escape(photo["license"])
        source = escape(photo["source_page"], quote=True)
        license_url = escape(photo["license_url"], quote=True)
        st.markdown(
            '<div style="font-size:0.75rem;opacity:0.78;margin-top:5px">'
            f'Foto: {author} · <a href="{license_url}" target="_blank" '
            f'rel="noopener noreferrer">{license_label}</a> · '
            f'<a href="{source}" target="_blank" rel="noopener noreferrer">'
            'Fonte original</a> · recortada para 16:9</div>',
            unsafe_allow_html=True)
        return
    resolved_url = display_photo_url(photo["url"]) if photo and photo.get("url") else None
    if resolved_url:
        url = escape(resolved_url, quote=True)
        name = escape(photo.get("subject") or destination["name"], quote=True)
        # CSS backgrounds do not produce broken-image glyphs. When the
        # resource fails, the visible placeholder remains deterministic.
        st.markdown(
            '<div role="img" aria-label="Fotografia de '+name+'" '
            'style="position:relative;width:100%;aspect-ratio:16/9;'
            'overflow:hidden;border-radius:9px;background:#e7ebe9;'
            'display:flex;align-items:center;justify-content:center;'
            'color:#586e70;text-align:center">'
            '<span>Foto indisponível no momento</span>'
            '<div aria-hidden="true" style="position:absolute;inset:0;'
            'background-size:cover;background-position:center;'
            'background-repeat:no-repeat;'
            'background-image:url(&quot;'+url+'&quot;)"></div>'
            '</div>',unsafe_allow_html=True)
        author = escape(photo.get("author") or "Autor não identificado")
        license_label = escape(photo.get("license") or "Licença não identificada")
        source_page = photo.get("source_page", "")
        if source_page.startswith("https://commons.wikimedia.org/"):
            st.markdown(
                '<div style="font-size:0.75rem;opacity:0.78;margin-top:5px">'
                f'Foto: {author} · {license_label} · '
                f'<a href="{escape(source_page,quote=True)}" target="_blank" '
                'rel="noopener noreferrer">Fonte e licença</a></div>',
                unsafe_allow_html=True)
        else:
            st.caption(f"Foto: {author} · {license_label}")
    else:
        name = escape(destination["name"])
        st.markdown(
            '<div role="img" aria-label="Foto deste destino ainda não disponível" '
            'style="aspect-ratio:16/9;border-radius:9px;background:#eef2ef;'
            'border:1px solid #dce5e1;display:flex;flex-direction:column;'
            'align-items:center;justify-content:center;text-align:center;'
            'padding:12px;color:#586e70">'
            '<span style="font-size:1.8rem" aria-hidden="true">⌖</span>'
            f'<span style="font-weight:600">{name}</span>'
            '<small>Foto a pesquisar</small></div>',unsafe_allow_html=True)


def _destination_rows(items: list[dict], size: int = 3) -> list[list[dict]]:
    """Return only populated destination rows, keeping the catalog order."""
    return [items[i:i+size] for i in range(0, len(items), size)]


def _destination_teaser(item: dict) -> str:
    """Concise evidence-backed card copy; never invent visit duration or routes."""
    attractions = [row["name"] for row in item.get("attractions", [])[:2]
                   if row.get("name")]
    if attractions:
        return "Destaques: " + " · ".join(attractions)
    categories = item.get("categories") or []
    if categories:
        return "Experiências: " + " · ".join(categories[:2])
    return "Conheça este destino; atrações individuais ainda não pesquisadas."


def _destination_wishlist_state(interests: dict | None, destination_id: str) -> str:
    """Read the existing UX502 priority without treating discarded as active."""
    for row in (interests or {}).get("items", []):
        from destination_identity import outing_destination_id
        if outing_destination_id(row["destination_id"]) == outing_destination_id(destination_id):
            return "discarded" if row["priority"] == "discarded" else "saved"
    return "new"


def _result_caption(matches):
    n=len(matches)
    return "Nenhum destino" if not n else "1 destino" if n==1 else f"{n} destinos"


_FILTER_DEFAULTS = {"ux501_country": "Todos os países", "ux501_categories": [],
                    "ux501_search": "", "ux501_page": 1}


def _filter_snapshot_key():
    # Keep the historic European key for compatibility with navigation handoffs.
    return ("ux502_italy_discovery_filters"
            if st.session_state.get("ux501_active_stage") == "Itália"
            else "ux502_discovery_filters")


def _change_stage():
    state = st.session_state
    previous = state.get("ux501_active_stage")
    state["ux501_active_stage"] = state["ux501_stage_selector"]
    if previous == "Itália" and state["ux501_active_stage"] != previous:
        # First European visit after opening Italy must not bootstrap Italian
        # widget values into the historical European filter snapshot.
        state.setdefault("ux502_discovery_filters", {**_FILTER_DEFAULTS, "ux501_categories": []})


def _remember_filters():
    state = st.session_state
    saved=state.get(_filter_snapshot_key(), {})
    snapshot = {key:saved.get(key,value) for key,value in _FILTER_DEFAULTS.items()}
    state.pop("ux126_eligibility_filter",None)
    for key in _FILTER_DEFAULTS:
        if key != "ux501_page" and key in state:
            snapshot[key] = state[key]
    snapshot["ux501_page"] = 1
    state[_filter_snapshot_key()] = snapshot
    state["ux501_page"] = 1


def _clear_filters():
    """Reset only the active discovery stage; never touch wishes or TripPlan."""
    state = st.session_state
    snapshot = {**_FILTER_DEFAULTS, "ux501_categories": []}
    state[_filter_snapshot_key()] = snapshot
    for key, value in snapshot.items():
        state[key] = list(value) if isinstance(value, list) else value
    state.pop("ux126_eligibility_filter", None)


def _turn_page(delta):
    state = st.session_state
    snapshot = dict(state[_filter_snapshot_key()])
    snapshot["ux501_page"] += delta
    state[_filter_snapshot_key()] = snapshot
    state["ux501_page"] = snapshot["ux501_page"]


def _render_pagination(page, pages, *, bottom=False):
    if pages <= 1:
        return
    suffix = "_bottom" if bottom else ""
    with st.container(key="ux137b_pagination"+suffix,horizontal=True,gap="small",vertical_alignment="center"):
        st.button("Anterior", key="ux126b_previous"+suffix, disabled=page == 1,
                  on_click=_turn_page, args=(-1,))
        st.caption(f"Página {page} de {pages}")
        st.button("Próxima", key="ux126b_next"+suffix, disabled=page == pages,
                  on_click=_turn_page, args=(1,))


def _restore_filters(discovery):
    state = st.session_state
    saved=state.get(_filter_snapshot_key(), {})
    snapshot = {key:saved.get(key,value) for key,value in _FILTER_DEFAULTS.items()}
    state.pop("ux126_eligibility_filter",None)
    # Explicit navigation and filter callbacks update the stable snapshot.
    # Widget keys may be stale after a handoff; bootstrap them only once.
    if _filter_snapshot_key() not in state and _filter_snapshot_key() == "ux502_discovery_filters":
        snapshot.update({key: state[key] for key in _FILTER_DEFAULTS if key in state})
    if snapshot["ux501_country"] not in ["Todos os países", *discovery["countries"]]:
        snapshot["ux501_country"] = "Todos os países"
        snapshot["ux501_page"] = 1
    snapshot["ux501_categories"] = [x for x in snapshot["ux501_categories"] if x in discovery["categories"]]
    for key in _FILTER_DEFAULTS:
        if key != "ux501_page":
            state[key] = snapshot[key]
    state[_filter_snapshot_key()] = snapshot
    return snapshot


def render_independent_destination_discovery(*, discovery=None, focused_destination=None) -> None:
    discovery = discovery if discovery is not None else _cached_discovery()
    from attractions_model import load_attractions
    from itinerary_eligibility import itinerary_eligibility, eligibility_index, availability_label
    from destination_identity import outing_destination_id
    from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
    from planning_session import active_plan
    catalog = load_attractions()
    global_discovery = discovery
    all_destinations = global_discovery["destinations"]
    by_identity = {outing_destination_id(item["id"]): item for item in all_destinations}
    focused = (by_identity.get(outing_destination_id(focused_destination))
               if isinstance(focused_destination, str) and focused_destination.strip() else None)
    stage = st.session_state.get("ux501_active_stage", FRANCE_STAGE)
    if focused is not None:
        stage = focused.get("stage", FRANCE_STAGE)
    if not any(item.get("stage") == ITALY_STAGE for item in all_destinations):
        stage = FRANCE_STAGE
    else:
        if stage not in (FRANCE_STAGE, ITALY_STAGE):
            stage = FRANCE_STAGE
        st.session_state["ux501_stage_selector"] = stage
        stage = st.segmented_control(
            "Etapa da viagem", (FRANCE_STAGE, ITALY_STAGE),
            format_func=lambda value: "Lua de mel na Itália" if value == ITALY_STAGE else "Temporada europeia",
            key="ux501_stage_selector", on_change=_change_stage, selection_mode="single",
        ) or FRANCE_STAGE
    st.session_state["ux501_active_stage"] = stage
    destinations = [item for item in all_destinations if item.get("stage", FRANCE_STAGE) == stage]
    discovery = {**global_discovery, "destinations": destinations,
                 "countries": sorted({item["country"] for item in destinations}),
                 "categories": sorted({category for item in destinations for category in item["categories"]})}
    index = eligibility_index(catalog)
    eligibility = {item["id"]: itinerary_eligibility(item["id"], catalog, stage, index=index) for item in destinations}
    by_id = {item["id"]: item for item in destinations}
    # Keep the page header ahead of filters and wishlist save tools.
    if st.session_state.get("ux502_view","Descobrir lugares")!="Minha lista":
        st.markdown(page_header(
            "Descobrir destinos", "NOSSA EUROPA 2027 · EXPLORAR",
            "Descubra lugares e experiências para a lua de mel." if stage == ITALY_STAGE else
            "Explore lugares e experiências antes de decidir a cidade-base da viagem.",
            tag="Pesquisar e escolher", variant="compact",
        ),unsafe_allow_html=True)
    show_list = render_wishlist(global_discovery, stage=stage)
    if show_list:
        return
    # Keep existing transient interests recoverable, without putting their
    # old editor ahead of the destination gallery.
    selected = [key for key in st.session_state.get("ux501_interest_session", [])
                if key in by_id]
    # The legacy transient basket remains global; filtering never removes entries.

    if focused is not None:
        st.caption(("Destino escolhido na ficha da cidade-base: " if stage == FRANCE_STAGE else
                    "Destino em foco: ")+focused["name"])
        subset = [focused]
    else:
        snapshot = _restore_filters(discovery)
        with st.container(key="ux137b_discovery_filters"):
            search, country_filter, experience_filter = st.columns([3, 2, 2], gap="small")
            with search:
                query = st.text_input(
                    "Buscar cidade ou atração", placeholder="Ex.: Roma, Vaticano, praia" if stage == ITALY_STAGE else "Ex.: Colmar, museu, catedral",
                    key="ux501_search", on_change=_remember_filters)
            with country_filter:
                country = st.selectbox(
                    "País", ["Todos os países", *discovery["countries"]],
                    key="ux501_country", on_change=_remember_filters)
            with experience_filter:
                categories = st.multiselect(
                    "Experiências", discovery["categories"],
                    key="ux501_categories", placeholder="Escolha experiências", on_change=_remember_filters)
        matches = filter_destinations(
            discovery,
            country=None if country == "Todos os países" else country,
            categories=categories,
            query=query,
            selected=selected,
        )
        st.caption(_result_caption(matches))
        st.caption("Atividades de referência; horários e preços de 2027 ainda não confirmados." if stage == ITALY_STAGE else
                   "Resultados do catálogo; não é uma lista de viagens ferroviárias confirmadas.")
        page_size = 12
        pages = max(1, (len(matches)+page_size-1)//page_size)
        page = snapshot["ux501_page"]
        if not isinstance(page, int) or not 1 <= page <= pages:
            page = 1
        snapshot["ux501_page"] = page
        st.session_state[_filter_snapshot_key()] = snapshot
        st.session_state["ux501_page"] = page
        if not matches:
            st.info("Nenhum destino corresponde aos filtros. Experimente outra busca.")
            st.button("Limpar filtros", key="ux137b_clear_filters", on_click=_clear_filters)
            return
        if query or categories or country != "Todos os países":
            st.button("Limpar filtros", key="ux137b_clear_filters", on_click=_clear_filters)
        _render_pagination(page, pages)
        subset = matches[(page-1)*page_size:page*page_size]
    plan = active_plan()
    photos = resolve_destination_photos(subset)
    if stage == ITALY_STAGE:
        from italy_honeymoon_model import load_honeymoon
        italy_prices = load_honeymoon()["prices"]
    for row_index, row_items in enumerate(_destination_rows(subset)):
        with st.container(key=f"ux53_row_destinations_{row_index * 3}"):
            # Avoid empty bordered cards for searches returning 1 or 2 places.
            columns = st.columns(len(row_items), border=True)
            for column, item in zip(columns, row_items):
                with column:
                    photo = photos.get(item["id"])
                    _render_destination_media(item,photo)
                    st.markdown("**"+item["name"]+"** · "+item["country"])
                    # A short, sourced reason to explore: only catalogued
                    # attractions and categories, not invented editorial text.
                    st.caption(_destination_teaser(item))
                    st.caption(availability_label(eligibility[item["id"]], plan))
                    state = _destination_wishlist_state(
                        st.session_state.get("ux502_interests"), item["id"])
                    if state == "saved":
                        st.caption("✓ Na minha lista")
                    elif state == "discarded":
                        st.caption("Destino descartado anteriormente")
                        st.button("Reconsiderar destino",
                                  key="ux502_restore_"+item["id"], type="primary",
                                  width="stretch",
                                  on_click=add_destination, args=(item["id"], global_discovery))
                    else:
                        st.button("Quero conhecer",
                                  key="ux502_add_"+item["id"], type="primary",
                                  width="stretch",
                                  on_click=add_destination, args=(item["id"], global_discovery))
                    with st.container(key=f"ux53_footer_destination_{item['id']}"):
                        with st.expander("Ver atrações e fontes · detalhes", expanded=focused is not None):
                            if photo and photo.get("subject"):
                                st.caption("Na foto: "+photo["subject"])
                            if item["attractions"] and stage == ITALY_STAGE:
                                from italy_honeymoon_ui import render_italy_activity_details
                                records = [a["documentary_record"] for a in item["attractions"]]
                                render_italy_activity_details(records, italy_prices)
                                for record in records:
                                    if not record.get("details"):
                                        st.markdown("- "+record["name"])
                            elif item["attractions"]:
                                for attraction in item["attractions"]:
                                    label = attraction["name"]
                                    if attraction.get("source_url"):
                                        label = "[" + label + "](" + attraction["source_url"] + ")"
                                    if attraction.get("category"):
                                        label += " · " + attraction["category"]
                                    st.markdown("- " + label)
                            else:
                                st.caption("Atrações individuais ainda não cadastradas.")
                            if item.get("source_url"):
                                st.link_button("Consultar fonte turística",item["source_url"])
                            if item.get("stage") == "Itália":
                                for source in item.get("sources", []):
                                    st.caption(source)
                            else:
                                from destination_village_research_ui import render_village_research
                                render_village_research(item["id"])
                                observations = item.get("journey_observations", [])
                                if observations:
                                    st.markdown("**Amostras de deslocamento · ida e volta**")
                                    st.caption("Amostras datadas entre pontos aproximados. "
                                               "Não confirmam operação no outono de 2027, tarifa ou última milha. "
                                               "Janela bruta não desconta refeições, abertura ou acesso à atração.")
                                    base_names = {"colmar": "Colmar", "selestat": "Sélestat",
                                                  "strasbourg": "Strasbourg", "mulhouse": "Mulhouse"}
                                    for obs in sorted(observations, key=lambda o: (o["service_date"], o["base_id"])):
                                        ida, volta = obs["outbound"], obs["inbound"]
                                        day = date.fromisoformat(obs['service_date'])
                                        weekday = 'sábado' if day.weekday() == 5 else 'domingo'
                                        metrics = journey_observation_metrics(obs)
                                        travel_h, travel_m = divmod(metrics['travel_minutes'], 60)
                                        visit_h, visit_m = divmod(metrics['visit_window_minutes'], 60)
                                        st.markdown(f"**{base_names[obs['base_id']]} · {weekday}, {day:%d/%m/%Y}** — "
                                                    f"[Ida: {ida['duration_min']} min]({ida['source_url']}) · "
                                                    f"[Volta: {volta['duration_min']} min]({volta['source_url']})")
                                        method = ("primeira opção do dia" if obs["selection"] == "first_same_day"
                                                  else "menor duração entre opções retornadas")
                                        st.markdown(f"Transporte total: **{travel_h}h{travel_m:02d}** · "
                                                    f"Janela bruta: **{visit_h}h{visit_m:02d}**")
                                        st.caption(f"{method} · {ida['transfers']}/{volta['transfers']} trocas · "
                                                   f"{obs['corridor']}. {obs['notes']}")
                                render_data8_destination_preview(
                                    item["id"], attraction_names={
                                        a["id"]:a["name"] for a in item["attractions"]})
    if focused is None:
        _render_pagination(page, pages, bottom=True)
