"""FIN16 documentary counts, isolated from financial and recommendation inputs."""
import json
from pathlib import Path

INDEX = Path(__file__).resolve().parent / "docs/audits/fin16_consolidated_research_index_2026_12.json"
BASES = frozenset(("benfeld", "brumath", "rouffach", "barr", "chatenois"))


def project_fin16_context(index):
    if index["scope"] != "audit_only_not_financial_input" or index["schema_version"] != 1:
        raise ValueError("Unexpected FIN16 evidence scope")
    if set(index["bases"]) != BASES:
        raise ValueError("Unexpected FIN16 base universe")
    result = {}
    seen = set()
    for base, row in index["bases"].items():
        ids = row["documentary_ids"]
        if not isinstance(ids, list) or any(not isinstance(i, str) or not i for i in ids):
            raise ValueError("Invalid documentary IDs")
        if len(set(ids)) != len(ids) or seen.intersection(ids):
            raise ValueError("Duplicate documentary ID")
        seen.update(ids)
        counts = {}
        for key in ("wifi_and_explicit_workspace", "wifi_and_dining_table_needing_adequacy_confirmation", "exact_fin14_matches", "excluded_or_grouped"):
            values = row[key]
            if not isinstance(values, list) or len(set(values)) != len(values) or not set(values) <= set(ids):
                raise ValueError("Invalid documentary subset")
            counts[key] = len(values)
        if set(row["wifi_and_explicit_workspace"]) & set(row["wifi_and_dining_table_needing_adequacy_confirmation"]):
            raise ValueError("Overlapping workspace classes")
        if type(row["qualified"]) is not int or row["qualified"] != 0:
            raise ValueError("FIN16 contextual snapshot cannot admit quotes")
        result[base] = {"documentary_records": len(ids), **counts, "qualified": 0}
    checks = index["checks"]
    if (checks["unique_ids"] != len(seen) or checks["qualified_count"] != 0
            or checks["target_total_count"] != 0 or checks["physical_identity_count_certified"] is not False):
        raise ValueError("Inconsistent FIN16 contextual snapshot")
    return result


def load_fin16_context():
    return project_fin16_context(json.loads(INDEX.read_text(encoding="utf-8")))


# Editorial shortlist: source record and batch, not an offer ranking.
# Prices remain literal contextual labels, never numeric financial inputs.
SHORTLIST = {
    "benfeld": (
        ("airbnb-1236163065364897078", "Logement centre-ville", "https://www.airbnb.fr/rooms/1236163065364897078", "02_workspace_housing",
         "Wi-Fi, escrivaninha no quarto, mesa na sala, lavadora privativa e cozinha anunciados. Sem preço integral."),
        ("airbnb-896015276947091188", "Maison de Rosita", "https://www.airbnb.fr/rooms/896015276947091188", "03_large_batch",
         "Wi-Fi, espaço dedicado e lavadora privativa anunciados. Sem preço integral."),
    ),
    "brumath": (
        ("airbnb-1196968531588827870", "Maison de Cathy et Jean-Louis", "https://www.airbnb.fr/rooms/1196968531588827870", "03_large_batch",
         "Wi-Fi, espaço dedicado e lavadora privativa anunciados. Sem preço integral."),
        ("paruvendu-1294596763", "T2 meublé rue des Roses", "https://www.paruvendu.fr/immobilier/location/appartement/1294596763A1KILHAP000", "05_direct_operator_rechecks",
         "€830/mês anunciado, mais €475,53 de agência. Contrato residencial; prazo, Wi-Fi instalado, mesa e lavadora não demonstrados."),
    ),
    "rouffach": (
        ("stayflex-charmant-refuge", "Charmant Refuge", "https://www.stayflex.fr/logements/charmant-refuge-rouffach", "02_workspace_housing",
         "Wi-Fi, espaço dedicado, mesa e lavadora anunciados; diária a partir de €60,50, imposto extra. Sem total para a janela."),
        ("locservice-192632", "Studio meublé entrée indépendante", "https://www.locservice.fr/haut-rhin-68/location-studio-rouffach/192632", "06_contract_and_booking_engines",
         "€425/mês anunciado, caução reembolsável anunciada de €660. Canal residencial anual; duração, casal, cozinha e mesa não comprovados. Wi-Fi e lavadora anunciados; localização da lavadora desconhecida."),
        ("tourism-253001921", "Au Pied des Cigognes", "https://www.massif-des-vosges.fr/sit/253001921-meuble-au-pied-des-cigognes-nathalie-caffier/", "01_opened_housing",
         "€250–340/semana em baixa temporada, limpeza extra; lavadora privativa anunciada. Mesa adequada e Wi-Fi precisam de confirmação; sem preço datado."),
    ),
    "barr": (
        ("airbnb-53685378", "NeoAppart", "https://www.airbnb.fr/rooms/53685378", "01_opened_housing",
         "Fibra, espaço dedicado e lavadora privativa anunciados. Sem preço integral."),
    ),
    "chatenois": (
        ("airbnb-8792610", "Magnifique appartement 90m²", "https://www.airbnb.fr/rooms/8792610", "02_workspace_housing",
         "Wi-Fi, escrivaninha, cadeira ergonômica, mesa de refeições, lavadora e secadora privativas anunciados. Identidade com outros canais pendente; sem preço integral."),
    ),
}


def shortlisted_references(base):
    """Immutable editorial references for display only."""
    return SHORTLIST.get(base, ())
