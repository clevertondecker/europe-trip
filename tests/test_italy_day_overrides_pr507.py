"""PR #507: focused editorial override tests, using the repository's unittest runner.

Integration with the UI, persistence and financial review is tested separately.
"""
from copy import deepcopy
import unittest

from italy_personalization_model import (
    carry_day_overrides,
    editorial_day_keys,
    resolve_day_overrides,
    validate_day_overrides,
)


def snapshot(rome=5, coast=8, naples=1, base="maiori", **extra):
    return dict(rome_nights=rome, coast_nights=coast, naples_nights=naples,
                coast_base_proposed=base, **extra)


class EditorialDayOverridesTests(unittest.TestCase):
    def test_keys_match_days_and_are_unique(self):
        for rome, coast, naples in [(3, 6, 0), (4, 6, 1), (5, 8, 1),
                                    (5, 9, 0), (1, 12, 1)]:
            with self.subTest(rome=rome, coast=coast, naples=naples):
                keys = editorial_day_keys(snapshot(rome, coast, naples))
                self.assertEqual(len(keys), rome + coast + naples + 1)
                self.assertEqual(len(set(keys)), len(keys))
                self.assertEqual(keys[0], "arrival:rome")
                self.assertEqual(keys[rome], "transfer:rome:maiori")
                self.assertEqual(keys[-1], "departure:naples" if naples else "departure:maiori")
                if naples:
                    self.assertEqual(keys[rome + coast], "transfer:maiori:naples")

    def test_transition_override_moves_with_stay_boundary(self):
        key = "transfer:rome:maiori"
        old = snapshot(day_overrides={key: {"kind": "transfer", "mode": "multimodal",
                                           "title": "Roma - Salerno - Maiori"}})
        new = snapshot(rome=4, coast=9)
        self.assertEqual(editorial_day_keys(old).index(key), 5)
        self.assertEqual(editorial_day_keys(new).index(key), 4)
        self.assertEqual(carry_day_overrides(old, new), old["day_overrides"])
        self.assertEqual(resolve_day_overrides(old, new), old["day_overrides"])

    def test_preserves_relative_coastal_day_and_is_pure(self):
        old = snapshot(day_overrides={"stay:maiori:2": {"kind": "rest", "title": "Praia"}})
        new = snapshot(rome=4, coast=9)
        before = deepcopy((old, new))
        result = carry_day_overrides(old, new)
        result["stay:maiori:2"]["title"] = "changed"
        self.assertEqual((old, new), before)

    def test_removed_or_unknown_identity_requires_review(self):
        cases = [
            (snapshot(day_overrides={"stay:rome:4": {"kind": "rest"}}), snapshot(rome=4, coast=9)),
            (snapshot(day_overrides={"transfer:rome:maiori": {"mode": "rail"}}), snapshot(base="minori")),
            (snapshot(day_overrides={"departure:naples": {"mode": "air"}}), snapshot(coast=9, naples=0)),
            (snapshot(day_overrides={"transfer:maiori:naples": {"mode": "bus"}}), snapshot(coast=9, naples=0)),
            (snapshot(day_overrides={"stay:unknown:1": {"kind": "free"}}), snapshot()),
        ]
        for old, new in cases:
            with self.subTest(overrides=old["day_overrides"]):
                with self.assertRaises(ValueError):
                    carry_day_overrides(old, new)
                with self.assertRaises(ValueError):
                    resolve_day_overrides(old, new)

    def test_legacy_snapshot_and_empty_overrides(self):
        validate_day_overrides(snapshot())
        validate_day_overrides(snapshot(day_overrides={}))
        self.assertEqual(carry_day_overrides(snapshot(), snapshot(rome=4, coast=9)), {})
        self.assertEqual(resolve_day_overrides(snapshot(), snapshot()), {})

    def test_supported_manual_modes(self):
        for mode in ("air", "rail", "bus", "car", "ferry", "multimodal", "other", "a definir"):
            with self.subTest(mode=mode):
                validate_day_overrides(snapshot(day_overrides={"transfer:rome:maiori": {"mode": mode}}))

    def test_supported_manual_kinds(self):
        for kind in ("arrival", "transfer", "visit", "free", "rest", "departure"):
            with self.subTest(kind=kind):
                validate_day_overrides(snapshot(day_overrides={"stay:rome:1": {"kind": kind}}))

    def test_custom_destination_is_editorial_only(self):
        plan = snapshot(day_overrides={"stay:rome:1": {"origin": "Roma", "destination": "Florença"}})
        before = deepcopy(plan)
        validate_day_overrides(plan)
        self.assertEqual(plan, before)

    def test_rejects_invalid_overrides(self):
        for overrides in [None, [], "invalid", {"stay:unknown:1": {"kind": "rest"}},
                          {"stay:rome:1": {}}, {"stay:rome:1": None},
                          {"stay:rome:1": {"overnight": "florence"}},
                          {"stay:rome:1": {"mode": "teleport"}},
                          {"stay:rome:1": {"kind": "unknown"}},
                          {"stay:rome:1": {"title": " "}},
                          {"stay:rome:1": {"title": "x" * 551}},
                          {"stay:rome:1": {"destination": 42}}]:
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValueError):
                    validate_day_overrides(snapshot(day_overrides=overrides))

    def test_explicit_reset(self):
        old = snapshot(day_overrides={"stay:rome:4": {"kind": "rest"}})
        before = deepcopy(old)
        self.assertEqual(resolve_day_overrides(old, snapshot(rome=4, coast=9), {}), {})
        self.assertEqual(old, before)

    def test_explicit_replacement_and_purity(self):
        old = snapshot(day_overrides={"stay:rome:4": {"kind": "rest"}})
        new = snapshot(rome=4, coast=9)
        requested = {"stay:rome:2": {"title": "Praia"}}
        before = deepcopy((old, new, requested))
        result = resolve_day_overrides(old, new, requested)
        self.assertEqual(result, requested)
        result["stay:rome:2"]["title"] = "changed"
        self.assertEqual((old, new, requested), before)

    def test_inheritance_is_default(self):
        old = snapshot(day_overrides={"stay:rome:1": {"kind": "rest"}})
        self.assertEqual(resolve_day_overrides(old, snapshot()), old["day_overrides"])
        self.assertEqual(resolve_day_overrides(old, snapshot(), None), old["day_overrides"])

    def test_invalid_explicit_replacement(self):
        for bad in [[], "", 42, {"stay:rome:99": {"kind": "rest"}},
                    {"stay:rome:1": {}}, {"stay:rome:1": {"kind": "invalid"}},
                    {"stay:rome:1": {"mode": "teleport"}},
                    {"stay:rome:1": {"destination": " "}},
                    {"stay:rome:1": {"overnight": "rome"}},
                    {"stay:rome:1": {"title": "a" * 551}}]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    resolve_day_overrides(snapshot(), snapshot(), bad)

    def test_invalid_previous_even_with_explicit_reset(self):
        for bad in [None, [], {"stay:rome:1": {"mode": "teleport"}}]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    resolve_day_overrides(snapshot(day_overrides=bad), snapshot())
                with self.assertRaises(ValueError):
                    resolve_day_overrides(snapshot(day_overrides=bad), snapshot(), {})
