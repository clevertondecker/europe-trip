"""UX135C diagnostic: public comparison AppTest timings, not browser latency.

No production instrumentation, network calls, private inputs or session dumps.
Run from any checkout with --repo PATH to compare identical harnesses.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import ExitStack
from functools import wraps
import importlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

TARGETS = (
    ("rec03a_suggestions_ui", "recommend_bases"),
    ("ux87_inline_base_comparison_ui", "project_inline_comparison"),
    ("rec08_economic_comparison_model", "load_economic_sources"),
    ("rec08_economic_comparison_model", "project_economics"),
    ("rec08_economic_comparison_model", "scenario_housing_options"),
    ("rec08_economic_comparison_model", "compare_stay_scenarios"),
    ("rec08_economic_comparison_model", "stay_scenario_summary"),
    ("rec09_base_fit_model", "compose_base_decision"),
    ("ux113_comparison_panorama_ui", "project_comparison_panorama"),
    ("log01d_fare_planning_model", "project_fare_planning"),
)
BASES = ("colmar", "strasbourg", "mulhouse", "lille", "metz")
DESTINATIONS = ("paris", "colmar", "basel", "strasbourg", "obernai")
APP = """
import streamlit as st
from rec03a_suggestions_ui import render_recommendation_activity
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import new_plan
from ux502_destination_interests_model import empty_interests, set_interest
s = st.session_state
discovery = build_exploration_discovery()
if "advisor_plan" not in s:
    s["advisor_plan"] = new_plan()
    s["rec03a_identity"] = "ux135c-fixture"
    wishes = empty_interests()
    for dest in DESTINATIONS:
        wishes = set_interest(wishes, dest, "interested", discovery)
    s["ux502_interests"] = wishes
