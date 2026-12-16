"""DATA43D: narrow REC06 contract for reviewed, dated rail compositions.

A retained factual excerpt is a manually transcribed source observation, not raw
HTML, an independent source, or proof of operation. No network access on load.
"""
from datetime import time
from functools import lru_cache
from pathlib import Path
import json
from urllib.parse import urlsplit
from evidence_validation import is_https_url, parse_iso_date

COMPOSED_KIND = "official_composed_rail_schedule"
COMPOSED_DURATION = "composed_schedule_elapsed"
MINIMUM_EDITORIAL_WAIT = 15
_MONTHS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
           "août", "septembre", "octobre", "novembre", "décembre")
_DAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")


# Reviewed editorial station identifiers, not invented UIC codes.
STATION_BINDINGS = {
  "Metz": ["fr:metz-central", "metz", "FR", "metz", "https://www.garesetconnexions.sncf/fr/gares-services/metz"],
  "Paris Est": ["fr:paris-est", "paris", "FR", "paris", "https://www.garesetconnexions.sncf/fr/gares-services/paris-est"],
  "Trier Hbf": ["de:trier-hbf", "trier", "DE", "treves",
            "https://www.bahnhof.de/trier-hbf"],
  "Liège-Guillemins": ["be:liege-guillemins", "liege", "BE", "liege-guillemins",
            "https://www.belgiantrain.be/en/station-information/liege/liege-guillemins"],
  "Arlon": ["be:arlon-central", "arlon", "BE", "arlon",
            "https://www.belgiantrain.be/en/station-information/luxembourg/arlon"],
  "Namur": ["be:namur-central", "namur", "BE", "namur",
            "https://www.belgiantrain.be/en/station-information/namur/namur"],
  "Esch-sur-Alzette": ["lu:esch-central", "esch", "LU", "esch-sur-alzette",
                       "https://www.cfl.lu/fr-FR/network/station/Gare-de-Esch-sur-Alzette"],
  "Nancy": ["fr:nancy-central","nancy","FR","nancy","https://www.garesetconnexions.sncf/fr/gares-services/nancy"],
  "Kehl": ["de:kehl-main","kehl","DE","kehl","https://www.bahnhof.de/en/kehl/departure"],
  "Luxembourg": [
    "lu:luxembourg-central",
    "luxembourg_city",
    "LU",
    "luxembourg",
    "https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/luxembourg-82001000"
  ],
  "Thionville": [
    "fr:thionville-central",
    "thionville",
    "FR",
    "thionville",
    "https://www.garesetconnexions.sncf/fr/gares-services/thionville"
  ],
  "Mulhouse": [
    "fr:mulhouse-ville",
    "mulhouse",
    "FR",
    "mulhouse",
    "https://www.garesetconnexions.sncf/fr/gares-services/mulhouse"
  ],
  "Belfort-Ville": [
    "fr:belfort-ville",
    "belfort",
    "FR",
    "belfort",
    "https://www.garesetconnexions.sncf/fr/gares-services/belfort"
  ],
  "Strasbourg": [
    "fr:strasbourg-central",
    "strasbourg",
    "FR",
    "strasbourg",
    "https://www.garesetconnexions.sncf/fr/gares-services/strasbourg"
  ],
  "Obernai": [
    "fr:obernai-central",
    "obernai",
    "FR",
    "obernai",
    "https://www.garesetconnexions.sncf/fr/gares-services/obernai"
  ],
  "Colmar": [
    "fr:colmar-central",
    "colmar",
    "FR",
    "colmar",
    "https://www.garesetconnexions.sncf/fr/gares-services/colmar"
  ],
  "Annecy": [
    "fr:annecy-central",
    "annecy",
    "FR",
    "annecy",
    "https://www.garesetconnexions.sncf/fr/gares-services/annecy"
  ],
  "Lyon Part Dieu": [
    "fr:lyon-part-dieu",
    "lyon",
    "FR",
    "lyon",
    "https://www.garesetconnexions.sncf/fr/gares-services/lyon-part-dieu"
  ],
  "Angers Saint-Laud": [
    "fr:angers-saint-laud",
    "angers",
    "FR",
    "angers",
    "https://www.garesetconnexions.sncf/fr/gares-services/angers-saint-laud"
  ],
  "Le Mans": [
    "fr:le-mans-central",
    "le_mans",
    "FR",
    "le-mans",
    "https://www.garesetconnexions.sncf/fr/gares-services/mans"
  ],
  "Rennes": [
    "fr:rennes-central",
    "rennes",
    "FR",
    "rennes",
    "https://www.garesetconnexions.sncf/fr/gares-services/rennes"
  ],
  "Saarbrucken Hbf": [
    "de:saarbruecken-hbf",
    "saarbrucken",
    "DE",
    "sarrebruck",
    "https://www.bahnhof.de/saarbruecken-hbf"
  ],
  "Baden-Baden": [
    "de:baden-baden-main",
    "baden_baden",
    "DE",
    "baden-baden",
    "https://www.bahnhof.de/baden-baden"
  ],
  "Karlsruhe Hbf": [
    "de:karlsruhe-hbf",
    "karlsruhe",
    "DE",
    "karlsruhe",
    "https://www.bahnhof.de/karlsruhe-hbf"
  ],
  "Lörrach Hbf": [
    "de:loerrach-hbf",
    "lorrach",
    "DE",
    "loerrach",
    "https://db.info/loerrach-hbf"
  ],
  "Basel Sbb": [
    "ch:basel-sbb",
    "basel",
    "CH",
    "bale",
    "https://www.sbb.ch/en/travel-information/stations/find-station/basel-sbb-station.html"
  ],
  "Interlaken West": [
    "ch:interlaken-west",
    "interlaken",
    "CH",
    "interlaken",
    "https://www.sbb.ch/en/travel-information/stations/find-station/station.7493.interlaken-west.html"
  ],
  "Saverne": [
    "fr:saverne-central",
    "saverne",
    "FR",
    "saverne",
    "https://www.garesetconnexions.sncf/fr/gares-services/saverne"
  ],
  "Offenburg": ["de:offenburg-main","offenburg","DE","offenbourg","https://www.bahnhof.de/offenburg"],
  "Haguenau": ["fr:haguenau-central","haguenau","FR","haguenau","https://www.garesetconnexions.sncf/fr/gares-services/haguenau"],
  "Reims": ["fr:reims-central","reims","FR","reims","https://www.garesetconnexions.sncf/fr/gares-services/reims"],
  "Champagne-Ardenne Tgv": ["fr:champagne-ardenne-tgv","reims","FR","bezannes","https://www.garesetconnexions.sncf/fr/gares-services/champagne-ardenne-tgv"],
  "Besancon Viotte": ["fr:besancon-viotte","besancon","FR","besancon","https://www.garesetconnexions.sncf/fr/gares-services/besancon-viotte"],
  "Selestat": ["fr:selestat-central", "selestat", "FR", "selestat", "https://www.garesetconnexions.sncf/fr/gares-services/selestat"],
  "Saint-Louis": ["fr:saint-louis-central", "saint_louis", "FR", "saint-louis", "https://www.garesetconnexions.sncf/fr/gares-services/saint-louis/infos-pratiques"],
  "Dijon": ["fr:dijon-central","dijon","FR","dijon","https://www.garesetconnexions.sncf/fr/gares-services/dijon"],
  "Freiburg (Breisgau) Hbf": ["de:freiburg-breisgau-hbf","freiburg","DE","fribourg-en-brisgau","https://www.bahnhof.de/freiburg-breisgau-hbf"]
}
PAGE_NAMES = {
  "Paris Est": "Paris",
  "Selestat": "Sélestat",
  "Besancon Viotte": "Besançon",
  "Freiburg (Breisgau) Hbf": "Fribourg-en-Brisgau",
  "Offenburg": "Offenbourg",
  "Champagne-Ardenne Tgv": "Bezannes",
  "Belfort-Ville": "Belfort",
  "Angers Saint-Laud": "Angers",
  "Lyon Part Dieu": "Lyon",
  "Saarbrucken Hbf": "Sarrebruck",
  "Karlsruhe Hbf": "Karlsruhe",
  "Basel Sbb": "Bâle"
}
# Exact directional page identity overrides: path and heading stay coupled.
# SNCF names the feeder destination by station, but the outbound page by town.
REVIEWED_PAGE_OVERRIDES = {
    ("Reims", "Champagne-Ardenne Tgv"): (
        "/train/horaires/reims/champagne-ardenne-tgv", "Reims", "Champagne-Ardenne TGV"),
}
# Explicit reviewed service-direction bindings, not a prefix-based mode inference.
REVIEWED_RAIL_SERVICES = {
    ("TER 96233", "Mulhouse", "Saint-Louis"),
    ("TER 96238", "Mulhouse", "Selestat"),
    ("TER 96238", "Colmar", "Strasbourg"),
    ("TGV INOUI 9530", "Freiburg (Breisgau) Hbf", "Strasbourg"),
    ("TER 30304", "Strasbourg", "Metz"),
    ("TER 96211", "Strasbourg", "Selestat"),
    ("TER 96234", "Colmar", "Strasbourg"),
    ("TER 30429", "Belfort-Ville", "Mulhouse"),
    ("TER 96238", "Mulhouse", "Strasbourg"),
    ("DB SNCF Voyageurs en coopération 9579", "Strasbourg", "Karlsruhe Hbf"),
    ("DB SNCF Voyageurs en coopération 9583", "Strasbourg", "Karlsruhe Hbf"),
    ("TER 30318", "Strasbourg", "Saverne"),
    ("TER 32036", "Strasbourg", "Saverne"),
    ("TER 88780", "Metz", "Thionville"),
    ("TER 88786", "Metz", "Thionville"),
    ("TGV INOUI 2839", "Paris Est", "Metz"),
    ("TER 96254", "Basel Sbb", "Strasbourg"),
    ("TER 96230", "Basel Sbb", "Mulhouse"),
    ("TGV Lyria 9226", "Mulhouse", "Dijon"),
    ("TER 31717", "Obernai", "Strasbourg"),
    ("TER 31617", "Obernai", "Strasbourg"),
    ("TGV INOUI 9879", "Strasbourg", "Dijon"),
    ("TER 31723", "Obernai", "Strasbourg"),
    ("TER 96235", "Strasbourg", "Mulhouse"),
    ("TER 30432", "Mulhouse", "Belfort-Ville"),
    ("TER 30434", "Mulhouse", "Belfort-Ville"),
    ("TER 32930", "Strasbourg", "Haguenau"),
    ("TGV INOUI 5500", "Strasbourg", "Metz"),
    ("TER 30564", "Strasbourg", "Haguenau"),
    ("DB SNCF Voyageurs en coopération 9591", "Paris Est", "Strasbourg"),
    ("DB SNCF Voyageurs en coopération 9583", "Strasbourg", "Baden-Baden"),
    ("TER 96234", "Basel Sbb", "Strasbourg"),
    ("TER 87455", "Strasbourg", "Kehl"),
    ("TGV INOUI 9531", "Strasbourg", "Offenburg"),
    ("TER 30318", "Strasbourg", "Metz"),
    ("TER 96272", "Basel Sbb", "Saint-Louis"),
    ("TER 96272", "Basel Sbb", "Mulhouse"),
    ("TER 96272", "Basel Sbb", "Colmar"),
    ("TER 96272", "Basel Sbb", "Selestat"),
    ("TER 96272", "Basel Sbb", "Strasbourg"),
    ("DB SNCF Voyageurs en coopération 9579", "Paris Est", "Strasbourg"),
    ("TER 87457", "Strasbourg", "Kehl"),
    ("TER 87457", "Strasbourg", "Offenburg"),
    ("TER 96269", "Strasbourg", "Selestat"),
    ("TER 96269", "Strasbourg", "Saint-Louis"),
    ("TER 31631", "Obernai", "Strasbourg"),
    ("TER 96269", "Strasbourg", "Colmar"),
    ("TER 96269", "Strasbourg", "Mulhouse"),
    ("CFF 104", "Basel Sbb", "Freiburg (Breisgau) Hbf"),
    ("TER 30420", "Mulhouse", "Belfort-Ville"),
    ("TER 31712", "Strasbourg", "Obernai"),
    ("TGV INOUI 9879", "Luxembourg", "Mulhouse"),
    ("TGV INOUI 9879", "Luxembourg", "Strasbourg"),
    ("TER 96123", "Mulhouse", "Basel Sbb"),
    ("TER 96253", "Strasbourg", "Colmar"),
    ("TGV Lyria 9211", "Dijon", "Basel Sbb"),
    ("TGV INOUI 5537", "Nancy", "Strasbourg"),
    ("TER 87408", "Kehl", "Strasbourg"),
    ("TER 96209", "Selestat", "Basel Sbb"),
    ("TER 96209", "Saint-Louis", "Basel Sbb"),
    ("TER 30409", "Belfort-Ville", "Mulhouse"),
    ("TER 96209", "Mulhouse", "Basel Sbb"),
    ("TER 94206", "Besancon Viotte", "Dijon"),
    ("TGV INOUI 9898", "Dijon", "Strasbourg"),
    ("TER 39738", "Reims", "Champagne-Ardenne Tgv"),
    ("TGV INOUI vers Bruxelles 9874", "Champagne-Ardenne Tgv", "Strasbourg"),
    ("TGV INOUI 9531", "Strasbourg", "Freiburg (Breisgau) Hbf"),
    ("TER 87412", "Offenburg", "Strasbourg"),
    ("TER 96213", "Strasbourg", "Mulhouse"),
    ("TER 32903", "Haguenau", "Strasbourg"),
    ("TER 39708", "Reims", "Champagne-Ardenne Tgv"),
    ("TGV INOUI 2407 - TGV INOUI 12113", "Champagne-Ardenne Tgv", "Strasbourg"),
    ("TER 31614", "Strasbourg", "Obernai"),
    ("TGV INOUI 2407", "Champagne-Ardenne Tgv", "Strasbourg"),
    ("TER 96249", "Strasbourg", "Mulhouse"),
    ("TER 39656", "Reims", "Champagne-Ardenne Tgv"),
    ("TGV INOUI 5482 - TGV INOUI 5484", "Champagne-Ardenne Tgv", "Strasbourg"),
    ("TGV INOUI 9877", "Luxembourg", "Mulhouse"),
    ("TGV INOUI 9877", "Thionville", "Mulhouse"),
    ("TER 30412", "Mulhouse", "Belfort-Ville"),
    ("TGV INOUI 9877", "Luxembourg", "Strasbourg"),
    ("TGV INOUI 9877", "Thionville", "Strasbourg"),
    ("TER 31612", "Strasbourg", "Obernai"),
    ("TER 31608", "Strasbourg", "Obernai"),
    ("TER 96213", "Strasbourg", "Colmar"),
    ("TGV INOUI 9877", "Strasbourg", "Mulhouse"),
    ("TER 17940", "Annecy", "Lyon Part Dieu"),
    ("TGV INOUI 9898", "Lyon Part Dieu", "Strasbourg"),
    ("TER 31620", "Strasbourg", "Obernai"),
    ("TGV INOUI 9898", "Lyon Part Dieu", "Mulhouse"),
    ("TER 30414", "Mulhouse", "Belfort-Ville"),
    ("TGV INOUI 5482", "Angers Saint-Laud", "Strasbourg"),
    ("TGV INOUI 5482", "Le Mans", "Strasbourg"),
    ("TER 96221", "Strasbourg", "Mulhouse"),
    ("TRAIN NOMAD 39556", "Mulhouse", "Belfort-Ville"),
    ("TER 31622", "Strasbourg", "Obernai"),
    ("TGV INOUI 8052", "Rennes", "Le Mans"),
    ("DB SNCF Voyageurs en coopération 9580", "Baden-Baden", "Strasbourg"),
    ("TER 96227", "Strasbourg", "Mulhouse"),
    ("TER 30426", "Mulhouse", "Belfort-Ville"),
    ("TER 31716", "Strasbourg", "Obernai"),
    ("DB SNCF Voyageurs en coopération 9578", "Karlsruhe Hbf", "Strasbourg"),
    ("TER 86381", "Saarbrucken Hbf", "Strasbourg"),
    ("TER 31710", "Strasbourg", "Obernai"),
    ("TER 96219", "Strasbourg", "Colmar"),
    ("TER 96219", "Strasbourg", "Mulhouse"),
    ("TER 30418", "Mulhouse", "Belfort-Ville"),
    ("TER 96218", "Basel Sbb", "Mulhouse"),
    ("TER 96218", "Basel Sbb", "Strasbourg"),
    ("TER 31616", "Strasbourg", "Obernai"),
    ("TER 30111", "Saverne", "Strasbourg"),
    ("TER 96209", "Strasbourg", "Basel Sbb"),
    ("TER 96215", "Strasbourg", "Basel Sbb"),
    ("TER 96219", "Strasbourg", "Basel Sbb"),
    ("TER 96221", "Strasbourg", "Basel Sbb"),
    ("TER 96227", "Strasbourg", "Basel Sbb"),
    ("TGV INOUI 5482 - TGV INOUI 5484", "Angers Saint-Laud", "Strasbourg"),
    ("TGV INOUI 5482 - TGV INOUI 5484", "Le Mans", "Strasbourg")
}
# A direction is reviewed only when at least one exact service binding exists.
REVIEWED_DIRECTIONS = {(origin, destination) for _, origin, destination in REVIEWED_RAIL_SERVICES}

