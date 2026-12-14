"""Explicit immutable pre-expansion catalog input for historical audit reproduction."""
from pathlib import Path
from attractions_model import load_attractions, load_base_routes

INPUTS = Path(__file__).resolve().parents[1] / "docs/audits/2026-11-17-rail-attraction-gaps/inputs"

def historical_catalog():
    return load_attractions(INPUTS / "attractions_2027.json")

def historical_routes():
    return load_base_routes(INPUTS / "base_destination_routes_2027.json")


def historical_audit_inputs():
    """Arguments for pure audit models; only tooling selects the frozen files."""
    return {"catalog": historical_catalog(), "legacy": historical_routes(), "include_regional": False}
