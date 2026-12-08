"""Initial public screen inventory. Subflows are explicit, not inferred from screenshots."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Scenario:
    id: str
    area: str
    task: str
    marker: str
    subtab: str = ""
    fixture: str = "filled"
    steps: tuple = ()
    marker_css: str = ""

SCENARIOS = (
    Scenario("discover", "Explorar", "Descobrir", "Descobrir destinos"),
    Scenario("discover-italy", "Explorar", "Descobrir", "Descobrir destinos", steps=(("segment","ux501_stage_selector","Lua de mel na Itália"),)),
    Scenario("wishlist", "Explorar", "Minha lista", "Minha lista"),
    Scenario("wishlist-empty", "Explorar", "Minha lista", "Minha lista",fixture="empty"),
    Scenario("compare", "Explorar", "Comparar bases", "Comparar cidades-base"),
    Scenario("comparison-summary", "Explorar", "Comparar bases", "O que pesa na decisão", "Resumo"),
    Scenario("comparison-logistics", "Explorar", "Comparar bases", "Onde cada cidade se destaca?", "Logística"),
    Scenario("comparison-costs", "Explorar", "Comparar bases", "Comparar o custo da estadia", "Custos"),
    Scenario("comparison-routine", "Explorar", "Comparar bases", "Trabalho remoto e rotina", "Rotina"),
    Scenario("comparison-partial", "Explorar", "Comparar bases", "O que pesa na decisão","Resumo",fixture="partial"),
    Scenario("coverage", "Explorar", "Cobertura dos dados", "Estado da pesquisa"),
    Scenario("coverage-pending","Explorar","Cobertura dos dados","",steps=(("segment","ux133a_mode","Pendências"),),marker_css=".st-key-ux133a_pending_query"),
    Scenario("map", "Explorar", "Mapa", "Mapa e destinos"),
    Scenario("overview", "Planejar", "Visão geral", "Nossa viagem"),
    Scenario("destinations", "Planejar", "Meus destinos", "",marker_css=".st-key-flow_journey_metrics"),
    Scenario("destinations-empty", "Planejar", "Meus destinos", "",fixture="empty",marker_css=".st-key-flow_journey_metrics"),
    Scenario("italy-route","Planejar","Visão geral","Preferências da viagem",steps=(("button","ux121_italy_proposal",""),)),
    Scenario("italy-housing","Planejar","Visão geral","Hospedagem e deslocamentos",steps=(("button","ux121_italy_proposal",""),("tab","","Hospedagem e logística"))),
    Scenario("italy-costs","Planejar","Visão geral","Custos da proposta",steps=(("button","ux121_italy_proposal",""),("tab","","Custos"))),
    Scenario("organize", "Planejar", "Organizar", "Organizar nossa viagem"),
    Scenario("organize-europe","Planejar","Organizar","Organizar nossa viagem",steps=(("segment","flow_active_stage","Temporada europeia"),)),
    Scenario("organize-calendar-week","Planejar","Organizar","Organizar nossa viagem",steps=(("segment","flow_active_stage","Temporada europeia"),("segment","ux120_mode","Calendário"),("segment","ux120_calendar_layout","Semanal")),marker_css=".st-key-ux120_calendar_layout"),
    Scenario("organize-calendar-full","Planejar","Organizar","Organizar nossa viagem",steps=(("segment","flow_active_stage","Temporada europeia"),("segment","ux120_mode","Calendário"),("segment","ux120_calendar_layout","Completo")),marker_css=".st-key-ux120_calendar_layout"),
    Scenario("organize-groups","Planejar","Organizar","Organizar nossa viagem",steps=(("segment","flow_active_stage","Temporada europeia"),("segment","ux120_mode","Viagens agrupadas"))),
    Scenario("finance", "Orçamento", "Visão financeira", "Visão financeira",marker_css=".st-key-fin05a_dashboard"),
    Scenario("quotes", "Orçamento", "Cotações", "Cotações"),
    Scenario("quotes-private","Orçamento","Cotações","Cotações",steps=(("tab","","Minhas cotações"),)),
    Scenario("simulations", "Orçamento", "Simulações", "Simulações financeiras"),
    Scenario("simulations-custom","Orçamento","Simulações","Simulações financeiras",steps=(("tab","","Personalizar gastos"),)),
)
AREAS = ("Explorar", "Planejar", "Orçamento")
PROFILES = {"desktop": (1440, 900, "light"), "mobile": (390, 844, "light"),
            "ultrawide": (3440, 1440, "light"), "notebook": (1280, 800, "light"),
            "dark": (1440, 900, "dark")}

def inventory(public_tasks):
    expected = {(area, task) for area, tasks in public_tasks.items() for task in tasks}
    covered = {(s.area, s.task) for s in SCENARIOS}
    if covered != expected:
        raise ValueError("Public navigation inventory drift: " + str(sorted(expected ^ covered)))
    if len({s.id for s in SCENARIOS}) != len(SCENARIOS):
        raise ValueError("Duplicate scenario identifier")
    return sorted(expected)