# DATA44B: reviewed factual cells are versioned separately from executable policy.
# This reference is curated against official PDF tables; never derive it from
# candidate captures at runtime, which would make the equality check circular.
_ANNUAL_REFERENCE = Path(__file__).resolve().parent / "data" / "rec06_reviewed_annual_rail_2026_12.json"


@lru_cache(maxsize=1)
def _annual_reference():
    reference = json.loads(_ANNUAL_REFERENCE.read_text(encoding="utf-8"))
    _validate_annual_reference(reference)
    return reference


# Separate source/calendar for this specifically reviewed CFL train. Never
# apply the Swiss calendar to a Luxembourg service or admit arbitrary PDFs.
_CFL_ANNUAL_REFERENCE = _ANNUAL_REFERENCE.with_name("rec06_reviewed_cfl_rail_2026_12.json")


@lru_cache(maxsize=1)
def _cfl_annual_reference():
    reference = json.loads(_CFL_ANNUAL_REFERENCE.read_text(encoding="utf-8"))
    _validate_annual_reference(reference)
    require(set(reference["services"]) == {"RB 6885"})
    require(reference["calendar"] == {
        "valid_from": "2025-12-14", "valid_until": "2026-12-12",
        "reviewed_service_date": "2026-12-07", "weekday": 0,
        "calendar_source_url": "https://www.mobiliteit.lu/wp-content/uploads/horaires-new/cfl/2025-12-14/60c.pdf?v=20251120",
    })
    reviewed = reference["services"]["RB 6885"]
    require(reviewed["origin"] == "Esch-sur-Alzette" and reviewed["destination"] == "Luxembourg"
            and not reviewed.get("additional_date_reviews")
            and all(page["source_url"] == reference["calendar"]["calendar_source_url"]
                    and page["page"] == 2 for page in reviewed["sections"] + reviewed["calendar_pages"]))
    return reference


