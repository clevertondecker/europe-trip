"""FIN07C: a read-only diagnosis of the canonical Italy projection."""
from decimal import Decimal
from data_model import money_brl

PLAN_BLOCKERS={"missing_proposal","distribution_mismatch","calendar_conflict"}

def italy_status(report):
    """Describe the actual ledger, not the requested projection mode."""
    blocker=report.get("italy_estimate_blocker")
    origin=report.get("italy_decision_origin","historical")
    fallback=bool(report.get("italy_historical_fallback"))
    code=blocker["code"] if blocker else None
    rows=[r for r in (report.get("rows") or ()) if r.get("category")=="italy"]
    values=[Decimal(str(r["amount_brl"])) for r in rows if r["amount_brl"] is not None]
    total=sum(values,Decimal(0)) if values else None
    if blocker:
        title={"missing_proposal":"Definir a proposta italiana",
               "distribution_mismatch":"Revisar a distribuição italiana",
               "calendar_conflict":"Resolver conflitos do roteiro italiano",
               "catalog_unavailable":"Referências italianas indisponíveis"}[code]
        short=("Provisão histórica mantida — cálculo italiano bloqueado" if fallback else
               "Cálculo italiano bloqueado — sem subtotal fundamentado")
        detail=blocker["detail"]
        if fallback:
            detail+=" A provisão histórica de "+money_brl(report["italy_reference_brl"])+" já está no subtotal da viagem."
        else:
            detail+=" Nenhuma parcela italiana foi quantificada; o subtotal da viagem não representa esse custo."
        detail+=" A margem de segurança de 20% ainda não foi aplicada."
        action=("Revise e adote a distribuição no roteiro; nenhuma reserva será feita." if code in PLAN_BLOCKERS else
                "Atualize o aplicativo ou revise a disponibilidade do catálogo.")
        return {"blocked":True,"code":code,"title":title,"short":short,"detail":detail,"action":action,
                "can_open_plan":code in PLAN_BLOCKERS,"amount_brl":total,"rows":rows}
    if origin=="automatic":
        short="Estimativa fundamentada"+(" parcial" if report.get("italy_estimate_coverage")!="complete" else "")
    elif origin in ("adopted","manual") or report.get("italy_hypothesis_applied"):
        short="Hipótese financeira utilizada"
    else:
        short="Provisão histórica"
    return {"blocked":False,"code":None,"title":"Lua de mel — valores considerados","short":short,
            "detail":"","action":"","can_open_plan":False,"amount_brl":total,"rows":rows}

def open_italy_plan(state):
    """Navigate to the existing Italian proposal editor; no plan/draft writes."""
    from ux_navigation import set_task
    state.pop("ux125b_focused_guide",None)
    state["ux_improve_view"]="Itália"
    set_task(state,"Meu roteiro","Melhorar meu roteiro")
