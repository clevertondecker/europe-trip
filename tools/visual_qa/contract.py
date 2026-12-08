"""Stable QA scenario and section contracts, independent of Playwright."""
CASES = [(str(n), width, height, "light", sidebar)
         for n in (2, 3, 5) for width, height, sidebar in
         ((1440, 900, "expanded"), (390, 844, "collapsed"))]
CASES += [("2", 1440, 900, "dark", "expanded"),
          ("partial", 1440, 900, "light", "expanded"),
          ("2", 1440, 900, "light", "collapsed"),
          ("rail", 1440, 900, "light", "expanded"),
          ("rail", 390, 844, "light", "collapsed")]
BASES = ("strasbourg", "mulhouse", "colmar", "lille", "metz")
HEADINGS = ("O que pesa na decisão", "O que diferencia as cidades?",
            "O que ainda pode mudar a decisão", "Continuar planejamento")


def case_key(case, width, theme, sidebar):
    return f"{case}-{width}-{theme}-{sidebar}"


def case_base_count(case):
    return 2 if case in {"partial", "rail"} else int(case)
