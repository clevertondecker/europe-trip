"""UX137C benchmark parity is semantic, not a blanket render exemption."""
import unittest
import pandas as pd

from tools.benchmark_ux135_comparison import ROUTINE_COLUMNS, normalize_ux137c_routine
from ux113_comparison_panorama_ui import routine_cards_html


class RoutineParityTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(zip(ROUTINE_COLUMNS, ["Mulhouse", "Cowork & Co", 15.0, "dia", "6h–22h", "A confirmar", "Verificar acesso"])),
            dict(zip(ROUTINE_COLUMNS, ["Lille", None, None, None, None, "Não pesquisado", None])),
        ]
        self.legacy = pd.DataFrame([{k:("Pendente" if v is None else v) for k,v in row.items()}
                                    for row in self.rows])
        self.cards = routine_cards_html(self.rows)

    def test_table_and_cards_preserve_every_displayed_field(self):
        header = "#### Trabalho remoto e rotina"
        other = pd.DataFrame({"Fonte":["referência"]})
        old_md, old_tables, old = normalize_ux137c_routine([header], [other,self.legacy])
        new_md, new_tables, new = normalize_ux137c_routine([header,self.cards], [other])
        self.assertEqual(old,new)
        self.assertEqual(old_md,new_md)
        self.assertIs(old_tables[0],other)
        self.assertIs(new_tables[0],other)
        self.assertEqual(new[1][2],"Pendente")
        self.assertEqual(new[0][2],"15")

    def test_changed_price_or_swapped_cities_are_detected(self):
        _,_,expected = normalize_ux137c_routine([], [self.legacy])
        for altered in (self.cards.replace("<dd>15.0</dd>","<dd>150</dd>"),
                        routine_cards_html(list(reversed(self.rows))),
                        self.cards.replace("<dd>6h–22h</dd>","<dd>24h</dd>")):
            with self.subTest(altered=altered):
                _,_,actual = normalize_ux137c_routine([altered], [])
                self.assertNotEqual(actual,expected)

    def test_missing_or_duplicate_fields_fail_closed(self):
        missing = self.cards.replace("<div><dt>Modalidade</dt><dd>dia</dd></div>","")
        duplicate = self.cards.replace("<dt>Modalidade</dt>","<dt>Horário publicado</dt>",1)
        for markdown,tables in (([missing],[]),([duplicate],[]),([self.cards],[self.legacy]),([],[])):
            with self.subTest(markdown=markdown):
                with self.assertRaises(RuntimeError):
                    normalize_ux137c_routine(markdown,tables)


if __name__ == "__main__":
    unittest.main()
