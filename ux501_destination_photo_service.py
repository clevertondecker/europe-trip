"""Wikimedia Commons photo lookup for destination discovery.

The canonical catalog remains read-only. No geolocation or city matching by
distance. Only use the lead image of an explicitly selected Wikipedia city page
when Commons exposes reusable license and author metadata.
"""
from __future__ import annotations

from urllib.parse import quote
from commons_client import COMMONS_API, USER_AGENT, WIDTH, request_json as _request_json, query_imageinfo, parse_metadata

WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"

# Article titles are identifiers, not an image search query: this prevents
# displaying pictures of unrelated places with similar names.
ARTICLE_TITLES = {
    "italy_rome": "Rome",
    "italy_amalfi": "Amalfi",
    "italy_ravello": "Ravello",
    "italy_positano": "Positano",
    "italy_capri": "Capri",
    "italy_pompeii": "Pompeii",
    "italy_maiori": "Maiori",
    "italy_minori": "Minori, Campania",
    "italy_salerno": "Salerno",
    "italy_naples": "Naples",
    "brussels": "Brussels",
    "bruxelles": "Brussels",
    "cologne": "Cologne",
    "koln": "Cologne",
    "koeln": "Cologne",
    "baden_baden": "Baden-Baden",
    "saint_louis": "Saint-Louis, Haut-Rhin",
    "luxembourg": "Luxembourg City",
    "luxembourg_city": "Luxembourg City",
    "oeschinen": "Oeschinen Lake",
    "freiburg": "Freiburg im Breisgau",
    "bruges_be": "Bruges",
    "basel": "Basel",
    "esch": "Esch-sur-Alzette",
    "liege": "Liège",
    "saarbrucken": "Saarbrücken",
    "lorrach": "Lörrach",
    "selestat": "Sélestat",
}
# Human-reviewed city-specific photos. Entries are verified against their
# Wikimedia Commons file pages (artist/license), and never depend on a
# live Wikipedia/Commons Action API call at render time. FilePath performs
# the redirect to the actual hosted image; no local redistribution.
CURATED_COMMONS_FILES = {
    # ITA04: exact Commons file pages, subject, authors and licenses checked
    # 2026-12-06. No dependence on the Wikipedia lead-image selection.
    "italy_amalfi": ("Amalfi Italia.jpg", "Beatriz Posada Alonso", "CC BY-SA 3.0"),
    "italy_ravello": ("Ravello Veduta da villa rufolo.jpg", "Luca Aless", "CC BY-SA 4.0"),
    "italy_maiori": ("La sua MaioriI.jpg", "Pietro Di Fontana", "CC BY-SA 4.0"),
    "italy_minori": ("Minori.jpg", "Apicellaoslo", "CC BY-SA 3.0"),
    "italy_rome": ("Exterior of Roman Colosseum.jpg", "Formermanas", "CC BY-SA 4.0"),
    "italy_capri": ("Capri a beautiful view on faraglioni.jpg", "Vanna06", "CC BY-SA 4.0"),
    "italy_pompeii": ("Forum (Pompeii) and the Vesuvio.jpg", "Commonists", "CC BY-SA 4.0"),
    "italy_salerno": ("Panorama of salerno from arechi.jpg", "Cabalist12", "CC BY-SA 4.0"),
    # PR499: replacement after imageinfo rejected the previous file (2026-12-17).
    "italy_naples": ("Naples, Italy, A view over Bay of Naples, Port of Naples and Mt. Vesuvius.jpg",
                     "Vyacheslav Argenberg / www.vascoplanet.com", "CC BY 4.0"),
    "wengen": ("Wengen village zoom.jpg", "Superpoor", "CC BY-SA 4.0"),
    "italy_positano": ("Positano panorama.jpg", "Nicola Cerroni", "CC BY-SA 4.0"),
    # UX110 display-only override: the historical source dataset stays frozen.
    "colmar": ("Colmar Petite Venise 01.jpg", "Zairon", "CC BY-SA 4.0"),
    "aachen": ("Cathedral in Aachen.jpg", "Vitold Muratov", "CC BY-SA 4.0"),
    # Individual city IDs and Commons metadata verified 2026-11-23.
    "angers": ("Angers chateau.jpg", "Marom~commonswiki", "CC BY-SA 3.0"),
    "annecy": ("Canal @ Old Town @ Annecy (37981367642).jpg",
               "Guilhem Vellut", "CC BY 2.0"),
    "baden_baden": ("Baden Baden - Lichtentaler Allee - View SE.jpg",
                   "Txllxt TxllxT", "CC BY-SA 4.0"),
    "cologne": ("Köln Cathedral, Germany.jpg", "AtmikaPaul", "CC BY-SA 4.0"),
    "karlsruhe": ("MKa 0553 Schloss Karlsruhe.jpg", "Martin Kraft",
                  "CC BY-SA 3.0"),
    "kehl": ("Passerelle des Deux Rives Kehl.jpg", "H.Helmlechner",
             "CC BY-SA 4.0"),
    # UX156: exact street in Benfeld, subject and CC BY-SA 4.0 verified 2026-12-16.
    "benfeld": ("Benfeld rAnciennePorte.JPG", "Ralph Hammann", "CC BY-SA 4.0"),
    "barr": ("Barr plHôteldeVille 01.JPG", "Ralph Hammann", "CC BY-SA 4.0"),
    "brumath": ("Brumath02.JPG", "Ralph Hammann", "CC BY-SA 4.0"),
    "rouffach": ("Rouffach, Hôtel de ville.jpg", "Rauenstein", "CC BY-SA 3.0"),
    "chatenois": ("Châtenois Mairie 01.JPG", "Ralph Hammann", "CC BY-SA 4.0"),
    # Base cards: reviewed Commons file pages, 2026-12-03.
    "le_mans": ("Le Mans - Vue du centre-ville depuis les Ardriers.jpg",
                "Yodaspirine", "CC BY-SA 4.0"),
    "rennes": ("Rennes - 34 place des Lices.jpg", "Fab5669", "CC BY-SA 4.0"),
    "luxembourg_city": ("Grund, Luxembourg from wall above.jpg",
                        "Yoo Chung", "CC BY-SA 3.0"),
}