render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery)
"""


def distribution(values):
    ordered = sorted(values)
    result = {"n": len(ordered), "median": round(median(ordered), 3),
              "min": round(ordered[0], 3), "max": round(ordered[-1], 3)}
    if len(ordered) >= 20:
        result["p95"] = round(ordered[math.ceil(.95 * len(ordered)) - 1], 3)
    return result


class Probe:
    def __init__(self):
        self.calls = defaultdict(list)
        self.active = False

    def wrap(self, label, fn):
        @wraps(fn)
        def timed(*args, **kwargs):
            if not self.active:
                return fn(*args, **kwargs)
            start = perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                self.calls[label].append((perf_counter() - start) * 1000)
        return timed

    def measure(self, app, action):
        self.calls.clear()
        self.active = True
        start = perf_counter()
        try:
            action()
        finally:
            elapsed = (perf_counter() - start) * 1000
            self.active = False
        check(app)
        return {"wall_ms": round(elapsed, 3), "functions": {
            name: {"calls": len(self.calls[name]),
                   "inclusive_ms": round(sum(self.calls[name]), 3)}
            for name in (module + "." + fn for module, fn in TARGETS)
        }}


def check(app):
    if app.exception:
        raise RuntimeError("AppTest failed: " + "; ".join(x.message for x in app.exception))


def view(app, name):
    app.segmented_control(key="ux135_area").set_value(name).run()
    check(app)
    if app.segmented_control(key="ux135_area").value != name:
        raise RuntimeError("Wrong comparison area")


def require_summary(app):
    if not any("O que pesa na decisão" in x.value for x in app.markdown):
        raise RuntimeError("REC09 summary missing; fallback is not a successful benchmark")


def setup_manual(app):
    select = next(w for w in app.selectbox if w.key and
                  w.key.startswith("data47e_") and w.key.endswith("_colmar"))
    select.set_value("__manual__").run()
    check(app)
    field = next(w for w in app.text_input if w.key.endswith("_colmar_manual"))
    field.set_value("1000").run()
    check(app)
    next(w for w in app.selectbox if w.key and w.key.endswith(
        "_colmar_utility_scope")).set_value("excluded").run()
    check(app)


def run_fixture(n, repeats, probe):
    from streamlit.testing.v1 import AppTest
    from rec03b_handoffs import CHOICE
    from copy import deepcopy

    app = AppTest.from_string(APP.replace("DESTINATIONS", repr(DESTINATIONS)),
                              default_timeout=120).run()
    check(app)
    app.button(key="rec03a_confirm_subset").click().run()
    check(app)
    app.session_state[CHOICE] = list(BASES[:n])
    original = deepcopy(app.session_state["advisor_plan"])
    interests = deepcopy(app.session_state["ux502_interests"])
    scope = deepcopy(app.session_state["rec03a_scope"])
    samples = defaultdict(list)

    def record(name, action):
        result = probe.measure(app, action)
        samples[name].append(result)
        if app.session_state["advisor_plan"] != original:
            raise RuntimeError("Unexpected official plan mutation")
        if app.session_state["ux502_interests"] != interests or app.session_state["rec03a_scope"] != scope:
            raise RuntimeError("Unexpected interest/scope mutation")
        if app.session_state[CHOICE] != list(BASES[:n]):
            raise RuntimeError("Unexpected canonical comparison selection mutation")
        return result

    record("first_comparison", lambda: app.segmented_control(
        key="ux112_active_view").set_value("Minha comparação").run())
    require_summary(app)
    # Setup excluded from timings. Then measure real changes, not no-op reruns.
    view(app, "Custos")
    setup_manual(app)
    for i in range(repeats):
        record("open_resumo", lambda: view(app, "Resumo"))
        require_summary(app)
        if n >= 3:
            widget = app.selectbox(key="ux135_summary_pair")
            index = len(widget.options)-1 if i % 2 == 0 else 0
            record("change_pair", lambda: widget.select_index(index).run())
            require_summary(app)
        record("open_logistica", lambda: view(app, "Logística"))
        if not any("ux97-table" in x.value for x in app.markdown):
            raise RuntimeError("Logistics matrix missing")
        record("open_rotina", lambda: view(app, "Rotina"))
        if not any("Trabalho remoto e rotina" in x.value for x in app.markdown):
            raise RuntimeError("Routine missing")
        record("open_custos", lambda: view(app, "Custos"))
        if not any("Resultado comparável" in x.value for x in app.markdown):
            raise RuntimeError("Financial result missing")
        amount = "1100" if i % 2 == 0 else "1000"
        field = next(w for w in app.text_input if w.key.endswith("_colmar_manual"))
        record("change_rent", lambda: field.set_value(amount).run())
        style = "comfortable" if i % 2 == 0 else "balanced"
        radio = next(w for w in app.radio if w.key.endswith("_style"))
        record("change_profile", lambda: radio.set_value(style).run())
        if not any("Resultado comparável" in x.value for x in app.markdown):
            raise RuntimeError("Updated financial result missing")

    result = {}
    for name, rows in samples.items():
        result[name] = {
            "wall_ms": distribution([r["wall_ms"] for r in rows]),
            "functions": {fn: {
                "calls": distribution([r["functions"][fn]["calls"] for r in rows]),
                "inclusive_ms": distribution([r["functions"][fn]["inclusive_ms"] for r in rows])
            } for fn in rows[0]["functions"]},
            "samples": rows,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("ux135c-benchmark.json"))
    parser.add_argument("--bases", nargs="+", type=int, choices=(2, 3, 5), default=[2, 3, 5])
    args = parser.parse_args()
    if not 1 <= args.repeats <= 100:
        parser.error("repeats must be 1..100")
    root = args.repo.resolve()
    output = args.output.resolve()
    os.chdir(root)
    sys.path.insert(0, str(root))
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    probe = Probe()
    report = {"sha": sha, "python": platform.python_version(), "platform": platform.platform(),
              "dependencies": {p: importlib.metadata.version(p) for p in ("streamlit", "pandas")},
              "repeats": args.repeats, "destination_count": len(DESTINATIONS),
              "method": "AppTest public REC03A; first comparison after scope confirmation; inclusive times overlap",
              "fixtures": {}}
    with ExitStack() as stack:
        for module, name in TARGETS:
            mod = importlib.import_module(module)
            fn = getattr(mod, name)
            stack.enter_context(patch.object(mod, name, probe.wrap(module+"."+name, fn)))
        for n in args.bases:
            report["fixtures"][str(n)] = run_fixture(n, args.repeats, probe)
            for name, row in report["fixtures"][str(n)].items():
                calls = ", ".join(k.rsplit(".", 1)[-1]+":"+str(v["calls"]["median"])
                                  for k,v in row["functions"].items() if v["calls"]["max"])
                print(f"UX135C {n} bases | {name} | {row['wall_ms']} | calls: {calls}", flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("UX135C report:", output, flush=True)


if __name__ == "__main__":
    main()