# Separate reviewed SNCB source, calendar and service; no generic PDF admission.
_SNCB_ANNUAL_REFERENCE = _ANNUAL_REFERENCE.with_name("rec06_reviewed_sncb_rail_2026_12.json")


@lru_cache(maxsize=2)
def _sncb_annual_reference(origin="Namur"):
    reference = json.loads(_SNCB_ANNUAL_REFERENCE.read_text(encoding="utf-8"))
    _validate_annual_reference(reference)
    require(origin in {"Namur", "Arlon"})
    additional = reference["additional_origin_reviews"]
    require(set(additional) == {"Arlon"})
    if origin == "Arlon":
        # Retained boarding row on the same numbered service; do not infer
        # arbitrary intermediate stations from the Namur–Luxembourg record.
        reference = {**reference, "services": {"IC 2107": additional["Arlon"]}}
        _validate_annual_reference(reference)
    require(set(reference["services"]) == {"IC 2107"})
    require(reference["calendar"] == {
        "valid_from": "2025-12-14", "valid_until": "2026-12-12",
        "reviewed_service_date": "2026-12-07", "weekday": 0,
        "calendar_source_url": "https://www.belgiantrain.be/-/media/files/pdf/support/riv/lines-leaflets/fr/l162-dec2025-fr.ashx",
    })
    reviewed = reference["services"]["IC 2107"]
    require(reviewed["origin"] == origin and reviewed["destination"] == "Luxembourg"
            and not reviewed.get("additional_date_reviews")
            and [p["page"] for p in reviewed["sections"]] == [7]
            and [p["page"] for p in reviewed["calendar_pages"]] == [1, 2, 4, 7]
            and all(p["source_url"] == reference["calendar"]["calendar_source_url"]
                    for p in reviewed["sections"] + reviewed["calendar_pages"]))
    return reference


