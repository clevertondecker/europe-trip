"""Regression contract: honeymoon wishes must not affect base comparison."""
from copy import deepcopy

from comparison_destinations_model import (
    active_ids, comparison_items, project_comparison_destinations,
)
from ux502_destination_interests_model import (
    empty_interests, export_interests, import_interests,
    selected_destinations_for_comparison, set_interest, remove_interest,
)


def test_mixed_interests_do_not_change_european_comparison(monkeypatch):
    from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
    discovery = {"destinations": [{"id": key} for key in (
        "italy_rome", "italy_maiori", "interlaken", "strasbourg", "freiburg",
    )]}
    discovery["destinations"].append({"id": "research_only_italy", "stage": ITALY_STAGE})
    european = empty_interests()
    for key, priority in (
        ("interlaken", "must_visit"), ("strasbourg", "interested"),
        ("freiburg", "interested"),
    ):
        european = set_interest(european, key, priority, discovery)
    mixed = deepcopy(european)
    for key in ("italy_rome", "italy_maiori", "research_only_italy"):
        mixed = set_interest(mixed, key, "must_visit", discovery)
    plan = {"plan_id": "test"}
    monkeypatch.setattr("itinerary_flow_model.selected_rows", lambda *_: [
        {"id": "italy_rome", "name": "Roma", "stage": ITALY_STAGE},
        {"id": "strasbourg", "name": "Strasbourg", "stage": FRANCE_STAGE},
    ])
    baseline = project_comparison_destinations(european, plan, discovery, {})
    assert set(active_ids(baseline, discovery)) == {
        "interlaken", "strasbourg", "freiburg",
    }
    for document in (
        mixed,
        set_interest(mixed, "italy_rome", "discarded", discovery),
        remove_interest(mixed, "italy_maiori", discovery),
    ):
        projected = project_comparison_destinations(document, plan, discovery, {})
        assert projected.entries == baseline.entries
        assert projected.unmatched == baseline.unmatched
        assert comparison_items(projected, discovery) == comparison_items(baseline, discovery)
        assert comparison_items(document, discovery) == comparison_items(european, discovery)
        assert selected_destinations_for_comparison(document, discovery) == (
            selected_destinations_for_comparison(european, discovery)
        )
    assert import_interests(export_interests(mixed, discovery), discovery) == mixed
    assert import_interests(export_interests(european, discovery), discovery) == european


def test_legacy_rome_alias_does_not_enter_comparison():
    discovery = {"destinations": [{"id": "rome"}, {"id": "interlaken"}]}
    wishes = set_interest(empty_interests(), "roma", "must_visit", discovery)
    wishes = set_interest(wishes, "interlaken", "interested", discovery)
    assert selected_destinations_for_comparison(wishes, discovery) == ["interlaken"]
