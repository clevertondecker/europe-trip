"""Exact DATA54 direct-service captures, not a general new GTFS admission path.

Both retained archives confirm TER 831780 on 2026-12-20. Original rows:
SNCF seq 6→14, exception 002392=1; Fluo seq 7→15, REGEN_1011=1.
Both pickup/dropoff permitted, no frequencies, type 2. Shared operator feed.
"""
CAPTURES = [
    {
        "feed": "sncf",
        "archive_sha256": "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350",
        "retrieved_at": "2026-12-10T23:47:19.502592+00:00",
        "run_id": 48675658940,
        "artifact_id": 16468937908,
        "trip_id": "OCESN831780F1187_F:TER:FR:Line::5ed2f41e-5576-4745-96f5-3682a3f86989::87212027:87214056:15:1705:20270530",
        "calendar_service_id": "002392",
        "origin_stop_id": "StopPoint:OCETrain TER-87214288",
        "destination_stop_id": "StopPoint:OCETrain TER-87214056",
        "origin_stop_sequence": 6,
        "destination_stop_sequence": 14,
        "departure_seconds": 59640,
        "arrival_seconds": 61500,
        "route_type": "2",
        "service_date": "2026-12-20"
    },
    {
        "feed": "fluo_integrated",
        "archive_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22",
        "retrieved_at": "2026-12-10T23:44:24.404196+00:00",
        "run_id": 48675150727,
        "artifact_id": 16469077404,
        "trip_id": "SNCF:OCESN831780F13135804:2619928",
        "calendar_service_id": "REGEN_1011",
        "origin_stop_id": "SNCF:OCETrainTER87214288",
        "destination_stop_id": "SNCF:OCETrainTER87214056",
        "origin_stop_sequence": 7,
        "destination_stop_sequence": 15,
        "departure_seconds": 59640,
        "arrival_seconds": 61500,
        "route_type": "2",
        "service_date": "2026-12-20"
    }
]
ARTIFACT_SHA256 = {
    16468937908: "90e20c147f499e516eeaf40fe7b5b92cd110fcf61febfd67f7abc1c29b4fb32c",
    16469077404: "494f5278faaee5f345bc4bf562a0fba2fd0c9e33f238d3a610835268694973b9",
}


def is_retained_data54_direct(capture):
    return any(capture == retained for retained in CAPTURES)