# Line 42/43 has its own retained timetable and reviewed service.
_SNCB_LIEGE_REFERENCE = _ANNUAL_REFERENCE.with_name("rec06_reviewed_sncb_liege_rail_2026_12.json")


@lru_cache(maxsize=1)
def _sncb_liege_annual_reference():
    reference = json.loads(_SNCB_LIEGE_REFERENCE.read_text(encoding="utf-8"))
    _validate_annual_reference(reference)
    require(set(reference["services"]) == {"IC 5308"})
    require(reference["calendar"] == {
        "valid_from": "2025-12-14", "valid_until": "2026-12-12",
        "reviewed_service_date": "2026-12-07", "weekday": 0,
        "calendar_source_url": "https://www.belgiantrain.be/-/media/files/pdf/support/riv/lines-leaflets/fr/l43-dec2025-fr.ashx",
    })
    reviewed = reference["services"]["IC 5308"]
    require(reviewed["origin"] == "Liège-Guillemins" and reviewed["destination"] == "Luxembourg"
            and not reviewed.get("additional_date_reviews")
            and [p["page"] for p in reviewed["sections"]] == [5]
            and [p["page"] for p in reviewed["calendar_pages"]] == [1, 2, 3, 5]
            and all(p["source_url"] == reference["calendar"]["calendar_source_url"]
                    for p in reviewed["sections"] + reviewed["calendar_pages"]))
    return reference


