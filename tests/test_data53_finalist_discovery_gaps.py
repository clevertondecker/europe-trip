"""DATA53: indicative directional additions, not operational promises."""
from rec06_base_research_model import load_rec06

EXPECTED = {
    ("colmar", "wengen"): (227, 227),
    ("metz", "lauterbrunnen"): (310, 316),
    ("colmar", "bruges_be"): (344, 344),
    ("metz", "bruges_be"): (269, 269),
    ("mulhouse", "oeschinen"): (150, 171),
    ("strasbourg", "oeschinen"): (205, 229),
}


def test_data53_secondary_outbounds_preserve_uncertainty():
    rows = load_rec06()["by_pair"]
    for pair, (minimum, sample) in EXPECTED.items():
        row = rows[pair]
        assert row["kind"] == "secondary_rail_summary"
        assert row["duration_kind"] == "published_route_minimum"
        assert row["duration_min"] == minimum
        assert row["service_sample"]["duration_min"] == sample
        assert sample >= minimum
        assert row["service_date"] is None
        assert row["price_range_eur"] is None
        assert row["return_verified"] is False
        assert row["valid_for_2027"] is False
        assert row["notes"].startswith("DATA53:")
        assert not rows.get(pair[::-1], {}).get("notes", "").startswith("DATA53:")
        if pair[1] == "oeschinen":
            assert row["destination_station"] == "Kandersteg"
            assert "não até o lago" in row["notes"]