def curated_destination_photo(destination_id: str) -> dict | None:
    """Reviewed file/author/license triple, no speculative image mapping."""
    spec = CURATED_COMMONS_FILES.get(destination_id)
    if not spec:
        return None
    filename, author, license_name = spec
    safe_filename = quote(filename.replace(" ", "_"), safe="()_-")
    return {
        "url":"https://commons.wikimedia.org/wiki/Special:FilePath/" + safe_filename,
        "source_page":"https://commons.wikimedia.org/wiki/File:" + safe_filename,
        "author":author,
        "license":license_name,
        "license_url":("https://creativecommons.org/licenses/" +
                       ("by-sa/" if "BY-SA" in license_name else "by/") +
                       license_name.rsplit(" ",1)[-1] + "/"),
        "origin":"reviewed_commons_file",
    }


TRANSLATED_TITLES = {
    "Bruxelas": "Brussels",
    "Colônia": "Cologne",
    "Luxemburgo": "Luxembourg City",
    "Basileia": "Basel",
}


def _key(title: str) -> str:
    return title.replace("_", " ").strip().casefold()


def _image_metadata(page: dict) -> dict | None:
    title = page.get("title", "")
    if not title.startswith("File:"):
        return None
    result = parse_metadata({"query":{"pages":[page]}}, title[5:])
    if not result:
        return None
     # TODO(ARCH15B): reuse evidence_validation.is_https_url after merge.
    if not result["license_url"].startswith("https://"):
        result["license_url"] = None
    return {**result, "source_page":"https://commons.wikimedia.org/wiki/" +
            quote(title.replace(" ", "_"), safe=":()_-"), "origin":"wikimedia_commons"}


def lookup_destination_photos(destinations: list[dict], fetch_json=None) -> dict[str, dict]:
    """Find licensed photos for visible destinations, with exact article identity.

    Network errors return an empty mapping; no false substitutions or writes.
    The caller caches successful photos per destination and failures briefly.
    """
    fetch = fetch_json or _request_json
    requested = {}
    known = {}
    for destination in destinations:
        if destination.get("photo"):
            continue
        reviewed = curated_destination_photo(destination["id"])
        if reviewed:
            known[destination["id"]] = reviewed
            continue
        if destination["id"].startswith("italy_") and destination["id"] not in ARTICLE_TITLES:
            continue  # An unmapped honeymoon place gets the honest fallback.
        article = (ARTICLE_TITLES.get(destination["id"]) or
                   TRANSLATED_TITLES.get(destination["name"]) or destination["name"])
        if article:
            requested[destination["id"]] = article
    if not requested:
        return known
    try:
        response = fetch(WIKIPEDIA_API, {
            "action": "query", "format": "json", "formatversion": 2,
            "redirects": 1, "prop": "pageimages",
            "piprop": "thumbnail|name", "pithumbsize": WIDTH,
            "titles": "|".join(dict.fromkeys(requested.values())),
        })
        query = response.get("query", {})
        redirects = {_key(r["from"]):_key(r["to"])
                     for r in query.get("redirects", [])}
        pages = {_key(p["title"]):p for p in query.get("pages", [])
                 if not p.get("missing")}
        chosen = {}
        filenames = {}
        for destination_id, article in requested.items():
            page = pages.get(redirects.get(_key(article),_key(article)))
            if not page or not page.get("pageimage"):
                continue
            filename = "File:" + page["pageimage"].removeprefix("File:")
            chosen[destination_id] = filename
            filenames[filename] = True
        if not filenames:
            return known
        metadata = query_imageinfo(filenames, fetch_json=fetch)
        licensed = {_key(p["title"]):_image_metadata(p) for p in
                    metadata.get("query", {}).get("pages", [])}
        found = {key: licensed[_key(title)] for key,title in chosen.items()
                 if licensed.get(_key(title)) is not None}
        return {**known, **found}
    except (OSError, ValueError, KeyError, TypeError):
        # Network failure must not hide verified editorial photos.
        return known
