"""Initial public screen inventory. Subflows are explicit, not inferred from screenshots."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Scenario:
    id: str
    area: str
    task: str
    marker: str
    subtab: str = ""

SCENARIOS = (
    Scenario("discover", "Explorar", "Descobrir", "Descobrir lugares"),
    Scenario("wishlist", "Explorar", "Minha lista", "Minha lista"),
    Scenario("compare", "Explorar", "Comparar bases", "Comparar cidades-base"),
    Scenario("comparison-summary", "Explorar", "Comparar bases", "O que pesa na decisão", "Resumo"),
    Scenario("comparison-logistics", "Explorar", "Comparar bases", "Logística", "Logística"),
    Scenario("comparison-costs", "Explorar", "Comparar bases", "Custos", "Custos"),
    Scenario("comparison-routine", "Explorar", "Comparar bases", "Rotina", "Rotina"),
    Scenario("coverage", "Explorar", "Cobertura dos dados", "Estado da pesquisa"),
    Scenario("map", "Explorar", "Mapa", "Mapa e destinos"),
    Scenario("overview", "Planejar", "Visão geral", "Pendências e continuidade"),
    Scenario("destinations", "Planejar", "Meus destinos", "Meu roteiro"),
    Scenario("organize", "Planejar", "Organizar", "Organizar nossa viagem"),
    Scenario("finance", "Orçamento", "Visão financeira", "Abrir simulações"),
    Scenario("quotes", "Orçamento", "Cotações", "Cotações"),
    Scenario("simulations", "Orçamento", "Simulações", "Simulações financeiras"),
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