# Separate CFL line 30 calendar and specifically reviewed feeder.
_CFL_TRIER_REFERENCE = _ANNUAL_REFERENCE.with_name("rec06_reviewed_cfl_trier_rail_2026_12.json")


@lru_cache(maxsize=1)
def _cfl_trier_annual_reference():
    reference = json.loads(_CFL_TRIER_REFERENCE.read_text(encoding="utf-8"))
    _validate_annual_reference(reference)
    require(set(reference["services"]) == {"RE 5104"})
    require(reference["calendar"] == {
        "valid_from": "2025-12-14", "valid_until": "2026-12-12",
        "reviewed_service_date": "2026-12-07", "weekday": 0,
        "calendar_source_url": "https://www.mobiliteit.lu/wp-content/uploads/horaires-new/cfl/2025-12-14/30.pdf?v=20251120",
    })
    reviewed = reference["services"]["RE 5104"]
    require(reviewed["origin"] == "Trier Hbf" and reviewed["destination"] == "Luxembourg"
            and not reviewed.get("additional_date_reviews")
            and [p["page"] for p in reviewed["sections"]] == [3]
            and [p["page"] for p in reviewed["calendar_pages"]] == [3, 4]
            and all(p["source_url"] == reference["calendar"]["calendar_source_url"]
                    for p in reviewed["sections"] + reviewed["calendar_pages"]))
    return reference


def _validate_annual_reference(reference):
    """Validate the independently reviewed source registry before using any entry."""
    try:
        require(type(reference["schema_version"]) is int and reference["schema_version"] == 1
                and reference["scope"] == "reviewed_annual_rail_cells")
        cal = reference["calendar"]
        day = parse_iso_date(cal["reviewed_service_date"])
        require(type(cal["weekday"]) is int and day.weekday() == cal["weekday"]
                and parse_iso_date(cal["valid_from"]) <= day <= parse_iso_date(cal["valid_until"])
                and is_https_url(cal["calendar_source_url"]))
        services = reference["services"]
        require(isinstance(services, dict) and bool(services))
        for service, reviewed in services.items():
            require(isinstance(service, str) and service.strip()
                    and reviewed["origin"] in STATION_BINDINGS
                    and reviewed["destination"] in STATION_BINDINGS
                    and reviewed["calendar_note"].strip()
                    and reviewed["operation_context"].strip())
            additional = reviewed.get("additional_date_reviews", {})
            require(isinstance(additional, dict))
            for key, entry in additional.items():
                extra = entry["calendar"]
                extra_day = parse_iso_date(key)
                require(key != cal["reviewed_service_date"]
                        and extra == {**cal, "reviewed_service_date": key,
                                      "weekday": extra_day.weekday()}
                        and parse_iso_date(cal["valid_from"]) <= extra_day <= parse_iso_date(cal["valid_until"])
                        and type(extra["weekday"]) is int
                        and isinstance(entry["calendar_note"], str) and entry["calendar_note"].strip())
            sections, pages = reviewed["sections"], reviewed["calendar_pages"]
            require(isinstance(sections, list) and bool(sections)
                    and isinstance(pages, list) and bool(pages))
            for page in sections + pages:
                require(type(page["page"]) is int and page["page"] > 0
                        and is_https_url(page["source_url"]))
            for section in sections:
                require(section["service"] == service
                        and section["from"].strip() and section["to"].strip()
                        and minute(section["departure"]) < minute(section["arrival"]))
            for left, right in zip(sections, sections[1:]):
                require(left["to"] == right["from"]
                        and minute(left["arrival"]) <= minute(right["departure"]))
            alias = {"Basel SBB": "Basel Sbb"}
            require(alias.get(sections[0]["from"], sections[0]["from"]) == reviewed["origin"]
                    and alias.get(sections[-1]["to"], sections[-1]["to"]) == reviewed["destination"])
            if "operation_notice_url" in reviewed:
                require(is_https_url(reviewed["operation_notice_url"]))
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("Invalid REC06 annual rail reference") from exc


