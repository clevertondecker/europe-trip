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
