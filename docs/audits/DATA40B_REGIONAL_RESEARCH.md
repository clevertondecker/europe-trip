# DATA40B — primeira expansão regional do catálogo

Baseline DATA40A (REC11E): 748/2006 utilizáveis, 779/2006 documentados. A primeira rodada é incremental, sem alterar contratos, critérios, UI ou orçamento. Dois pares antes unknown no catálogo: Colmar–Sélestat 11 min (TER 32300, 05:18–05:29) e Colmar–Stuttgart Hbf 142 min (11:52–14:14, TGV/DB SNCF via Strasbourg, espera 20 min). Tabelas oficiais SNCF Connect de 01/12/2026 consultadas em 30/11. Manifesto contém URLs, serviços e horários. Minima datados, não confirmação de operação em 2027. Ganho esperado de 2 pares (750/2006), Colmar 31→33/59; cesta prioritária inalterada. CI ainda precisa comprovar a projeção.

Consultas suíças não devolveram itinerários integrais suficientes; páginas antigas da SNCF e estações periféricas não promovidas. A expansão seguinte deve priorizar Interlaken, Lucerna, Wengen, Lauterbrunnen e Oeschinensee nas bases Colmar, Freiburg, Belfort, Offenburg, Saint-Louis, Sélestat, Kehl, Saverne e Baden-Baden. Usar horários integrais da SBB ou feed oficial, verificar estações, calendário, acesso e conexões; para Oeschinensee distinguir Kandersteg, teleférico e acesso final. Não somar mínimos de trechos independentes. Não confundir baixa cobertura com baixa compatibilidade logística.

O teste REC11E é restrito à cesta que ele mede; o teste DATA40B reconstrói a baseline anterior e compara os novos pares no catálogo inteiro. Sem novo motor.

## Segunda rodada — cinco novos pares

Reabertura das fontes SNCF revelou tabelas de 02/12/2026: Colmar→Dijon (95 min), Colmar→Annecy (398 min), Saverne→Sélestat (53 min), Sélestat→Saverne (52 min) e Sélestat→Saint-Louis (48 min). Os cinco pares estavam unknown no artefato DATA40A; os dois anteriores também foram reabertos e conferidos na tabela de 01/12. O manifesto retém as pernas integrais, datas e margens; nenhuma inferência de rota inversa. Resultado acumulado esperado: 755/2006 utilizáveis e 786 documentados (+7), Colmar 35/59, Saverne 18/59, Sélestat 21/59. Permanecem pendentes as páginas desatualizadas ou inacessíveis e a pesquisa dos Alpes suíços. CI do novo HEAD necessário para confirmar o ganho.

## Terceira rodada — Freiburg

Duas referências ferroviárias publicadas em Trainline coincidem com mínimos da DB para as mesmas estações: Karlsruhe Hbf 60 min, Baden-Baden 43 min. A DB também publica exemplos diretos datados com a mesma duração. Karlsruhe tem exemplo coincidente nas duas páginas (08/12, 13:21–14:21); Baden-Baden tem exemplos de datas distintas. São referências secundárias de mínimo de rota (nível C), não confirmação independente, nem serviço exato identificado. A média provém apenas da Trainline. O manifesto mantém o suporte da DB e distingue as amostras. Nenhum valor foi inferido do trajeto inverso. Offenburg, Stuttgart e Lörrach têm mínimos divergentes nas versões abertas; permanecem fora desta rodada. Resultado acumulado esperado: 757/2006 utilizáveis, 788 documentados, Freiburg 25/59. CI necessário para confirmar.