def _validate_annual_capture(capture, day, checked_at):
    """Validate the specific reviewed annual cells, not arbitrary timetable URLs."""
    reference = (_cfl_annual_reference() if capture.get("service") == "RB 6885"
                 else _sncb_annual_reference(capture.get("page_origin")) if capture.get("service") == "IC 2107"
                 else _sncb_liege_annual_reference() if capture.get("service") == "IC 5308"
                 else _cfl_trier_annual_reference() if capture.get("service") == "RE 5104"
                 else _annual_reference())
    require(capture.get("service") in reference["services"])
    reviewed = reference["services"][capture["service"]]
    sections = capture["annual_sections"]
    require(capture["service_date"] == day.isoformat()
            and parse_iso_date(capture["checked_at"]) <= checked_at
            and capture["source_relation"] == "official_annual_timetable"
            and capture["raw_source_archived"] is False
            and capture["access_method"] == "official_annual_timetable"
            and capture["passenger_option"] == "published_direct_passenger_option"
            and not any(k in capture for k in ("opened_table_date", "indexed_table_date",
                                                "date_heading", "supporting_observations",
                                                "recheck", "rail_mode_evidence"))
            and capture["locator"].strip())
    calendar = capture["annual_calendar"]
    date_review = reviewed.get("additional_date_reviews", {}).get(day.isoformat())
    expected_calendar = date_review["calendar"] if date_review else reference["calendar"]
    expected_note = date_review["calendar_note"] if date_review else reviewed["calendar_note"]
    require(calendar == expected_calendar
            and type(calendar["weekday"]) is int
            and parse_iso_date(calendar["valid_from"]) <= day <= parse_iso_date(calendar["valid_until"])
            and day.isoformat() == calendar["reviewed_service_date"]
            and day.weekday() == calendar["weekday"])
    require(sections == reviewed["sections"]
            and capture["annual_calendar_pages"] == reviewed["calendar_pages"]
            and capture["calendar_note"] == expected_note
            and capture["operation_context"] == reviewed["operation_context"]
            and capture.get("operation_notice_url") == reviewed.get("operation_notice_url")
            and capture["source_url"] == sections[0]["source_url"]
            and is_https_url(capture["source_url"]))
    require(capture["page_origin"] == reviewed["origin"]
            and capture["page_destination"] == reviewed["destination"])
    # Continuity through Bern is one numbered train, not a transfer.
    for page in [*sections, *capture["annual_calendar_pages"]]:
        require(type(page["page"]) is int and page["page"] > 0
                and is_https_url(page["source_url"]))
    for section in sections:
        require(section["service"] == capture["service"]
                and minute(section["departure"]) < minute(section["arrival"]))
    for left, right in zip(sections, sections[1:]):
        require(left["to"] == right["from"]
                and minute(left["arrival"]) <= minute(right["departure"]))
    # Swiss source spells Basel SBB; SNCF's Basel Sbb is the same station.
    alias = {"Basel SBB": "Basel Sbb"}
    first, last = sections[0], sections[-1]
    departure, arrival = first["departure"], last["arrival"]
    require(alias.get(first["from"], first["from"]) == reviewed["origin"]
            and alias.get(last["to"], last["to"]) == reviewed["destination"])
    stops = capture["stops"]
    require(stops == [{"clock": departure, "station": reviewed["origin"],
                       "role": "published_departure", "service": capture["service"]},
                      {"clock": arrival, "station": reviewed["destination"],
                       "role": "published_arrival"}])
    require(type(capture["direct_option"]["transfers"]) is int
            and type(capture["direct_option"]["duration_min"]) is int)
    require(capture["direct_option"] == {"departure": departure, "arrival": arrival,
                                        "service": capture["service"], "transfers": 0,
                                        "duration_min": minute(arrival)-minute(departure)})
    return stops


def require(condition):
    if not condition:
        raise ValueError("Invalid REC06 composed rail evidence")


def minute(clock):
    t = time.fromisoformat(clock)
    require(t.tzinfo is None and t.isoformat(timespec="minutes") == clock)
    return t.hour * 60 + t.minute


def indexed(rows, field):
    by_id = {r[field]:r for r in rows}
    require(len(by_id)==len(rows))
    return by_id


