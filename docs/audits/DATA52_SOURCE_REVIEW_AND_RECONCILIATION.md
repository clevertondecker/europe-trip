# DATA52 — revisão de precedência, extração e moradia (09/12/2026)

CI 48391474965, shard 1, baseline efetivamente medida: Strasbourg 7/12 retornos, Mulhouse 7/13; moradia DATA26A 6/4, escopo tarifário comum 5; coworking noturno 3/0. Benchmark 48391474929 e Visual QA 48391475145 passaram. Shard 0 falhou porque a referência Strasbourg→Mulhouse foi admitida no catálogo, mas não selecionada. Aplicar mecanismo existente de reconciliação de serviços distintos: expanded_rail_sample_2026 16/11, 49 min (TGV), 53 min TER representativo; four_base_routes_2026 15/11 53 min; ROUTES7 snapshot 17/11 49 min não reproduzido. Amostra TER 832333 de 19/12, 64 min, não é o mesmo serviço. Não alterar precedência genérica ou observações históricas. Teste exige ganho selecionado.

## Riquewihr
Run 48391000145 artefato 16328629008: 8 candidatos completos em 4 dias, comentário 7563894729. Domingo 20/12: linha 816 CG68:1008596-1010263:2617208, 17:43–18:10, CG68:575→CG68:130; conexão CG68:130→SNCF:OCETrainTER87182014 tipo 0 e hipótese 20 min; TER 20103 18:31–18:51 Mulhouse ou 96236 18:36–19:09 Strasbourg. Candidato não é admissão. Extrair dados brutos dos serviços já identificados, incluindo calendário/exceções e permissões de embarque/desembarque, antes de ampliar o contrato REC11D bus-first. Nova execução é revisão da captura dos mesmos pares/datas, não quarta rodada de pesquisa. Nenhum novo par.

## Moradia
Admitido documentalmente, sujeito à CI: https://www.morningcroissant.fr/appartement/3-pieces-renove-strasbourg-centre-44711 L36–144, 59m², 2 quartos, 3 pessoas, 1 mês a ilimitado, 1600+200 EUR/mês, caução 1800, utilidades incluídas. Snapshot individual indexado na última semana. Escritório anunciado, dois postos não verificados.
Preliminar, não ganho de cobertura: https://www.morningcroissant.fr/appartement/electricite-internet-inclus-44996 L35–53,78–89,90–181,382–398, 48m², 1 quarto, 4 pessoas, 1040+210 EUR, caução 750, limpeza obrigatória 80, conflito prazo máximo 10/12; aliases não são unidades novas. 
Outras triagens desta revisão:
- 46007 Suite Moka (Mulhouse) https://www.morningcroissant.fr/appartement/suite-moka-electricite-et-internet-46007 L35–39,173–179: €1400, dois quartos e dois postos anunciados; texto 1–10 meses, ficha mínimo 3 meses. Não elegível por ficha.
- 46895 https://www.morningcroissant.fr/appartement/appartement-etudiant-46895: estudantes, capacidade 1, mínimo 3 meses; rejeitado.
- 43535 https://www.morningcroissant.fr/appartement/appartement-neuf-grand-standing-43535 L49–51: descrição mínimo 6 meses, não qualificar.
- 44886 https://www.morningcroissant.fr/appartement/grand-studio-avec-balcon-roberstau-44886 L30–36,81–109: estúdio de 24m² mas ficha 1 quarto, €780; não inferir quarto separado.
- 47808 https://www.morningcroissant.fr/appartement/t2-jardin-des-deux-rives-47808: €999, ficha 1 pessoa; rejeitado.
- 42353 https://www.morningcroissant.fr/appartement/3-pieces-cosy-meuble-proximite-cv-42353: €2151, 62m², 1 quarto, mínimo 1 mês, snapshot 7 meses; fonte antiga, conferir vigência.
- 33933 https://www.morningcroissant.fr/appartement/2-pieces-cosy-proche-cathedrale-33933: €1500, bail mobilité explícito, elegibilidade pendente.
- 42960 e 47405 já existem no catálogo. Não duplicar.
- Innov-Home 1310 e 3814: https://ppd.innov-home.fr/location--meuble--1310 e https://ppd.innov-home.fr/location-appartement-meuble-mulhouse-3814, primeira €310/390/410 semana (condições de ocupação), segunda preço oculto. Semana dom→sex, fim de semana apenas sob condição. Não extrapolar.
- Lamaisonette página Mulhouse https://lamaisonette.fr/location-meublee/mulhouse anuncia 2 unidades, mas ambas em outros municípios (Kaysersberg e Colmar); não contar.
- StayFlex https://www.stayflex.fr/ unidades Oceanic e Fuji em Mulhouse, preços noturnos, sem mensalidade documentada; leads.
- Leboncoin 3324905884: acesso direto bloqueado, bail mobilité, sem preço/ocupação completo na captura; não admitir.

## Tarifas
SNCF https://www.sncf-connect.com/train/trajet/strasbourg/obernai L36–47 e https://www.sncf-connect.com/train/trajet/obernai/strasbourg L37–48, €4 por trecho nos dias 12 e 13/12; par já bilateral no FIN06C2. Sem ganho novo; não duplicar mesma célula. Mulhouse–Obernai ainda sem preço integral no calendário. Pesquisa de passe Jungfrau não equivale a tarifa simples Lauterbrunnen/Interlaken; não somar passe a bilhete coberto. Sem novo registro tarifário desta revisão.
