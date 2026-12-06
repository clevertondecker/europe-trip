"""UX131: explicit transient research projection, not a wishlist document."""
from dataclasses import dataclass
from hashlib import sha256
import json
from destination_identity import outing_destination_id
from ux502_destination_interests_model import comparison_document, comparison_interests, LABELS

PLANNED = "planned_only"
PRIORITY_LABELS = {**LABELS, PLANNED: "No roteiro · sem prioridade na lista"}
ORDER = {"must_visit":0, "interested":1, "maybe":2, PLANNED:3, "discarded":4}
PLANNED_WEIGHT = 3  # default coefficient only; no wishlist priority is assigned


@dataclass(frozen=True)
class ComparisonDestinations:
    plan_id: str
    revision: int
    entries: tuple
    unmatched: tuple


def project_comparison_destinations(interests, plan, discovery, catalog):
    from itinerary_flow_model import selected_rows, FRANCE_STAGE
    wishes=comparison_document(interests,discovery)
    by_id={outing_destination_id(d["id"]):d["id"] for d in discovery["destinations"]}
    planned=set()
    unmatched=[]
    if plan is not None:
        for row in selected_rows(plan,catalog):
            if row["stage"] != FRANCE_STAGE:
                continue
            key=by_id.get(outing_destination_id(row["id"]))
            if key is None:
                unmatched.append(row["name"])
            else:
                planned.add(key)
    priorities={r["destination_id"]:r["priority"] for r in wishes["items"]}
    entries=[]
    for key in sorted(set(priorities)|planned):
        original=priorities.get(key)
        effective=PLANNED if key in planned and original in (None,"discarded") else original
        entries.append((key,effective,original,key in planned))
    return ComparisonDestinations(plan["plan_id"] if plan else "",wishes["revision"],tuple(entries),tuple(sorted(unmatched)))


# Session-only proof of a known non-material wishlist edit. The canonical
# persisted document and its global revision remain untouched.
_REVISION_CONTEXT = "rec03a_comparison_revision_context"


def _document_digest(document):
    try:
        return sha256(json.dumps(document, sort_keys=True, ensure_ascii=False,
                                 separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    except (ValueError, TypeError):
        return None


def session_comparison_interests(state, document=None):
    """Return a comparison input; never expose the scoped revision to storage.

    The exception is valid only for the exact document recorded by a trusted
    wishlist edit. An untracked replacement falls back to the real revision.
    """
    from ux502_destination_interests_model import empty_interests
    document = state.get("ux502_interests", empty_interests()) if document is None else document
    marker = state.get(_REVISION_CONTEXT)
    if (isinstance(marker, dict) and isinstance(document, dict)
            and type(document.get("revision")) is int
            and type(marker.get("revision")) is int
            and 0 <= marker["revision"] <= document["revision"]
            and isinstance(marker.get("digest"), str)
            and marker["digest"] == _document_digest(document)):
        return {**document, "revision": marker["revision"]}
    return document


def guard_comparison_revision_context(state):
    """Reject out-of-band replacements before any contextual handoff."""
    marker = state.get(_REVISION_CONTEXT)
    if marker is None:
        return
    document = state.get("ux502_interests")
    if not isinstance(document, dict) or session_comparison_interests(state, document) is document:
        from rec03a_session import clear_recommendation_context
        clear_recommendation_context(state)


def record_wishlist_edit(state, document, discovery):
    """Preserve comparison identity only across verified Italian-only edits.

    The caller owns the normal set/remove operation; imports/reset clear all
    recommendation context. A European change always advances to the actual
    global revision, including changes to discarded priorities.
    """
    guard_comparison_revision_context(state)
    previous = state.get("ux502_interests")
    effective = session_comparison_interests(state, previous)
    state.pop(_REVISION_CONTEXT, None)
    if previous is None or previous == document:
        # A no-op must retain any previously recorded proof.
        if previous == document and effective["revision"] != document["revision"]:
            state[_REVISION_CONTEXT] = {"revision": effective["revision"],
                                        "digest": _document_digest(document)}
        return
    if document["revision"] <= previous["revision"]:
        return
    old_items = comparison_document(previous, discovery)["items"]
    new_items = comparison_document(document, discovery)["items"]
    if sorted((x["destination_id"], x["priority"]) for x in old_items) == sorted(
            (x["destination_id"], x["priority"]) for x in new_items):
        state[_REVISION_CONTEXT] = {"revision": effective["revision"],
                                    "digest": _document_digest(document)}


def from_state(state, discovery):
    from attractions_model import load_attractions
    return project_comparison_destinations(session_comparison_interests(state),
        state.get("advisor_plan"),discovery,load_attractions())


def comparison_items(value, discovery):
    if not isinstance(value,ComparisonDestinations):
        return comparison_interests(value,discovery)
    return sorted([{"destination_id":key,"priority":priority,
                    "wishlist_priority":original,"in_plan":planned,
                    "origin": ("Minha lista + No roteiro" if original not in (None,"discarded") and planned
                               else "No roteiro · descartado na lista" if original=="discarded" and planned
                               else "No roteiro" if planned else "Minha lista")}
                   for key,priority,original,planned in value.entries],
                  key=lambda r:(ORDER[r["priority"]],r["destination_id"]))


def active_ids(value, discovery):
    return [r["destination_id"] for r in comparison_items(value,discovery)
            if r["priority"]!="discarded"]
