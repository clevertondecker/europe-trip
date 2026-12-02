"""DATA43D: narrow REC06 contract for reviewed, dated rail compositions.

A retained factual excerpt is a manually transcribed source observation, not raw
HTML, an independent source, or proof of operation. No network access on load.
"""
from datetime import time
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
  ]
}
PAGE_NAMES = {
  "Belfort-Ville": "Belfort",
  "Angers Saint-Laud": "Angers",
  "Lyon Part Dieu": "Lyon",
  "Saarbrucken Hbf": "Sarrebruck",
  "Karlsruhe Hbf": "Karlsruhe"
}
REVIEWED_DIRECTIONS = {
    ("Luxembourg", "Mulhouse"),
    ("Thionville", "Mulhouse"),
    ("Mulhouse", "Belfort-Ville"),
    ("Luxembourg", "Strasbourg"),
    ("Thionville", "Strasbourg"),
    ("Strasbourg", "Obernai"),
    ("Strasbourg", "Colmar"),
    ("Strasbourg", "Mulhouse"),
    ("Annecy", "Lyon Part Dieu"),
    ("Lyon Part Dieu", "Strasbourg"),
    ("Lyon Part Dieu", "Mulhouse"),
    ("Angers Saint-Laud", "Strasbourg"),
    ("Le Mans", "Strasbourg"),
    ("Rennes", "Le Mans"),
    ("Baden-Baden", "Strasbourg"),
    ("Karlsruhe Hbf", "Strasbourg"),
    ("Saarbrucken Hbf", "Strasbourg")
}
# Explicit reviewed service-direction bindings, not a prefix-based mode inference.
REVIEWED_RAIL_SERVICES = {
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
    ("TER 30418", "Mulhouse", "Belfort-Ville")
}



# DATA44B: reviewed station identities and annual timetable cells. Exact-date
# pilot only; never infer operation or independent verification from a PDF.
STATION_BINDINGS.update({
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
  "Nancy": [
    "fr:nancy-central",
    "nancy",
    "FR",
    "nancy",
    "https://www.garesetconnexions.sncf/fr/gares-services/nancy"
  ]
})
PAGE_NAMES.update({"Basel Sbb": "Bâle"})
REVIEWED_DIRECTIONS.update({("Basel Sbb", "Mulhouse"),
    ("Mulhouse", "Belfort-Ville"),
    ("Basel Sbb", "Strasbourg"),
    ("Strasbourg", "Obernai"),
    ("Luxembourg", "Strasbourg"),
    ("Thionville", "Strasbourg"),
    ("Saarbrucken Hbf", "Strasbourg"),
    ("Saverne", "Strasbourg"),
    ("Nancy", "Strasbourg"),
    ("Strasbourg", "Basel Sbb"),
    ("Angers Saint-Laud", "Strasbourg"),
    ("Le Mans", "Strasbourg"),
    ("Rennes", "Le Mans"),
    ("Annecy", "Lyon Part Dieu"),
    ("Lyon Part Dieu", "Strasbourg")})
REVIEWED_RAIL_SERVICES.update({("TER 96218", "Basel Sbb", "Mulhouse"),
    ("TER 30412", "Mulhouse", "Belfort-Ville"),
    ("TER 96218", "Basel Sbb", "Strasbourg"),
    ("TER 31616", "Strasbourg", "Obernai"),
    ("TGV INOUI 9877", "Luxembourg", "Strasbourg"),
    ("TGV INOUI 9877", "Thionville", "Strasbourg"),
    ("TER 86381", "Saarbrucken Hbf", "Strasbourg"),
    ("TER 30111", "Saverne", "Strasbourg"),
    ("TER 35013", "Nancy", "Strasbourg"),
    ("TER 96209", "Strasbourg", "Basel Sbb"),
    ("TER 96215", "Strasbourg", "Basel Sbb"),
    ("TER 96219", "Strasbourg", "Basel Sbb"),
    ("TER 96221", "Strasbourg", "Basel Sbb"),
    ("TGV INOUI 5482 - TGV INOUI 5484", "Angers Saint-Laud", "Strasbourg"),
    ("TGV INOUI 5482 - TGV INOUI 5484", "Le Mans", "Strasbourg"),
    ("TGV INOUI 8052", "Rennes", "Le Mans"),
    ("TER 17940", "Annecy", "Lyon Part Dieu"),
    ("TGV INOUI 9898", "Lyon Part Dieu", "Strasbourg")})
