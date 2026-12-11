"""DATA55: exact reviewed seasonal Fluo line 500 return; not a generic bus gate."""

SOURCE = "https://storage.googleapis.com/is-wp-130-prod/uploads-prod/2026/02/FH-Ligne-500-2026-web.pdf"


def validate_reviewed_bus_return(row):
    # Published timetable p. 1: 20 December is an orange six-trip day;
    # last scheduled castle departure 15:35, Sélestat station arrival 16:05.
    sample = {"date": "2026-12-20", "departure_local": "15:35",
              "arrival_local": "16:05", "duration_min": 30, "transfers": 0}
    expected = {
        "base_id": "haut_koenigsbourg", "destination_id": "selestat",
        "direction_scope": "destination_to_base", "mode": "multimodal",
        "kind": "official_bus_timetable", "duration_kind": "service_duration",
        "origin_station": "Haut-Koenigsbourg Château",
        "destination_station": "Sélestat Gare SNCF", "source_url": SOURCE,
        "service_date": "2026-12-20", "checked_at": "2026-12-10",
        "duration_min": 30, "average_min": None, "price_range_eur": None,
        "price_scope": None, "valid_for_2027": False, "return_verified": False,
        "service_sample": sample,
    }
    if (any(k not in row or row[k] != value for k, value in expected.items())
            or any(k in row for k in ("source_crosscheck", "connection_review",
                                      "legacy_reconciliation", "composition_id"))):
        raise ValueError("Invalid reviewed DATA55 seasonal bus return")
