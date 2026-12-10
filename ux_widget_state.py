"""Session-only widget restoration shared by navigation and research views."""
import streamlit as st


def remember(widget, shadow):
    state = st.session_state
    # A callback may already be queued when another callback invalidates
    # a scoped widget (e.g. FIN04A after a reset or duration change).
    # Both keys are created by restore_widget; never resurrect a cleared
    # shadow or dereference a widget removed earlier in the same event batch.
    if widget not in state or shadow not in state:
        return
    state[shadow] = state[widget]


def restore_widget(widget, shadow, default, valid=None):
    state = st.session_state
    value = state.get(shadow, default)
    if valid is not None and not valid(value):
        value = default
    if state.get(widget) != value:
        state[widget] = value
    state[shadow] = value
    return value


def widget_state(key, default, valid):
    shadow = key + "_shadow"
    restore_widget(key, shadow, default, valid)
    return {"key": key, "on_change": remember, "args": (key, shadow)}


def _remember_navigation(widget, shadow, options):
    """Only valid navigation choices replace the last valid choice."""
    state = st.session_state
    if widget not in state or shadow not in state:
        return
    value = state[widget]
    if value in options:
        state[shadow] = value


def navigation_widget_state(key, options):
    """Deselect is a no-op for single-choice navigation, not generic inputs."""
    shadow = key + "_shadow"
    restore_widget(key, shadow, options[0], lambda v: v in options)
    return {"key": key, "on_change": _remember_navigation,
            "args": (key, shadow, tuple(options))}


def select_comparison_pair(pairs,names,key):
    """A presentation-only selector, shared by the summary and costs.

    No change to canonical city choices, research scope or financial inputs.
    """
    if not pairs:
        return None
    if len(pairs)==1:
        return pairs[0]
    options=[tuple(p["base_ids"]) for p in pairs]
    chosen=st.selectbox("Comparar em detalhe",options,
        format_func=lambda ids:" × ".join(names[b] for b in ids),
        **widget_state(key,options[0],lambda v:v in options))
    return next((p for p in pairs if tuple(p["base_ids"])==chosen),pairs[0])
