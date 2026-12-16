"""UX156: compact priority summary preserves documentary distinctions."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from ux87_inline_base_comparison_ui import (
    _render_choice_context,
    priority_evidence_groups,
)


class PriorityEvidencePresentationTests(TestCase):
    def projection(self, priorities=("must_visit", "must_visit"), bases=("a", "b")):
        destinations = [{"id": str(i), "name": f"Destino {i}", "priority": priority}
                        for i, priority in enumerate(priorities)]
        return {
            "base_ids": list(bases),
            "names": {base: base.upper() for base in bases},
            "destinations": destinations,
            "cells": {(base, dest["id"]): {"category": "historical", "display_min": 45}
                      for base in bases for dest in destinations},
            "common_timed_destination_ids": [],
        }

    def test_identical_five_bases_share_one_result(self):
        projection = self.projection(bases=("a", "b", "c", "d", "e"))
        before = deepcopy(projection)
        total, groups = priority_evidence_groups(projection)
        self.assertEqual(total, 2)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["bases"], projection["base_ids"])
        self.assertEqual(groups[0]["documented"], ["Destino 0", "Destino 1"])
        self.assertEqual(projection, before)
        with patch("ux87_inline_base_comparison_ui.st") as streamlit:
            _render_choice_context(projection)
            rendered = [call.args[0] for call in streamlit.markdown.call_args_list]
            self.assertEqual(sum("2/2" in line for line in rendered), 1)
            self.assertTrue(any("Todas as cidades" in line for line in rendered))
            captions = [call.args[0] for call in streamlit.caption.call_args_list]
            self.assertEqual(sum("Retorno e última milha" in line for line in captions), 1)

    def test_same_counts_different_destinations_are_not_grouped(self):
        projection = self.projection()
        projection["cells"]["a", "0"] = {"category": "no_time"}
        projection["cells"]["b", "1"] = {"category": "no_time"}
        total, groups = priority_evidence_groups(projection)
        self.assertEqual(total, 2)
        self.assertEqual([g["missing"] for g in groups], [["Destino 0"], ["Destino 1"]])
        self.assertEqual([len(g["documented"]) for g in groups], [1, 1])

    def test_local_and_unqualified_are_separate(self):
        projection = self.projection(bases=("a", "b", "c"))
        projection["cells"]["a", "0"] = {"category": "local"}
        projection["cells"]["b", "0"] = {"category": "no_time"}
        projection["cells"]["c", "0"]["status"] = "crosscheck_pending"
        _, groups = priority_evidence_groups(projection)
        self.assertEqual(len(groups), 3)
        self.assertEqual(groups[0]["local"], ["Destino 0"])
        self.assertEqual(groups[1]["missing"], ["Destino 0"])
        self.assertEqual(groups[2]["review"], ["Destino 0"])

    def test_zero_priorities_does_not_render_empty_panel(self):
        projection = self.projection(priorities=("interested",))
        self.assertEqual(priority_evidence_groups(projection), (0, []))
        with patch("ux87_inline_base_comparison_ui.st") as streamlit:
            _render_choice_context(projection)
            streamlit.container.assert_not_called()
            streamlit.markdown.assert_not_called()

    def test_one_and_many_priorities_keep_order_and_unknowns(self):
        for count in (1, 4):
            projection = self.projection(priorities=("must_visit",) * count,
                                         bases=("b", "a"))
            for key in projection["cells"]:
                projection["cells"][key] = {"category": "no_time"}
            total, groups = priority_evidence_groups(projection)
            self.assertEqual(total, count)
            self.assertEqual(groups[0]["bases"], ["b", "a"])
            self.assertEqual(len(groups[0]["missing"]), count)
            self.assertEqual(groups[0]["documented"], [])
