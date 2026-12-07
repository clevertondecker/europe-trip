"""FIN05D: a session-only selection, never an adopted price or a saved plan."""
from hashlib import sha256
from housing_finance_model import evidence_token
from rec08_economic_comparison_model import housing_window

PENDING = "fin05d_pending"
ACTIVE = "fin05d_active"
ERROR = "fin05d_error"
PUBLIC_KINDS = ("historical_rec06", "historical_expanded", "monthly_data47b", "structured")


def plan_scope(plan, identity):
    return (identity, plan["plan_id"], plan["base_city"], plan["departure_date"],
            plan["total_days"], plan["italy_days"])


def row_token(row, window, scope):
    # Related-observation counts may change when private quotes are included.
    return evidence_token({k: v for k, v in row.items() if k != "related_observations"},
                          window, scope)


def editor_namespace(plan, identity, base_id, window):
    return "fin02_" + sha256(repr(((plan["plan_id"], identity, base_id), window)).encode()).hexdigest()[:20] + "_"


def request_reference(state, plan, row, window):
    scope = plan_scope(plan, state.get("rec03a_identity"))
    if (row["kind"] not in PUBLIC_KINDS or not row["applicable"] or row["amount"] is None
            or window != housing_window(plan)):
        raise ValueError("Referência não elegível para esta janela")
    state[PENDING] = {"scope": scope, "base_id": row["base_id"], "id": row["id"],
                      "token": row_token(row, window, scope), "window": dict(window)}


def apply_reference_request(state, plan):
    pending = state.pop(PENDING, None)
    if pending is None:
        return False
    from base_scenario_model import base_options
    if (not isinstance(pending, dict)
            or pending.get("scope") != plan_scope(plan, state.get("rec03a_identity"))
            or pending.get("window") != housing_window(plan)
            or pending.get("base_id") not in {x["id"] for x in base_options(include_candidates=True)}):
        state.pop(ACTIVE, None)
        state[ERROR] = "A referência selecionada perdeu a compatibilidade com o roteiro."
        return False
    # Clear only this editor scope before mounting widgets. A new explicit
    # handoff must never reuse an earlier application acknowledgement.
    ns = editor_namespace(plan, state.get("rec03a_identity"), pending["base_id"], pending["window"])
    for key in list(state):
        if isinstance(key, str) and key.startswith(ns):
            state.pop(key, None)
    state[ns + "open"] = True
    city = pending["base_id"]
    days = plan["total_days"] - plan["italy_days"]
    state.update(scenario_base_selected=city, scenario_sidebar=city,
                 ux_last_candidate=city, ux_mode="Simulação", ux_mode_value="Simulação",
                 ux_days=days, ux_days_value=days, unified_stay=days,
                 unified_override_rent=False)
    state.pop("rec03a_rec04_context", None)
    state[ACTIVE] = {**pending, "fresh": True}
    from ux64_navigation_model import select_public_task
    select_public_task(state, "Orçamento", "Simulações")
    return True


def active_reference(state, plan, base_id, window):
    ctx = state.get(ACTIVE)
    if not isinstance(ctx, dict):
        return None
    if (ctx["scope"] != plan_scope(plan, state.get("rec03a_identity"))
            or ctx["base_id"] != base_id or ctx["window"] != window):
        state.pop(ACTIVE, None)
        return None
    return ctx


def matching_reference(ctx, rows, window):
    if ctx is None:
        return None
    return next((r for r in rows if r["id"] == ctx["id"] and r["base_id"] == ctx["base_id"]
                 and r["applicable"] and r["kind"] in PUBLIC_KINDS
                 and row_token(r, window, ctx["scope"]) == ctx["token"]), None)
