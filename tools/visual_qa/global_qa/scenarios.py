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
    base_count: int = 2

SCENARIOS = (
    Scenario("discover", "Explorar", "Descobrir", "Descobrir destinos"),
    Scenario("discover-italy", "Explorar", "Descobrir", "Descobrir destinos", steps=(("segment","ux501_stage_selector","Lua de mel na Itália"),)),
    Scenario("discover-filtered","Explorar","Descobrir","Descobrir destinos",steps=(("fill","ux501_search","Colmar"),),marker_css=".st-key-ux53_row_destinations_0"),
    Scenario("discover-no-results","Explorar","Descobrir","Nenhum destino corresponde aos filtros. Experimente outra busca.",steps=(("fill","ux501_search","qa02-no-result-xyz"),),marker_css=".st-key-ux137b_clear_filters button"),
    Scenario("discover-details","Explorar","Descobrir","Descobrir destinos",steps=(("fill","ux501_search","Colmar"),("expand","","Ver atrações e fontes · detalhes"))),
    Scenario("wishlist", "Explorar", "Minha lista", "Minha lista"),
    Scenario("wishlist-empty", "Explorar", "Minha lista", "Minha lista",fixture="empty"),
    Scenario("compare", "Explorar", "Comparar bases", "Comparar cidades-base"),
    Scenario("compare-catalog","Explorar","Comparar bases","Catálogo de cidades-base",steps=(("confirm_scope","",""),("segment","rec03a_catalog_mode","Todas as cidades"))),
    Scenario("compare-suggestions","Explorar","Comparar bases","Sugestões automáticas para seus destinos",steps=(("confirm_scope","",""),)),
    Scenario("compare-dense-suggestions","Explorar","Comparar bases","Sugestões automáticas para seus destinos",fixture="dense",steps=(("confirm_scope","",""),)),
    Scenario("comparison-summary", "Explorar", "Comparar bases", "O que pesa na decisão", "Resumo"),
    Scenario("comparison-three","Explorar","Comparar bases","O que pesa na decisão","Resumo",base_count=3),
    Scenario("comparison-five","Explorar","Comparar bases","O que pesa na decisão","Resumo",base_count=5),
    Scenario("comparison-logistics", "Explorar", "Comparar bases", "Onde cada cidade se destaca?", "Logística"),
    Scenario("comparison-costs", "Explorar", "Comparar bases", "Comparar o custo da estadia", "Custos"),
    Scenario("comparison-routine", "Explorar", "Comparar bases", "Trabalho remoto e rotina", "Rotina"),
    Scenario("comparison-partial", "Explorar", "Comparar bases", "O que pesa na decisão","Resumo",fixture="partial"),
    Scenario("comparison-dense-two","Explorar","Comparar bases","O que pesa na decisão","Resumo",fixture="dense"),
    Scenario("comparison-dense-three","Explorar","Comparar bases","O que pesa na decisão","Resumo",fixture="dense",base_count=3),
    Scenario("comparison-dense-logistics","Explorar","Comparar bases","Onde cada cidade se destaca?","Logística",fixture="dense"),
    Scenario("coverage", "Explorar", "Cobertura dos dados", "Estado da pesquisa"),
    Scenario("coverage-transport","Explorar","Cobertura dos dados","Estado da pesquisa",steps=(("segment","ux133a_area","Transporte"),)),
    Scenario("coverage-attractions","Explorar","Cobertura dos dados","Estado da pesquisa",steps=(("segment","ux133a_area","Atrações"),)),
    Scenario("coverage-pending","Explorar","Cobertura dos dados","",steps=(("segment","ux133a_mode","Pendências"),),marker_css=".st-key-ux133a_pending_query"),
    Scenario("map", "Explorar", "Mapa", "Mapa e destinos"),
    Scenario("overview", "Planejar", "Visão geral", "Nossa viagem"),
    Scenario("destinations", "Planejar", "Meus destinos", "",marker_css=".st-key-flow_journey_metrics"),
    Scenario("research-tasks","Planejar","Visão geral","Pesquisas, decisões & próximos passos",steps=(("expand","","Pendências e continuidade"),("button","home_next_tasks","")),marker_css=".st-key-tasks_priority_new"),
    Scenario("research-decisions","Planejar","Visão geral","Pesquisas, decisões & próximos passos",steps=(("expand","","Pendências e continuidade"),("button","ux125_home_decisions",""))),
    Scenario("destinations-empty", "Planejar", "Meus destinos", "",fixture="empty",marker_css=".st-key-flow_journey_metrics"),
    Scenario("destinations-review-agenda", "Planejar", "Meus destinos", "",fixture="review-agenda",marker_css=".st-key-flow_journey_metrics"),
    Scenario("italy-route","Planejar","Visão geral","Preferências da viagem",steps=(("button","ux121_italy_proposal",""),)),
    Scenario("italy-day-editor","Planejar","Visão geral","Observações pessoais",
             steps=(("button","ux121_italy_proposal",""),("button","ita05c_edit_day_2",""))),
    Scenario("italy-generated","Planejar","Visão geral","Nossa lua de mel · roteiro diário",steps=(("button","ux121_italy_proposal",""),("button","ita05c_apply_program",""))),
    Scenario("italy-fifteen","Planejar","Visão geral","Nossa lua de mel · roteiro diário",steps=(("button","ux121_italy_proposal",""),("slider","Duração da lua de mel","15"),("button","ita05c_apply_program",""))),
    Scenario("italy-review","Planejar","Visão geral","Revisar a proposta antes de incluir",steps=(("button","ux121_italy_proposal",""),("button","ita05c_apply_program",""),("button","italy_starter_open",""))),
    Scenario("italy-housing","Planejar","Visão geral","Hospedagem e deslocamentos",steps=(("button","ux121_italy_proposal",""),("tab","","Hospedagem e logística"))),
    Scenario("italy-costs","Planejar","Visão geral","Custos da proposta",steps=(("button","ux121_italy_proposal",""),("tab","","Custos"))),
    Scenario("organize", "Planejar", "Organizar", "Organizar nossa viagem"),
    Scenario("organize-europe","Planejar","Organizar","Organizar nossa viagem",steps=(("segment","flow_active_stage","Temporada europeia"),)),
    Scenario("organize-calendar-week","Planejar","Organizar","Organizar a nossa viagem",steps=(("segment","flow_active_stage","Temporada europeia"),("segment","ux120_mode","Calendário"),("segment","ux120_calendar_layout","Semanal")),marker_css=".st-key-ux120_calendar_layout"),
    Scenario("organize-calendar-full","Planejar","Organizar","Calendário completo · pesquisa e sugestões. Para organizar os dias do roteiro, use Semanal.",steps=(("segment","flow_active_stage","Temporada europeia"),("segment","ux120_mode","Calendário"),("segment","ux120_calendar_layout","Completo")),marker_css=".st-key-ux120_calendar_layout"),
    Scenario("organize-groups","Planejar","Organizar","Organizar viagens de fim de semana",steps=(("segment","flow_active_stage","Temporada europeia"),("segment","ux120_mode","Viagens agrupadas"))),
    Scenario("organize-groups-filled","Planejar","Organizar","Escapada de fim de semana · QA",fixture="grouped",steps=(("segment","flow_active_stage","Temporada europeia"),("segment","ux120_mode","Viagens agrupadas")),marker_css=".st-key-ux49_edit_weekend-qa02-group"),
    Scenario("finance", "Orçamento", "Visão financeira", "Visão financeira",marker_css=".st-key-fin05a_dashboard"),
    Scenario("quotes", "Orçamento", "Cotações", "Cotações"),
    Scenario("quotes-private","Orçamento","Cotações","Cotações",steps=(("tab","","Minhas cotações"),)),
    Scenario("quotes-access","Orçamento","Cotações","Cotações",fixture="quote-linked",
             steps=(("tab","","Minhas cotações"),),marker_css=".st-key-ux38_load"),
    Scenario("quotes-sources","Orçamento","Cotações","Cotações",
             steps=(("expand_exact","","Fontes de hospedagem"),("expand_exact","","Composição da moradia"))),
    Scenario("quotes-linked","Orçamento","Cotações","Cotações",fixture="quote-linked",
             steps=(("tab","","Minhas cotações"),("button","ux38_load",""))),
    Scenario("simulations", "Orçamento", "Simulações", "Simulações financeiras",steps=(("simulation","official",""),),marker_css=".st-key-fin04b_primary_estimate"),
    Scenario("simulations-history","Orçamento","Simulações","Simulações financeiras",
             steps=(("simulation","official",""),("expand_exact","","Detalhes financeiros e auditoria"),
                    ("expand_exact","","Referência histórica e conciliação"))),
    Scenario("simulations-outings", "Orçamento", "Simulações", "Simulações financeiras", steps=(("simulation","official",""),("outing_consultation","","")),marker_css=".st-key-fin04b_primary_estimate"),
    Scenario("simulations-outings-grouped", "Orçamento", "Simulações", "Simulações financeiras", fixture="grouped",steps=(("simulation","official",""),("outing_consultation","","")),marker_css=".st-key-fin04b_primary_estimate"),
    Scenario("simulations-alternative","Orçamento","Simulações","Simulações financeiras",steps=(("simulation","changed",""),),marker_css=".st-key-fin05c_comparison"),
    Scenario("simulations-custom","Orçamento","Simulações","Simulações financeiras",steps=(("simulation","changed",""),("tab","","Itália"))),
    Scenario("simulations-handoffs","Orçamento","Visão financeira","Simulações financeiras",fixture="financial",
             steps=(("financial_handoffs","",""),),marker_css=".st-key-ux140_stay_summary"),
)
AREAS = ("Explorar", "Planejar", "Orçamento")
PROFILES = {"desktop": (1440, 900, "light"), "mobile": (390, 844, "light"),
            "ultrawide": (3440, 1440, "light"), "notebook": (1280, 800, "light"),
            "dark": (1440, 900, "dark")}