def _validate_context(capture, day, checked_at):
    """Supplemental notes cannot qualify a route or imply independent confirmation."""
    observations = capture.get("supporting_observations", [])
    require(isinstance(observations,list))
    urls = set()
    for obs in observations:
        url = obs["source_url"]
        u = urlsplit(url)
        require(is_https_url(url) and u.netloc=="www.sncf-connect.com"
                and not u.query and not u.fragment and url!=capture["source_url"]
                and url not in urls
                and (u.path.startswith("/train/horaires/") or
                     u.path.startswith("/fr-ch/train/horaires/") or
                     u.path.startswith("/fr-be/train/horaires/"))
                and any(STATION_BINDINGS[station][3] in u.path.split("/")
                        for station in (capture["page_origin"],capture["page_destination"]))
                and parse_iso_date(obs["service_date"])==day
                and obs["service"]==capture["service"]
                and obs["scope"]=="same_operator_context_only_not_endpoint_proof"
                and obs["relation"]=="same_operator"
                and obs["raw_source_archived"] is False and obs["locator"].strip())
        urls.add(url)
    if "recheck" in capture:
        review = capture["recheck"]
        require(review["status"] in ("same_date_table_reported_in_review","same_date_not_fully_reproduced")
                and parse_iso_date(review["service_date"])==day
                and parse_iso_date(review["checked_at"])<=checked_at
                and review["scope"]=="documentary_only_not_independent_or_operation"
                and review["locator"].strip())


def _validate_capture(capture, day, checked_at):
    if capture.get("kind") == "retained_official_annual_rail_rows":
        return _validate_annual_capture(capture, day, checked_at)
    # Preserve the original fail-closed SNCF dated-table contract.
    u = urlsplit(capture["source_url"])
    require(is_https_url(capture["source_url"]) and u.netloc=="www.sncf-connect.com"
            and u.path.startswith("/train/horaires/") and not u.query and not u.fragment)
    require(capture["kind"]=="retained_direct_passenger_option_rows"
            and capture["service_date"]==day.isoformat()
            and parse_iso_date(capture["checked_at"]) <= checked_at
            and capture["raw_html_archived"] is False
            and capture["source_relation"]=="operator_same_family"
            and capture["locator"].strip()
            and capture["passenger_option"]=="published_direct_passenger_option")
    heading = f"{_DAYS[day.weekday()]} {day.day} {_MONTHS[day.month-1]} {day.year}"
    origin, destination = capture["page_origin"], capture["page_destination"]
    require((origin,destination) in REVIEWED_DIRECTIONS)
    expected_path, page_origin, page_destination = REVIEWED_PAGE_OVERRIDES.get(
        (origin, destination),
        ("/train/horaires/" + STATION_BINDINGS[origin][3] + "/" + STATION_BINDINGS[destination][3],
         PAGE_NAMES.get(origin, origin), PAGE_NAMES.get(destination, destination)),
    )
    require(u.path == expected_path)
    expected = f"Quels sont les horaires des trains {page_origin} - {page_destination} le {heading} ?"
    require(capture["date_heading"].casefold()==expected.casefold())
    if capture["access_method"]=="indexed_dated_table":
        require(parse_iso_date(capture["opened_table_date"]) != day
                and capture["indexed_table_date"]==day.isoformat())
    else:
        require(capture["access_method"]=="opened_dated_table"
                and capture["opened_table_date"]==day.isoformat()
                and "indexed_table_date" not in capture)
    service = capture["service"]
    # One exact cross-border service, corroborated as ICE by the DB board.
    # Do not allow the generic CFF operator prefix to imply rail mode.
    cff_104 = (service, origin, destination) == ("CFF 104", "Basel Sbb", "Freiburg (Breisgau) Hbf")
    require(isinstance(service,str) and (cff_104 or service.startswith(("TGV INOUI ", "TGV Lyria ", "TER ", "TRAIN NOMAD ",
                                                       "DB SNCF Voyageurs en coopération ")))
            and service.split()[-1].isdigit())
    if cff_104:
        rail = capture["rail_mode_evidence"]
        require(day.isoformat() == "2026-12-07"
                and type(rail.get("page")) is int
                and rail == {"kind":"reviewed_ice_mode","service_number":"104","source_url":"https://db.info/downloads/schedule/Regeltafel_424.pdf","page":9,"edition_valid_from":"2026-10-12","intermediate_station":"Basel Bad Bf","departure":"15:25","destination":"Freiburg (Breisgau) Hbf","arrival":"15:52"})
    require((service,origin,destination) in REVIEWED_RAIL_SERVICES)
    if origin=="Saarbrucken Hbf":
        rail = capture["rail_mode_evidence"]
        require(service=="TER 86381" and destination=="Strasbourg"
                and rail["kind"]=="conventional_regional_rail" and rail["line"]=="RE19"
                and rail["service_number"]=="86381"
                and rail["source_url"]=="https://zps-online.de/wp-content/uploads/2025/12/KB684_J26_RE19_Saarbruecken-Sarreguemines-Strasbourg.pdf"
                and type(rail["page"]) is int and rail["page"]==1
                and rail["calendar_locator"].strip())
    _validate_context(capture,day,checked_at)
    # Retain endpoints, optionally intermediate rows actually observed on the
    # target date. Never treat another day's intermediate clocks as dated facts.
    stops = capture["stops"]
    require(len(stops)>=2 and all(isinstance(s["station"],str) and s["station"].strip() for s in stops))
    require(stops[0]["service"]==service and all("service" not in s for s in stops[1:]))
    require(stops[0]["station"]==origin and stops[-1]["station"]==destination
            and stops[0]["role"]=="published_departure" and stops[-1]["role"]=="published_arrival"
            and all(s["role"]=="intermediate_clock_unspecified" for s in stops[1:-1]))
    option = capture["direct_option"]
    require(option["departure"]==stops[0]["clock"] and option["arrival"]==stops[-1]["clock"]
            and option["service"]==service and type(option["transfers"]) is int and option["transfers"]==0
            and type(option["duration_min"]) is int
            and option["duration_min"]==minute(option["arrival"])-minute(option["departure"]))
    if cff_104:
        # Pin the reviewed SNCF endpoint clocks and reconcile the arrival with
        # the DB mode evidence. The latter covers only Basel Bad Bf onward.
        require(option["departure"] == "15:16"
                and option["arrival"] == rail["arrival"] == "15:52"
                and minute(option["departure"]) < minute(rail["departure"]) < minute(option["arrival"]))
    times = [minute(s["clock"]) for s in stops]
    require(all(b>a for a,b in zip(times,times[1:])))
    require(len({s["station"] for s in stops})==len(stops))
    return stops


