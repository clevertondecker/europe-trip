# DATA41A — expansão de cobertura (pesquisa em andamento)

Baseline: main abb17b0b3e5559e6706f91e5fb263fc27835d57c, DATA40C: 832/2006 utilizáveis, 863/2006 documentados. Meta individual: 30/59. Selecionar as quatro bases com menor cobertura medida pelo motor live, priorizar cesta de 11. A coleta inicial usa dados de SNCF, rede suíça, Luxemburgo, FlixBus e agregadores alemães GTFS (não tratados como confirmação independente). Nenhuma admissão automática, nenhuma alteração de runtime. A fila exclui destinos com última milha não resolvida e pares documentados; ambos devem ser revisados separadamente.

DATA40C: o manifesto versionado ainda registra 36 tabelas sem reprodução rastreável. Não encerrá-las somente por afirmação em conversa; guardar evidência com data, URL, itinerário e resultado de revisão antes de mudar o estado. As consultas dinâmicas e bloqueios HTTP não comprovam ausência de serviço.

Critério de conclusão: revisão por par, evidência publicada datada ou contrato equivalente, preservação de distinção mínimo/serviço/opção integral, delta exato na projeção real e testes integrais. Sem alegação de operação efetiva, retorno, preço ou 2027. Meta não alcançada até haver admissões.

## Coleta inicial executada

[Run 46665255556](https://github.com/clevertondecker/europe-trip/actions/runs/46665255556): 13/13 jobs successful. Baseline 832/2006 usable, 863/2006 documented. Selected: Lörrach 10, Baden-Baden 11, Esch 13, Saarbrücken 13; 73 additional usable pairs needed to reach 30 each. 33 distinct advisory candidates (93 feed/date samples). Per-base counts: {"lorrach":9,"baden_baden":12,"esch":0,"saarbrucken":12}. The manifest `data41a_candidates_2026_12.json` retains job IDs, feed digests, artifact IDs, candidate legs, and initial web checks. No admission: web searches surfaced current-date snippets but opened pages showed older dates; DB route minima are not equivalent to dated service duration. The Luxembourg feed returned zero candidates in both samples, not evidence of no service. Next: exact operator tables, Luxembourg station identity and cross-border continuity, then per-pair qualification.

## Segunda rodada: primeiro par admitido

Run 46667138193: pages falhou por ausência de beautifulsoup4 (corrigida); diagnóstico Esch reconheceu a estação 000220402046, 976 viagens ferroviárias ativas, nenhum dos 43 destinos reconhecido. O ônibus RGTR 306 foi encontrado fora da coleta ferroviária: tabela oficial de setembro de 2026, página 1 inspecionada, viagem 3160, Porte des Sciences 06:04–Christophstr. 07:18 (74 min, seg–sex úteis). Linha corroborada pela administração de transportes e operador Emile Weber; não há confirmação independente do relógio nem de operação. Adição proposta via contrato existente official_bus_timetable, sem alteração de política. Projeção esperada 833/2006 utilizáveis e 864 documentados; CI ainda necessário. DATA40C congelado byte a byte para preservar a medição histórica; teste DATA41A verifica delta live exato. Páginas SNCF/DB continuam sem confirmação exata da data dos candidatos GTFS. Mantêm-se pendências DATA40C.

## Primeira admissão

Run 46668069365 reproduziu a tabela SNCF de 02/12/2026, serviço 9580 Baden-Baden–Lyon 15:35–19:58 (263 min); GTFS e página do mesmo operador. Artefato 15500055079. Mulhouse recebeu HTTP 403. Esch tem estação correta, mas nenhum dos 42 destinos pesquisados possui correspondência no feed luxemburguês. Projeção esperada 833 utilizáveis/864 documentados, ainda depende de CI.

## Terceira revisão — mínimos de rota históricos

Seguindo o contrato DATA40B, Saarbrücken–Baden-Baden (138 min) e Saarbrücken–Offenburg (155 min) foram admitidos como mínimos de rota secundários, com suporte oficial DB de mesma duração e amostras datadas distintas. Não são revalidações de horários de dezembro, nem serviços exatos corroborados. Os valores de GTFS coletados para esses pares permanecem candidatos separados; não são mínimos. Outras 8 observações estão no manifesto, sem admissões: páginas de datas divergentes, mínimos diferentes e anomalias de destino/duração (Cologne). Meta permanece aberta. Projeção 835 utilizáveis e 866 documentados, sujeita à CI.

## Correção de integridade após CI 46674205363

O teste de delta exato detectou Esch–Trier no catálogo sem admissão no manifesto (1 falha em 1.725 testes). Reobservação visual do PDF RGTR 306, edição setembro/2026, página 1: serviço 3160, regime A (lu-ve jours ouvrables), Porte des Sciences 06:04 → Christophstr. 07:18, 74 min. A página oficial da linha confirma o corredor e alerta desvio B49/Igel e mudança de horários em 13/12/2026. Referência rodoviária publicada, não mínimo nem operação datada. Admissão registrada e contrato testado separadamente; preservado o teste de delta exato. Quatro admissões esperadas: 836 utilizáveis, 867 documentados; CI ainda necessária.
