"""Three-area task selector while preserving legacy callback/backup compatibility."""
from __future__ import annotations
import streamlit as st
from ux64_navigation_model import PUBLIC_TASKS,public_area,public_task,select_public_task

PUBLIC_WIDGET="ux64_public_task"
SECONDARY_WIDGET="ux64_secondary_task"


def _widget_context(state):
    area=public_area(state.get("ux_area"))
    current=public_task(state.get("ux_area"),state.get("ux_section"),state.get("ux502_view"))
    return area,current,SECONDARY_WIDGET if current is None else PUBLIC_WIDGET


def apply_widget_change(state,key,rendered_area):
    """Ignore events from a selector that belongs to a previous route context."""
    area,_,active_key=_widget_context(state)
    if key!=active_key or rendered_area!=area:
        return
    selected=state.get(key)
    if selected in PUBLIC_TASKS[area]:
        select_public_task(state,area,selected)
    # Deselecting an active tab is a no-op; render restores the canonical task.


def _changed(key,area):
    apply_widget_change(st.session_state,key,area)


def render_public_task_tabs():
    area,current,key=_widget_context(st.session_state)
    # Secondary tools have no selected public task. Mount a distinct native
    # widget instead of resetting the selected public widget to None in place:
    # an old browser value must not become a navigation intent on a later rerun.
    if st.session_state.get(key)!=current:
        st.session_state[key]=current
    if area=="Planejar" and current in PUBLIC_TASKS[area]:
        # Marker only for the three public planning tasks; not secondary tools.
        with st.container(key="ux149_planning_navigation",gap="xxsmall"):
            st.segmented_control("Atividade",list(PUBLIC_TASKS[area]),
                                 key=key,selection_mode="single",
                                 on_change=_changed,args=(key,area))
    else:
        st.segmented_control("Atividade",list(PUBLIC_TASKS[area]),
                             key=key,selection_mode="single",
                             on_change=_changed,args=(key,area))