# Representative visual states, not a Cartesian product. Desktop remains
# exhaustive; manual runs can request all scenarios for any light profile.
PRIORITY_SCENARIOS = {
    "mobile": frozenset({
        "discover","discover-italy","discover-details","wishlist","compare",
        "compare-catalog","comparison-summary","comparison-five",
        "comparison-logistics","comparison-costs","comparison-routine",
        "coverage","map","overview","destinations","destinations-review-agenda","italy-generated",
        "italy-fifteen","italy-housing","italy-costs","italy-review","italy-day-editor",
        "organize","organize-calendar-week","organize-groups","organize-groups-filled",
        "finance","quotes","simulations","simulations-alternative","simulations-custom","simulations-handoffs",
        "simulations-outings","simulations-outings-grouped","quotes-linked",
        "comparison-dense-two","comparison-dense-three","comparison-dense-logistics",
    }),
    "ultrawide": frozenset({
        "discover","compare-catalog","comparison-summary","comparison-five",
        "comparison-logistics","comparison-costs","coverage","map",
        "overview","destinations","destinations-review-agenda","italy-generated","italy-fifteen","organize-calendar-full",
        "finance","simulations-alternative","simulations-custom","simulations-handoffs",
        "quotes","simulations-outings","simulations-outings-grouped","quotes-linked",
        "comparison-dense-two","comparison-dense-three","comparison-dense-logistics",
    }),
}

