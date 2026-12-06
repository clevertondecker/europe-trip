# DATA49A — Pesquisa dirigida de retornos

## Escopo e aceite
Reaproveitar REC12D1 sem criar novo roteador, alterar ranking ou iniciar D2. Priorizar retornos que afetam candidatas competitivas, preservar estação, data, direção, fonte e tipo de duração; ausência não é zero. Não promover horários históricos à REC11 nem confirmar viagem em 2027. Testar direção, semântica, paridade e benchmark; executar auditoria real das 34 bases e relatar delta sem confundir contexto com qualificação.

## Rodada 1 — 05/12/2026
Reabertas as páginas SNCF Connect de três pares antes registrados apenas na auditoria REC12D1. Cabeçalho das três páginas: domingo 06/12/2026; itinerários publicados:

| Origem | Destino | Partida | Chegada | Minutos | Serviço | Fonte |
|---|---|---|---|---:|---|---|
| Obernai | Sélestat | 19:31 | 20:04 | 33 | TER 31786 | https://www.sncf-connect.com/train/horaires/obernai/selestat |
| Obernai | Colmar | 19:31 | 20:21 | 50 | TER 31786 / 96239 | https://www.sncf-connect.com/train/horaires/obernai/colmar |
| Obernai | Mulhouse | 19:31 | 20:44 | 73 | TER 31786 / 96239 | https://www.sncf-connect.com/train/horaires/obernai/mulhouse |

Sélestat direto; Colmar e Mulhouse publicados como itinerários completos com conexão de 7 minutos em Sélestat, não soma manual de mínimos. São três pares distintos mas compartilham serviços; não tratar como três observações independentes da mesma rota. A página é dinâmica; preservar data e ressalva. Registros admitidos apenas como contexto REC12C, com return_verified=False e valid_for_2027=False. Nenhuma evidência promovida à política de recomendação.

## Pendências
Retornos completos da Suíça, Saverne e Saint-Louis e validação de semântica para eventual promoção futura. CI e auditoria pendentes; delta esperado +3 pares contextuais no inventário, não necessariamente +3 pares usados na projeção (precedência da evidência existente). Nenhuma alteração de orçamento, plano ou classificação. Não fazer merge antes de review e CI.


## Rodada 2 — 05/12/2026
Páginas diretas Obernai→Saverne e Obernai→Saint-Louis indisponíveis; itinerários oficiais para Nancy/Basel exibem paradas intermediárias exatas. Admitir somente prefixos explicitamente publicados (sem somar mínimos), como contexto histórico e sem assumir cotação direta. As duas amostras suíças são tabelas secundárias datadas, sem IDs de serviço/estações de troca, não confirmação de operadora. Os cabeçalhos de data e linhas foram verificados na mesma página; não utilizar datas do índice de busca.

| Par | Data | Saída | Chegada | Min | Fonte |
|---|---|---|---|---:|---|
| Obernai → Saverne | 2026-09-20 | 17:59 | 19:13 | 74 | https://www.sncf-connect.com/train/horaires/obernai/nancy |
| Obernai → Saint-Louis | 2026-11-05 | 19:26 | 21:00 | 94 | https://www.sncf-connect.com/train/horaires/obernai/bale |
| Interlaken Ost → Mulhouse | 2026-10-27 | 16:04 | 18:43 | 159 | https://www.thetrainline.com/en/train-times/interlaken-ost-to-mulhouse |
| Lauterbrunnen → Mulhouse | 2026-09-08 | 15:01 | 18:09 | 188 | https://www.thetrainline.com/en/train-times/lauterbrunnen-to-mulhouse |

- Obernai → Saverne: Trecho inicial de itinerário publicado para Nancy; parada Saverne às 19:13, troca de 18 min em Strasbourg. Domingo histórico, não cotação direta ou horário de 2027.
- Obernai → Saint-Louis: Trecho inicial de itinerário publicado para Basel SBB; parada Saint-Louis (não La Chaussée), troca de 11 min em Sélestat. Quinta-feira histórica, não horário de fim de semana ou de 2027.
- Interlaken Ost → Mulhouse: Tabela datada de terça-feira, uma troca, sem identificação dos serviços ou estação de troca. Fonte secundária; não confirma operação, estação Mulhouse Ville específica, retorno noturno ou 2027.
- Lauterbrunnen → Mulhouse: Tabela datada de terça-feira, duas trocas, sem identificação dos serviços ou estações de troca. Fonte secundária; não confirma operação, estação Mulhouse Ville específica, retorno noturno ou 2027.

Localizadores: SNCF Nancy L21–24, L162–172; SNCF Basel L21–24, L365–380; Trainline Interlaken L204–218; Trainline Lauterbrunnen L196–210. Delta esperado do inventário: +4 contextos, dois oficiais e dois secundários; total DATA49A +7 frente à main. Nenhum retorno promovido a qualificado. CI/relatório real pendentes; ranking inalterado por desenho. Não iniciar REC12D2.

## Validação da rodada 2 — 05/12/2026
CI integral aprovada para `2e981ea315d979e372fe62c3018176e90cb30864`: validate, checks, quatro shards e benchmark (runs 47580149968 e 47580150032). Auditoria real REC12D1_AUDIT no job 145862576782: 34 bases, 13 destinos, 870 pares únicos; 428 consultas fora da matriz (60 recuperadas, 4 inutilizáveis, 364 desconhecidas). Contextos direcionais: 5 → 12; hipóteses de grupo sem ausência documental: 48/204 → 55/204; hipóteses com todos os trechos selecionados/recuperados: 0/204 → 0/204. Comparação com o relatório REC12D1; nenhuma promoção de contexto a evidência qualificada. O ganho é documental, não operacional nem prova de economia. Manter o gate de REC12D2 para comparação indicativa: a auditoria ainda não demonstra hipóteses inteiramente selecionadas/recuperadas. As fontes dinâmicas permanecem sujeitas à revalidação; não afirmar validade 2027. Este registro não substitui a CI do novo HEAD nem autoriza merge automático.
