"""Regression: late callbacks cannot resurrect invalidated widget scopes."""
import unittest
from unittest.mock import patch

from ux_widget_state import remember, widget_state, navigation_widget_state


class WidgetStateLifecycleTests(unittest.TestCase):
    def test_scoped_range_callback_after_reset(self):
        key = "fin04a_range_old"
        state = {}
        with patch("ux_widget_state.st.session_state", state):
            config = widget_state(key, False, lambda v: type(v) is bool)
            state[key] = True
            config["on_change"](*config["args"])
            self.assertIs(state[key+"_shadow"], True)
            # Same cleanup contract used by FIN04A scope changes and FIN06B1 reset.
            for name in list(state):
                if name.startswith("fin04a_"):
                    state.pop(name)
            new = widget_state("fin04a_range_new", False, lambda v: type(v) is bool)
            config["on_change"](*config["args"])
            self.assertNotIn(key, state)
            self.assertNotIn(key+"_shadow", state)
            self.assertIs(state["fin04a_range_new_shadow"], False)
            # A late frontend value alone is not authority to recreate a shadow.
            state[key] = True
            config["on_change"](*config["args"])
            self.assertNotIn(key+"_shadow", state)
            state["fin04a_range_new"] = True
            new["on_change"](*new["args"])
            self.assertIs(state["fin04a_range_new_shadow"], True)

    def test_missing_widget_does_not_overwrite_existing_shadow(self):
        state = {"value_shadow": 250.0}
        with patch("ux_widget_state.st.session_state", state):
            remember("value", "value_shadow")
            self.assertEqual(state, {"value_shadow": 250.0})
            config = widget_state("value", None, lambda v: v is None or isinstance(v, float))
            state["value"] = None
            config["on_change"](*config["args"])
            self.assertIsNone(state["value_shadow"])

    def test_navigation_ignores_invalidated_and_deselected_values(self):
        state = {}
        with patch("ux_widget_state.st.session_state", state):
            config = navigation_widget_state("nav", ("A", "B"))
            state["nav"] = "B"
            config["on_change"](*config["args"])
            self.assertEqual(state["nav_shadow"], "B")
            state["nav"] = None
            config["on_change"](*config["args"])
            self.assertEqual(state["nav_shadow"], "B")
            state.pop("nav")
            config["on_change"](*config["args"])
            self.assertEqual(state["nav_shadow"], "B")
            state.pop("nav_shadow")
            state["nav"] = "A"
            config["on_change"](*config["args"])
            self.assertNotIn("nav_shadow", state)


if __name__ == "__main__":
    unittest.main()
