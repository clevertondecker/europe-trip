"""Session-only handoffs from honeymoon configuration to shared tasks."""

from itinerary_flow_model import ITALY_STAGE


def open_italian_task(state, task):
    if task == "Configurar lua de mel":
        from ux_navigation import set_from_legacy
        set_from_legacy(state, "Roteiro", "Itália")
    elif task == "Organizar":
        from ux_planning_journey_ui import request_planning
        request_planning(state, "organize", ITALY_STAGE)
    elif task in ("Descobrir", "Minha lista"):
        from ux64_navigation_model import select_public_task
        state["ux501_active_stage"] = ITALY_STAGE
        select_public_task(state, "Explorar", task)
    elif task == "Meus destinos":
        from ux_planning_journey_ui import request_planning
        request_planning(state, "review", ITALY_STAGE)
    else:
        raise ValueError("Atividade italiana inválida")