_ANNUAL_CALENDAR = {
  "valid_from": "2025-12-14",
  "valid_until": "2026-12-12",
  "reviewed_service_date": "2026-12-03",
  "calendar_source_url": "https://data.opentransportdata.swiss/en/dataset/timetablenetex_2026",
  "weekday": 3
}
_ANNUAL_RAIL = {
  "S6 87813": {
    "origin": "Lörrach Hbf",
    "destination": "Basel Sbb",
    "sections": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/501.pdf",
        "page": 5,
        "service": "S6 87813",
        "from": "Lörrach Hbf",
        "to": "Basel SBB",
        "departure": "08:30",
        "arrival": "08:51"
      }
    ],
    "calendar_pages": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/501.pdf",
        "page": 5
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/501.pdf",
        "page": 9
      }
    ],
    "calendar_note": "Footnote 12: Monday–Saturday except listed public holidays. 3 December 2026 is Thursday and is not a listed exception.",
    "operation_context": "Annual published S-Bahn passenger service; not a live operation check."
  },
  "IC61 615": {
    "origin": "Basel Sbb",
    "destination": "Interlaken West",
    "sections": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 2,
        "service": "IC61 615",
        "from": "Basel SBB",
        "to": "Bern",
        "departure": "09:30",
        "arrival": "10:26"
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 2,
        "service": "IC61 615",
        "from": "Bern",
        "to": "Interlaken West",
        "departure": "10:34",
        "arrival": "11:22"
      }
    ],
    "calendar_pages": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 17
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 18
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 12
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 13
      }
    ],
    "calendar_note": "Reviewed Thursday 3 December only; timetable columns and calendar/amenity footnotes checked. Matching IC61 number across Bern; no claim for other dates.",
    "operation_context": "BLS works 19 October–12 December 2026: trains terminate at Interlaken West; published times may be adjusted. No continuation to Ost or operation guarantee.",
    "operation_notice_url": "https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost"
  },
  "IC61 619": {
    "origin": "Basel Sbb",
    "destination": "Interlaken West",
    "sections": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 3,
        "service": "IC61 619",
        "from": "Basel SBB",
        "to": "Bern",
        "departure": "11:30",
        "arrival": "12:26"
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 3,
        "service": "IC61 619",
        "from": "Bern",
        "to": "Interlaken West",
        "departure": "12:34",
        "arrival": "13:22"
      }
    ],
    "calendar_pages": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 17
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 18
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 12
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 13
      }
    ],
    "calendar_note": "Reviewed Thursday 3 December only; timetable columns and calendar/amenity footnotes checked. Matching IC61 number across Bern; no claim for other dates.",
    "operation_context": "BLS works 19 October–12 December 2026: trains terminate at Interlaken West; published times may be adjusted. No continuation to Ost or operation guarantee.",
    "operation_notice_url": "https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost"
  },
  "IC61 623": {
    "origin": "Basel Sbb",
    "destination": "Interlaken West",
    "sections": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 4,
        "service": "IC61 623",
        "from": "Basel SBB",
        "to": "Bern",
        "departure": "13:30",
        "arrival": "14:26"
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 4,
        "service": "IC61 623",
        "from": "Bern",
        "to": "Interlaken West",
        "departure": "14:34",
        "arrival": "15:22"
      }
    ],
    "calendar_pages": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 17
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 18
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 12
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 13
      }
    ],
    "calendar_note": "Reviewed Thursday 3 December only; timetable columns and calendar/amenity footnotes checked. Matching IC61 number across Bern; no claim for other dates.",
    "operation_context": "BLS works 19 October–12 December 2026: trains terminate at Interlaken West; published times may be adjusted. No continuation to Ost or operation guarantee.",
    "operation_notice_url": "https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost"
  },
  "IC61 627": {
    "origin": "Basel Sbb",
    "destination": "Interlaken West",
    "sections": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 5,
        "service": "IC61 627",
        "from": "Basel SBB",
        "to": "Bern",
        "departure": "15:30",
        "arrival": "16:26"
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 4,
        "service": "IC61 627",
        "from": "Bern",
        "to": "Interlaken West",
        "departure": "16:34",
        "arrival": "17:22"
      }
    ],
    "calendar_pages": [
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 17
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf",
        "page": 18
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 12
      },
      {
        "source_url": "https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf",
        "page": 13
      }
    ],
    "calendar_note": "Reviewed Thursday 3 December only; timetable columns and calendar/amenity footnotes checked. Matching IC61 number across Bern; no claim for other dates.",
    "operation_context": "BLS works 19 October–12 December 2026: trains terminate at Interlaken West; published times may be adjusted. No continuation to Ost or operation guarantee.",
    "operation_notice_url": "https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost"
  }
}


def _validate_annual_capture(capture, day, checked_at):
    """Validate the specific reviewed annual cells, not arbitrary timetable URLs."""
    reviewed = _ANNUAL_RAIL[capture["service"]]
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
    require(calendar == _ANNUAL_CALENDAR
            and parse_iso_date(calendar["valid_from"]) <= day <= parse_iso_date(calendar["valid_until"])
            and day.isoformat() == calendar["reviewed_service_date"]
            and day.weekday() == calendar["weekday"])
    require(sections == reviewed["sections"]
            and capture["annual_calendar_pages"] == reviewed["calendar_pages"]
            and capture["calendar_note"] == reviewed["calendar_note"]
            and capture["operation_context"] == reviewed["operation_context"]
            and capture.get("operation_notice_url") == reviewed.get("operation_notice_url")
            and capture["source_url"] == sections[0]["source_url"]
            and is_https_url(capture["source_url"]))
    require(capture["page_origin"] == reviewed["origin"]
            and capture["page_destination"] == reviewed["destination"])
    # Continuity through Bern is one numbered train, not a transfer.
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
    require(u.path == "/train/horaires/" + STATION_BINDINGS[origin][3] + "/" + STATION_BINDINGS[destination][3])
    page_origin = PAGE_NAMES.get(origin, origin)
    page_destination = PAGE_NAMES.get(destination, destination)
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
    require(isinstance(service,str) and service.startswith(("TGV INOUI ", "TER ", "TRAIN NOMAD ",
                                                       "DB SNCF Voyageurs en coopération "))
            and service.split()[-1].isdigit())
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
    times = [minute(s["clock"]) for s in stops]
    require(all(b>a for a,b in zip(times,times[1:])))
    require(len({s["station"] for s in stops})==len(stops))
    return stops


def validate_composed_rail(row, evidence):
    """Fail closed; check the actual referenced retained observations, not URLs alone."""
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
