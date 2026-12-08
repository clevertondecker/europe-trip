"""Pure data and calculation helpers for the Streamlit travel dashboard."""
from __future__ import annotations

from formatting import brl, REQUIRED

import json
from pathlib import Path
from typing import Any

DATA_FILE = Path(__file__).resolve().parent / "data" / "trip.json"
STATUS_LABEL = {"roteiro_proposto": "Roteiro proposto", "candidata": "Em avaliação", "opcional": "Passeio possível"}
STATUS_COLORS = {"roteiro_proposto": [26, 98, 110, 210], "candidata": [192, 130, 65, 210], "opcional": [105, 127, 151, 190]}


def load_data(path: Path = DATA_FILE) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def money_brl(value: float | int) -> str:
    return brl(value, decimals=2, missing=REQUIRED)


def select_places(places: list[dict], countries: list[str] | None = None, statuses: list[str] | None = None) -> list[dict]:
    return [p for p in places if (not countries or p["country"] in countries) and (not statuses or p["status"] in statuses)]


def calculate_scenario(scenario: dict, rent_increase_eur: float = 0, charged_months: int = 2, eur_brl: float = 6.3) -> dict:
    """Hypothetical rent delta; not a replacement for formula-based spreadsheet scenario modeling."""
    if charged_months < 0 or eur_brl <= 0 or rent_increase_eur < 0:
        raise ValueError("Valores negativos não são válidos nesta simulação")
    change_brl = round(rent_increase_eur * charged_months * eur_brl, 2)
    new_total = scenario["reported_total_brl"] + change_brl
    subtotal = sum(item["amount"] for item in scenario["components"])
    return {"base": scenario["reported_total_brl"], "delta": change_brl, "total": new_total,
            "balance": round(scenario["cap_brl"] - new_total, 2), "component_sum": subtotal,
            "rounding_difference": round(scenario["reported_total_brl"] - subtotal, 2)}


def get_scenario(data: dict, scenario_id: str) -> dict:
    return next(s for s in data["budget_scenarios"] if s["id"] == scenario_id)

def general_expense_references(data=None):
    """Optional public evidence; never part of historical component arithmetic."""
    from copy import deepcopy
    from math import isfinite
    from evidence_validation import is_https_url, parse_iso_date
    rows=(load_data() if data is None else data).get("general_expense_references", [])
    seen=set()
    for row in rows:
        if (not row["id"] or row["id"] in seen or row["category"]!="insurance"
                or not row["name"] or not row["conditions"] or not is_https_url(row["source_url"])):
            raise ValueError("Referência geral inválida")
        parse_iso_date(row["checked_at"])
        amount=row["amount"]
        if amount is None:
            if row["currency"] is not None or row["unit"]!="unknown":
                raise ValueError("Preço desconhecido não possui moeda ou unidade")
        elif (type(amount) not in (int,float) or not isfinite(amount) or amount<=0
              or (row["currency"],row["unit"]) not in {("USD","person_28_days"),("BRL","person_90_days")}):
            raise ValueError("Preço contextual inválido")
        seen.add(row["id"])
    return deepcopy(rows)
