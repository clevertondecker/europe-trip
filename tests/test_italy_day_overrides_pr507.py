"""Focused unit tests for PR #507, HEAD 87d95be.

No UI, persistence, financial or integration coverage is claimed.
"""
from copy import deepcopy

import pytest

from italy_personalization_model import (
    carry_day_overrides,
    editorial_day_keys,
    validate_day_overrides,
)


def snapshot(rome=5, coast=8, naples=1, base="maiori", **extra):
    return {
        "rome_nights": rome,
        "coast_nights": coast,
        "naples_nights": naples,
        "coast_base_proposed": base,
        **extra,
    }


@pytest.mark.parametrize("rome,coast,naples", [
    (3, 6, 0), (4, 6, 1), (5, 8, 1), (5, 9, 0), (1, 12, 1),
])
def test_keys_match_days_and_are_unique(rome, coast, naples):
    keys = editorial_day_keys(snapshot(rome, coast, naples))
    assert len(keys) == rome + coast + naples + 1
    assert len(set(keys)) == len(keys)
    assert keys[0] == "arrival:rome"
    assert keys[rome] == "transfer:rome:maiori"
    assert keys[-1] == ("departure:naples" if naples else "departure:maiori")
    if naples:
        assert keys[rome + coast] == "transfer:maiori:naples"


def test_transition_override_moves_with_stay_boundary():
    old = snapshot(day_overrides={"transfer:rome:maiori": {
        "kind": "transfer", "mode": "multimodal", "title": "Roma - Salerno - Maiori",
    }})
    new = snapshot(rome=4, coast=9)
    assert editorial_day_keys(old).index("transfer:rome:maiori") == 5
    assert editorial_day_keys(new).index("transfer:rome:maiori") == 4
    assert carry_day_overrides(old, new) == old["day_overrides"]


def test_preserves_relative_coastal_day_and_is_pure():
    old = snapshot(day_overrides={"stay:maiori:2": {"kind": "rest", "title": "Praia"}})
    before = deepcopy(old)
    new = snapshot(rome=4, coast=9)
    before_new = deepcopy(new)
    result = carry_day_overrides(old, new)
    result["stay:maiori:2"]["title"] = "changed"
    assert old == before
    assert new == before_new


@pytest.mark.parametrize("old,new", [
    (snapshot(day_overrides={"stay:rome:4": {"kind": "rest"}}), snapshot(rome=4, coast=9)),
    (snapshot(day_overrides={"transfer:rome:maiori": {"mode": "rail"}}), snapshot(base="minori")),
    (snapshot(day_overrides={"departure:naples": {"mode": "air"}}), snapshot(coast=9, naples=0)),
    (snapshot(day_overrides={"transfer:maiori:naples": {"mode": "bus"}}), snapshot(coast=9, naples=0)),
    (snapshot(day_overrides={"stay:unknown:1": {"kind": "free"}}), snapshot()),
])
def test_removed_or_unknown_identity_requires_review(old, new):
    with pytest.raises(ValueError):
        carry_day_overrides(old, new)


def test_legacy_snapshot_and_empty_overrides():
    validate_day_overrides(snapshot())
    validate_day_overrides(snapshot(day_overrides={}))
    assert carry_day_overrides(snapshot(), snapshot(rome=4, coast=9)) == {}


@pytest.mark.parametrize("mode", ["air", "rail", "bus", "car", "ferry", "multimodal", "other", "a definir"])
def test_supported_manual_modes(mode):
    validate_day_overrides(snapshot(day_overrides={"transfer:rome:maiori": {"mode": mode}}))


@pytest.mark.parametrize("kind", ["arrival", "transfer", "visit", "free", "rest", "departure"])
def test_supported_manual_kinds(kind):
    validate_day_overrides(snapshot(day_overrides={"stay:rome:1": {"kind": kind}}))


def test_custom_destination_is_editorial_only():
    plan = snapshot(day_overrides={"stay:rome:1": {"origin": "Roma", "destination": "Florença"}})
    before = deepcopy(plan)
    validate_day_overrides(plan)
    assert plan == before


@pytest.mark.parametrize("overrides", [
    None, [], "invalid", {"stay:unknown:1": {"kind": "rest"}},
    {"stay:rome:1": {}}, {"stay:rome:1": None},
    {"stay:rome:1": {"overnight": "florence"}},
    {"stay:rome:1": {"mode": "teleport"}},
    {"stay:rome:1": {"kind": "unknown"}},
    {"stay:rome:1": {"title": " "}},
    {"stay:rome:1": {"title": "x" * 551}},
    {"stay:rome:1": {"destination": 42}},
])
def test_rejects_invalid_overrides(overrides):
    with pytest.raises(ValueError):
        validate_day_overrides(snapshot(day_overrides=overrides))
