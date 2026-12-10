"""Read-only synthetic state checkpoints for the single-session journey.

No production API or widget is introduced. Only the isolated QA entrypoint calls
this writer; comparison seeding is disabled during the journey.
"""
from hashlib import sha256
import json
from pathlib import Path

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,
                             separators=(",",":")).encode()).hexdigest()

def checkpoint(state, sequence):
    plan=state["advisor_plan"]
    if plan.get("plan_id")!="trip-qa02-filled":
        raise RuntimeError("Journey observer accepts only the synthetic filled plan")
    from rec03b_handoffs import CHOICE
    scope=state.get("rec03a_scope") or {}
    interests=state.get("ux502_interests") or {}
    groups=state.get("ux48_weekend_groups") or {}
    return {
        "sequence":sequence,"plan_id":plan["plan_id"],
        "public_task":state.get("ux64_public_task"),
        "revision":plan["revision"],"base_city":plan["base_city"],
        "italy_days":plan["italy_days"],"total_days":plan["total_days"],
        "plan_hash":digest(plan),
        "non_base_hash":digest({k:v for k,v in plan.items() if k not in {"revision","base_city"}}),
        "interests":{x["destination_id"]:x["priority"] for x in interests.get("items",[])},
        "scope":list(scope.get("destination_ids",[])),
        "scope_confirmed":bool(scope.get("confirmed")),
        "selection":list(state.get(CHOICE,[]) or []),
        "review_base":state.get("ux114_review_base"),
        "review_pending":bool(state.get("ux34_review")),
        "groups_hash":digest(groups),
        "groups":[{"id":g["id"],"name":g["name"],"destinations":list(g["destinations"]),
                   "nights":g["nights"],"start_date":g["start_date"]}
                  for g in groups.get("groups",[])],
        "italy_review_pending":bool(state.get("italy_starter_pending")),
        "italy_proposal_days":(plan.get("italy_proposal") or {}).get("days"),
        "italy_proposal_hash":digest(plan.get("italy_proposal")),
        "departure_date":plan["departure_date"],
        "visits":plan.get("flexible_visits",[]),
        "europe_visits_hash":digest([v for v in plan.get("flexible_visits",[]) if v["stage"]!="Itália"]),
        "non_visit_hash":digest({k:v for k,v in plan.items() if k not in {"revision","flexible_visits"}}),
        "calendar_review_pending":bool(state.get("ux35_review_proposal")),
        "backup_review_pending":bool(state.get("ux36_review")),
        "local_restored":bool(state.get("ux36_local_restored")),
        "cloud_status":state.get("ux36_cloud_status"),
    }

def write_checkpoint(state, output):
    seq=int(state.get("_qa02_journey_sequence",0))+1
    state["_qa02_journey_sequence"]=seq
    root=Path(output)
    target=root/"checkpoint.json"
    temp=root/"checkpoint.tmp"
    temp.write_text(json.dumps(checkpoint(state,seq),ensure_ascii=False),encoding="utf-8")
    temp.replace(target)


def observe_script(run, state, output, streamlit):
    """Observe completed reruns, including explicit st.stop boundaries.

    SafeSessionState can yield to a pending stop/rerun while being read.
    Snapshot before requesting stop, then let the genuine stop execute.
    Never intercept domain changes or suppress a Streamlit exception.
    """
    from unittest.mock import patch
    original_stop=streamlit.stop
    stopped=False

    def observed_stop(*args, **kwargs):
        nonlocal stopped
        write_checkpoint(state,output)
        stopped=True
        return original_stop(*args,**kwargs)

    with patch.object(streamlit,"stop",observed_stop):
        try:
            return run()
        finally:
            if not stopped:
                write_checkpoint(state,output)
