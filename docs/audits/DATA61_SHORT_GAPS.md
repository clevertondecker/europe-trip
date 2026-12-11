# DATA61 — lacunas bilaterais de curta distância

Baseline: DATA60 mergeado e607f486c7628c012e65617e81fcd907a1b3c502; cobertura medida em run 48843883784 artefato 16553894384, after.json SHA256 69c199311680e524392c154db0be5f09f8882d0aad71c4aa5ad7b09030578dd1. Os 20 trajetos do plano foram reconciliados com as lacunas do artefato; nenhum repetido dos quatro lotes Transitous. 22 papéis de pesquisa (dois trajetos nos dois sentidos da projeção). Nenhuma chamada Transitous adicional.

## Coleta
Run 48846180667: 6 artefatos, 41 candidatos em 19 trajetos físicos; Ghent→Lille sem candidato na busca limitada. Resultados por feed (amostras): SNCF 8, Swiss 9, Germany long 10, Germany regional 10, CFL 2, SNCB 2. Não inferir inexistência de serviço pela ausência. Não presumir independência entre feeds que redistribuem horários.

## Admissões documentais propostas
- Basel SBB → Freiburg(Breisgau) Hbf, 88 min, 16:16–17:44: Swiss 16557246255, ICE 276 + RE7 5334, transferência 27 min no stop ch:1:sloid:90 Basel Bad Bf, distinto de Basel SBB. Regra tipo 2, 240 s publicada no stop exato. Alternativa composta; não afirmar que é o menor tempo.
- Basel SBB → Belfort-Ville, 101 min, 19:51–21:32: SNCF 16556920433, 96248 + 830436, mesmo stop TER-87182063 Mulhouse, espera 43 min. Chegada tardia preservada, não recomenda passeio.
- Stuttgart Hbf → Offenburg, 143 min, 15:32–17:55: Germany regional 16556316375, RE1 v2qe + RE2 or0a, mesmo stop dcsk Karlsruhe Hbf, espera 42 min. Não atravessa o corredor Offenburg–Kehl. Sem inferir número comercial.

Seis capturas revistas nas linhas originais de trips, routes, stops, stop_times, calendar/calendar_dates, frequência e regras de transferência. Sem templates de frequência, sem regra publicada nos dois últimos casos, margem editorial mínima 20 min. As três referências cobrem o papel destination_to_base; os três destinos são bases reais e Stuttgart/Basel são destinos apenas na projeção atual. Nenhuma promessa de frequência, preço, disponibilidade, operação ou validade 2027.

## Candidatos preservados
Beaune→Dijon, Bruxelles→Lille/Liège/Namur/Aachen, Épernay→Reims, Freiburg→Offenburg, Stuttgart→Karlsruhe, Köln→Aachen/Liège, Paris→Reims/Arras/Le Mans/Lille, Luxembourg→Trier: diretos com GTFS, ainda sem corroboração independente no dia 20/12. SNCF Connect frequentemente mostra 11/12 ou 12/12 e não a data-alvo; não combinar datas. Paris→Arras, MaxRadar mostra 7189 19:51–20:39 em 20/12 (https://maxradar.clementdesouche.fr/departs/paris-intramuros/arras/2026-12-20/), mas independência da fonte não demonstrada. Stuttgart→Baden-Baden tem opção via Karlsruhe-Durlach, mas RB45 segue para Kehl, corredor com restrição documentada no DATA59; manter para revisão de impacto. Ghent→Lille não encontrado; não declarar inexistência de serviço. Detours Swiss Paris→Le Mans/Lille via Champagne-Ardenne TGV (290/348 min) não incorporados apenas para contornar gate dos serviços diretos.

Ganho previsto: 3 registros no catálogo, de 521 para 524. Ganho efetivo de projeção depende da medição. CI integral e revisão de cobertura obrigatórias.