def select_scenarios(profile, area, requested=None, *, priority_only=False):
    if profile not in PROFILES or area not in ("all", *AREAS):
        raise ValueError("Unknown capture profile or area")
    valid = {s.id for s in SCENARIOS}
    if requested is not None and (not requested or not set(requested)<=valid):
        raise ValueError("Unknown or empty requested scenarios")
    if priority_only and profile not in PRIORITY_SCENARIOS:
        raise ValueError("Priority matrix is defined only for mobile and ultrawide")
    allowed = PRIORITY_SCENARIOS[profile] if priority_only else valid
    if not allowed<=valid:
        raise ValueError("Priority matrix contains unknown scenario IDs")
    selected = [s for s in SCENARIOS if (area=="all" or s.area==area)
                and s.id in allowed and (requested is None or s.id in requested)]
    if not selected:
        raise ValueError("No scenarios selected")
    return selected

def inventory(public_tasks):
    expected = {(area, task) for area, tasks in public_tasks.items() for task in tasks}
    covered = {(s.area, s.task) for s in SCENARIOS}
    if covered != expected:
        raise ValueError("Public navigation inventory drift: " + str(sorted(expected ^ covered)))
    if len({s.id for s in SCENARIOS}) != len(SCENARIOS):
        raise ValueError("Duplicate scenario identifier")
    return sorted(expected)