def validate_composed_rail(row, evidence):
    """Fail closed; check the actual referenced retained observations, not URLs alone."""
    if "base04e_international_review_id" in row:
        from rec06_base04e_international import validate_composition
        return validate_composition(row)
    if "base04e_week_review_id" in row:
        from rec06_base04e_weekly import validate_composition
        return validate_composition(row)
    from rec06_data52_crossfeed import is_reviewed_crossfeed, validate_crossfeed
    if is_reviewed_crossfeed(row):
        return validate_crossfeed(row)
    try:
        require(evidence["schema_version"]==2 and evidence["scope"]=="rec06_reviewed_rail_compositions")
        require(row["mode"]=="rail" and row["kind"]==COMPOSED_KIND and row["duration_kind"]==COMPOSED_DURATION)
        require(row["average_min"] is None and row["price_range_eur"] is None
                and row["price_scope"] is None and row["valid_for_2027"] is False
                and row["return_verified"] is False
                and not any(k in row for k in ("source_crosscheck","legacy_reconciliation",
                                              "connection_review","capture_origin","weekday_sample")))
        day = parse_iso_date(row["service_date"])
        checked = parse_iso_date(row["checked_at"])
        journeys = indexed(evidence["journeys"],"id")
        matching = [j for j in journeys.values() if (j["base_id"],j["destination_id"]) ==
                    (row["base_id"],row["destination_id"])]
        require(len(matching)==1 and matching[0]["id"]==row["composition_id"])
        journey = matching[0]
        require(journey["service_date"]==row["service_date"]
                and journey["review_status"]=="manual_direct_passenger_rows_rechecked"
                and journey["independent_crosscheck"] is False
                and journey["operation_verified"] is False)
        stations = indexed(evidence["stations"],"station")
        captures = indexed(evidence["captures"],"id")
        legs = journey["legs"]
        require(2<=len(legs)<=4 and len({l["capture_id"] for l in legs})==len(legs))
        require(len(journey["connections"])==len(legs)-1)
        for leg in legs:
            capture = captures[leg["capture_id"]]
            stops = _validate_capture(capture,day,checked)
            require(leg["service"]==capture["service"]
                    and leg["from"]==stops[0]["station"] and leg["to"]==stops[-1]["station"]
                    and leg["departure"]==stops[0]["clock"] and leg["arrival"]==stops[-1]["clock"]
                    and leg["from"]!=leg["to"])
            for name in (leg["from"],leg["to"]):
                station = stations[name]
                require(station["review_status"]=="reviewed_station_binding"
                        and [station["station_id"],station["place_id"],station["country"],
                             station["route_slug"],station["source_url"]]==STATION_BINDINGS[name]
                        and station["locator"].strip())
            require(leg["from_station_id"]==stations[leg["from"]]["station_id"]
                    and leg["to_station_id"]==stations[leg["to"]]["station_id"])
        require(len({l["service"] for l in legs})==len(legs))
        require(legs[0]["from"]==row["origin_station"]
                and stations[legs[0]["from"]]["place_id"]==row["base_id"]
                and legs[-1]["to"]==row["destination_station"]
                and stations[legs[-1]["to"]]["place_id"]==row["destination_id"]
                and row["source_url"]==captures[legs[0]["capture_id"]]["source_url"])
        for left,right,connection in zip(legs,legs[1:],journey["connections"]):
            wait = minute(right["departure"])-minute(left["arrival"])
            require(left["to"]==right["from"]==connection["station"]
                    and left["to_station_id"]==right["from_station_id"]==connection["station_id"]
                    and connection["relation"]=="same_reviewed_station"
                    and connection["rule"]=="editorial_threshold_not_official_minimum"
                    and type(connection["wait_min"]) is int
                    and wait==connection["wait_min"] and wait>=MINIMUM_EDITORIAL_WAIT
                    and connection["operation_verified"] is False)
        elapsed = minute(legs[-1]["arrival"])-minute(legs[0]["departure"])
        sample = row["service_sample"]
        require(type(row["duration_min"]) is int and elapsed==row["duration_min"]
                and sample["date"]==row["service_date"]
                and sample["departure_local"]==legs[0]["departure"]
                and sample["arrival_local"]==legs[-1]["arrival"]
                and type(sample["duration_min"]) is int and sample["duration_min"]==elapsed
                and type(sample["transfers"]) is int and sample["transfers"]==len(legs)-1)
        return journey
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("Invalid REC06 composed rail evidence") from exc
