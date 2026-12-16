"""UX155 presentation labels preserve canonical destination identities."""
import unittest
from copy import deepcopy

from ux_shared_ui_presentation import country_flag, destination_flags, flagged_destination_name


class CountryFlagsTests(unittest.TestCase):
    def test_catalog_country_labels_and_codes(self):
        for label, expected in (("Itália", "🇮🇹"), ("França", "🇫🇷"),
                                ("Suíça", "🇨🇭"), ("Alemanha", "🇩🇪"),
                                ("Luxemburgo", "🇱🇺"), ("Bélgica", "🇧🇪"),
                                ("Países Baixos", "🇳🇱"), (" ch ", "🇨🇭"),
                                ("Suica", "🇨🇭")):
            with self.subTest(label=label):
                self.assertEqual(country_flag(label), expected)
        for value in (None, "", "País a verificar", "XX", "Basel"):
            self.assertEqual(country_flag(value), "")

    def test_identity_alias_and_conflicts_fail_closed(self):
        rows = [{"id": "luxemburgo", "country": "Luxemburgo"},
                {"id": "luxembourg", "country": "LU"},
                {"id": "basel", "country": "Suíça"},
                {"id": "basel", "country": "França"},
                {"id": "unknown", "country": None},
                {"id": None, "country": "Itália"}]
        original = deepcopy(rows)
        flags = destination_flags(rows)
        self.assertEqual(flags, {"luxembourg": "🇱🇺"})
        self.assertEqual(flagged_destination_name("Luxemburgo", "luxemburgo", flags),
                         "🇱🇺 Luxemburgo")
        self.assertEqual(flagged_destination_name("Basel", "basel", flags), "Basel")
        self.assertEqual(rows, original)

    def test_real_catalog_resolves_known_destinations(self):
        from attractions_model import load_attractions
        catalog = load_attractions()
        flags = destination_flags(catalog["destinations"])
        for dest, expected in (("basel", "🇨🇭"), ("strasbourg", "🇫🇷"),
                               ("freiburg", "🇩🇪"), ("vianden", "🇱🇺")):
            self.assertEqual(flags[dest], expected)


if __name__ == "__main__":
    unittest.main()
