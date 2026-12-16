"""Pure shared presentation for the three public application areas.

UX81 reuses the existing #196 journey classes and CSS tokens rather than
starting a competing component library. These functions NEVER query application
state, perform navigation, persist changes or create interactive HTML controls.
Callers provide projected data and use native Streamlit widgets for actions.
"""
from __future__ import annotations

from formatting import html_safe as _safe

from collections.abc import Mapping, Sequence
from typing import Literal

HeaderVariant = Literal["standard", "compact"]
ActionVariant = Literal["strong", "compact"]
StatusKind = Literal["neutral", "saved", "warning", "disabled"]


def page_header(
    title: str,
    eyebrow: str,
    description: str = "",
    *,
    status_label: str = "",
    status_hint: str = "",
    saved: bool = False,
    tag: str = "",
    variant: HeaderVariant = "standard",
) -> str:
    """Read-only page context; saved is an explicit, already-verified fact."""
    if variant not in ("standard", "compact"):
        raise ValueError("Unknown header variant")
    status = ""
    if status_label:
        dot_kind = "saved" if saved else "local"
        suffix = (f'<span aria-hidden="true"> · </span>{_safe(status_hint)}'
                  if status_hint else "")
        status = (
            '<p class="journey-header__save ui-page-header__status">'
            f'<span class="journey-header__dot journey-header__dot--{dot_kind}" '
            f'aria-hidden="true"></span>{_safe(status_label)}{suffix}</p>'
        )
    summary = (f'<p class="ui-page-header__description">{_safe(description)}</p>'
               if description else "")
    tag_html = (f'<span class="journey-header__tag">{_safe(tag)}</span>'
                if tag else "")
    return (
        f'<header class="journey-header ui-page-header ui-page-header--{variant}" '
        f'aria-label="{_safe(title)}">'
        f'<div><span class="journey-header__eyebrow">{_safe(eyebrow)}</span>'
        f'<h1>{_safe(title)}</h1>{summary}{status}</div>'
        f'{tag_html}</header>'
    )


def kpi_cards(metrics: Sequence[Mapping[str, object]]) -> tuple[str, ...]:
    """Return each card separately for native st.columns and responsive wrapping.

    Metrics MUST come from the caller's existing canonical projections.
    Required fields: name, value. Optional: hint, icon, highlight.
    """
    rendered = []
    for metric in metrics:
        name = metric["name"]
        value = metric["value"]
        icon = metric.get("icon", "•")
        hint = metric.get("hint", "")
        highlighted = bool(metric.get("highlight", False))
        modifier = " journey-stat--highlight" if highlighted else ""
        rendered.append(
            f'<div class="journey-stat ui-kpi-card{modifier}" '
            f'aria-label="{_safe(name)}: {_safe(value)}">'
            f'<div class="journey-stat__icon" aria-hidden="true">{_safe(icon)}</div>'
            '<div class="journey-stat__content">'
            f'<span class="journey-stat__label">{_safe(name)}</span>'
            f'<strong class="journey-stat__value">{_safe(value)}</strong>'
            f'<small>{_safe(hint)}</small></div></div>'
        )
    return tuple(rendered)


def next_action(
    headline: str,
    explanation: str,
    *,
    variant: ActionVariant = "strong",
    eyebrow: str = "PRÓXIMA AÇÃO",
) -> str:
    """Render escaped, self-contained strong or compact action content.

    Strong works without ANY Streamlit key. For content + an interactive CTA
    on one surface, use an opt-in shared shell:
        with st.container(key="ui_action_shell_strong_explorar"):
            st.markdown(next_action(title, detail), unsafe_allow_html=True)
            st.button("Continuar", key="native_cta", type="primary")
    The shell carries the surface and resets its inner strong content to
    transparent. Legacy flow_journey_next is kept as a compatible shell.
    Only native Streamlit widgets own interaction. Compact is self-styled.
    """
    if variant not in ("strong", "compact"):
        raise ValueError("Unknown action variant")
    return (
        f'<div class="journey-next__content ui-next-action ui-next-action--{variant}">'
        '<span class="journey-next__eyebrow">'
        f'<span aria-hidden="true">✦</span> {_safe(eyebrow)}</span>'
        f'<h2>{_safe(headline)}</h2>'
        f'<p>{_safe(explanation)}</p></div>'
    )


def section_heading(
    eyebrow: str,
    title: str,
    description: str = "",
    *,
    variant: HeaderVariant = "standard",
) -> str:
    """Heading for a section, not a second h1/page title."""
    if variant not in ("standard", "compact"):
        raise ValueError("Unknown section variant")
    details = f'<p>{_safe(description)}</p>' if description else ""
    return (
        f'<div class="journey-section-title ui-section-heading '
        f'ui-section-heading--{variant}">'
        f'<span>{_safe(eyebrow)}</span><h2>{_safe(title)}</h2>'
        f'{details}</div>'
    )


def status_indicator(
    status: str,
    *,
    active: bool = False,
    kind: StatusKind = "neutral",
) -> str:
    """Separate domain status from current navigation focus, with text for both."""
    if kind not in ("neutral", "saved", "warning", "disabled"):
        raise ValueError("Unknown status kind")
    focus = ('<span class="journey-step__focus">Em foco</span>' if active else "")
    return (
        '<div class="journey-step__states ui-status-group">'
        f'<span class="journey-step__status ui-status-indicator '
        f'ui-status-indicator--{kind}">{_safe(status)}</span>'
        f'{focus}</div>'
    )


# UX155: country codes are display metadata, never a destination registry.
_COUNTRY_CODES = {
    "itália": "IT", "italia": "IT", "it": "IT",
    "frança": "FR", "franca": "FR", "fr": "FR",
    "suíça": "CH", "suica": "CH", "ch": "CH",
    "alemanha": "DE", "de": "DE",
    "luxemburgo": "LU", "lu": "LU",
    "bélgica": "BE", "belgica": "BE", "be": "BE",
    "países baixos": "NL", "paises baixos": "NL", "nl": "NL",
}


def country_flag(country):
    """Return a decorative flag for a supported, explicitly identified country."""
    code = _COUNTRY_CODES.get(country.strip().casefold()) if isinstance(country, str) else None
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code) if code else ""


def destination_flags(rows):
    """Project country metadata by existing outing identity; conflicts fail closed."""
    from destination_identity import outing_destination_id
    by_id = {}
    for row in rows:
        try:
            key = outing_destination_id(row.get("id"))
        except ValueError:
            continue
        by_id.setdefault(key, set()).add(country_flag(row.get("country")))
    return {key: next(iter(flags)) for key, flags in by_id.items()
            if len(flags) == 1 and "" not in flags}


def flagged_destination_name(name, destination_id, flags):
    """Only a display label: callers retain canonical IDs and unmodified names."""
    from destination_identity import outing_destination_id
    flag = flags.get(outing_destination_id(destination_id), "")
    return flag + " " + name if flag else name
