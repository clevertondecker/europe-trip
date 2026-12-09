"""UX137D read-only weekly presentation keeps every field and escaping."""
import unittest
from copy import deepcopy
from html import escape
from smart_calendar_ui import calendar_week_html


class CalendarWeekPresentationTests(unittest.TestCase):
    def test_all_day_fields_are_preserved_in_order(self):
        rows=[
            {"Dia":"Seg","Data":"20/09/2027","Etapa":"Temporada europeia",
             "Contexto":"Instalação","Passeio":"Livre/sem passeio",
             "Viagem/descanso":"—","Situação":"Protegido"},
            {"Dia":"Ter","Data":"21/09/2027","Etapa":"Temporada europeia",
             "Contexto":"Trabalho remoto","Passeio":"Sem data aprovada",
             "Viagem/descanso":"Viagem: A & B","Situação":"Proposta"},
        ]
        before=deepcopy(rows)
        markup=calendar_week_html(rows)
        self.assertEqual(markup.count('class="ux137d-day"'),2)
        for row in rows:
            self.assertIn("<h3>"+escape(row["Dia"]+" · "+row["Data"])+"</h3>",markup)
            for key,value in row.items():
                if key not in ("Dia","Data","Etapa"):
                    self.assertIn("<dt>"+escape(key)+"</dt><dd>"+escape(value)+"</dd>",markup)
        self.assertEqual(markup.count("Etapa: Temporada europeia"),1)
        self.assertNotIn("<dt>Etapa</dt>",markup)
        self.assertLess(markup.index("Seg ·"),markup.index("Ter ·"))
        self.assertEqual(rows,before)

    def test_mixed_stages_keep_per_day_context(self):
        rows=[{"Dia":"Seg","Data":"20/09/2027","Etapa":"Itália"},
              {"Dia":"Ter","Data":"21/09/2027","Etapa":"Temporada europeia"}]
        markup=calendar_week_html(rows)
        self.assertIn("<dt>Etapa</dt><dd>Itália</dd>",markup)
        self.assertIn("<dt>Etapa</dt><dd>Temporada europeia</dd>",markup)
        self.assertNotIn("ux137d-week-stage",markup)

    def test_italy_editorial_is_escaped_and_not_an_assignment(self):
        row={"Dia":"Sáb","Data":"11/09/2027","Programa sugerido":"Roma <centro>",
             "Passeio":"Livre/sem passeio","Situação":"Sugestão"}
        markup=calendar_week_html([row])
        self.assertIn("Roma &lt;centro&gt;",markup)
        self.assertNotIn("<centro>",markup)
        self.assertIn("<dt>Passeio</dt><dd>Livre/sem passeio</dd>",markup)


if __name__=="__main__":
    unittest.main()
