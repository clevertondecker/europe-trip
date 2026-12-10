"""DATA53: indicative, directional additions must remain usable without promising travel."""
from rec06_base_research_model import load_rec06

EXPECTED = {
    ("colmar", "wengen"): 228,
    ("metz", "lauterbrunnen"): 316,
    ("colmar", "bruges_be"): 344,
    ("metz", "bruges_be"): 268,
}


def test_data53_secondary_outbounds_preserve_uncertainty():
    rows = load_rec06()["by_pair"]
    for pair, minutes in EXPECTED.items():
        row = rows[pair]
        assert row["kind"] == "secondary_rail_summary"
        assert row["duration_kind"] == "published_route_minimum"
        assert row["duration_min"] == row["service_sample"]["duration_min"] == minutes
        assert row["service_date"] is None
        assert row["price_range_eur"] is None
        assert row["return_verified"] is False
        assert row["valid_for_2027"] is False
        assert row["notes"].startswith("DATA53:")
        assert not rows.get(pair[::-1], {}).get("notes", "").startswith("DATA53:")
