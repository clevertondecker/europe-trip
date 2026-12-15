# BASE04B — avaliação pública e handoff de pesquisa (14/12/2026)

## 1. Método e reprodução

- [Auditoria 39 × 68](https://github.com/clevertondecker/europe-trip/actions/runs/49447491569), artefato 16836507679, SHA256 `ebb9e314ef69b39d7c828a78ebb181517d8ff43629451661c285df1609200f86`: REC01/02/10/11 reais, escopo público igual e prioridade sintética interessada para todos, sem dados privados. Replay das 34 bases em subconjunto idêntico sem diferença nas células, rotas ou resultado de recomendação. Mais dois replays com prioridades mistas (inclui planned_only, descarta discarded) e pesos padrão/alternativos; paridade exata. 39 bases × 68 destinos em 1,287 s incluindo comparações e replays, ambiente CI, não SLA.
- [Replay regional](https://github.com/clevertondecker/europe-trip/actions/runs/49447829606), artefato 16836807638, SHA256 `7996eb1eb93267ee162aa34ceea87eca6fd7bc2aa33e2f82ab9f5e125d034c2e`: dez bases individualmente, mesmos extratos originais de A (nove arquivos com hashes conferidos), 19/20/22 de dezembro, ida 06–12h, retorno 15–22h, máximo quatro pernas, mesmas regras de transferência e terminal. Sem novas chamadas a provedores. Não é busca exaustiva: grafo retido tem cobertura desigual, uma melhor amostra por direção pode perder pares úteis. Local é separado. Não misturar contagens com os suplementos de A.
- Registro candidato: 221 serviços datados em 21 direções validados com REC06; publicações SNCF/Fluo do mesmo operador (REC11 B, não A). Escopo explícito, sem inserção global em REC06, sem mínimo artificial, sem promessa operacional ou frequência. Na interseção estrita dos 170 pares candidata × base atual, apenas Brumath/Saverne, Nancy, ida domingo 20/12 (74/60 min) possui amostra corroborada comum. Não há base para declarar superioridade geral.
- REC04 opt-in: cinco perfis comparáveis/researchable, recommendable/scenario_selectable/detailed_budget_supported/official_plan_supported=false. Demais capacidades iguais. O catálogo principal permanece com 34 bases.

## 2. Referências qualificadas e amostras comparáveis

Contagens REC10 avaliáveis incluem locais e referências de categorias diferentes; não são número de serviços diretos ou cobertura operacional. Paris é melhor exemplo preliminar estação–estação nos três dias, ida/retorno abaixo ou igual a 180 min; não certifica elegibilidade.

| Base | REC10 avaliáveis /68 | REC11 B ida | Pares ≤90 min sábado/domingo/terça (replay uniforme) | Paris: dias ambos ≤180 |
|---|---:|---:|---|---:|
| Colmar | 45 | 0 | 6/5/6 | 3 |
| Sélestat | 36 | 0 | 6/5/8 | 3 |
| Strasbourg | 55 | 2 | 5/3/4 | 3 |
| Mulhouse | 56 | 2 | 5/4/5 | 3 |
| Saverne | 34 | 2 | 3/1/0 | 2 |
| Barr | 2 | 2 | 1/1/4 | 0 |
| Benfeld | 4 | 4 | 3/4/5 | 3 |
| Brumath | 4 | 4 | 4/4/3 | 2 |
| Rouffach | 3 | 3 | 5/2/7 | 0 |
| Châtenois | 0 | 0 | 4/4/5 | 0 |

As cinco candidatas permanecem REC10 "pesquisa insuficiente". As 34 anteriores foram avaliadas no artefato público, sem alterar os pesos ou resultado oficial; este quadro destaca apenas os dez pares regionais. Nenhuma candidata demonstrou vantagem ampla com evidência homogênea. Strasbourg oferece a melhor duração amostrada para Paris (104–106 min por trecho); Sélestat 131–135, Colmar 146–149, Mulhouse 161, Benfeld 159–175. Domingo Brumath 210 min ida neste replay, 193 na busca ampliada A: ambos excedem 180. A diferença é efeito do recorte do coletor, não conflito de horários confirmados.

## 3. Parecer de continuidade, não promoção

| Candidata | Disposição | Evidência e pendências |
|---|---|---|
| Benfeld | Prioridade para investigação financeira e confirmação logística em C, condicionada a autorização | Paris passou nas três datas em A e no replay uniforme; conectividade regional razoável, mas pares curtos não superam Colmar/Sélestat no replay. Confirmar oferta habitual, acesso da moradia à gare, custos e conexões efetivas. |
| Brumath | Investigar mais antes de recomendar habilitação | Próxima de Strasbourg e bons exemplos regionais, porém domingo Paris excede 3h; confirmar alternativas habituais e custo líquido. |
| Rouffach | Investigar mais, foco custo e destinos do sul | Bons pares em alguns dias; não demonstra limite Paris nas três datas. Validar acesso a Colmar e linhas locais. |
| Barr | Investigar mais, prioridade menor | Poucos pares curtos no replay e ida Paris acima de 3h; não é prova de ausência. Só avançar com vantagem de moradia/acesso demonstrada e confirmação do requisito. |
| Châtenois | Investigar mais, prioridade menor | Dependência da linha P811 via Sélestat; horários de última volta, paradas exatas, caminhada e Paris pendentes. Não copiar dados de Sélestat. |

Nenhuma exclusão automática por lacuna. Nenhuma cidade habilitada ou aprovada para adoção. Colmar/Sélestat continuam referências fortes para comparação; manter a escolha e roteiro atuais. C deve usar evidência financeira separada de logística e autorização explícita para qualquer promoção. Não confundir a prioridade de pesquisa de Benfeld com autorização de adoção.

FIN14 #471: auditoria documental parcial; arquivo estruturado `data/housing_quote_observations_2027.json` não contém registros nas categorias candidates/monthly_offers/quotes atribuídos diretamente às cinco IDs novas. Não transportar preço de município vizinho ou comentário para orçamento oficial. Zero cotações integrais confirmadas. C precisa demonstrar escopo de moradia, internet, encargos, caução e transporte, sem novo ranking financeiro implícito.

## 4. Riscos e gates

- 20 últimas milhas, seis lacunas de A e guarda durável dos extratos originais pendentes. Snapshot compacto e registro de capturas diretas persistidos no branch B; não equivalem ao arquivo completo de A.
- O replay homogêneo é limitado ao grafo retido, não à oferta real inteira; pares alternativos e frequência precisam de pesquisa adicional. Não extrapolar para 2027.
- A comparação manual 2–5 reaproveita o escopo ativo e não altera planos/prioridades. A consulta tem entrada explícita em Explorar alternativas; a comparação tradicional permanece no contrato histórico.
- CI, QA visual do HEAD integrado e review formal devem passar antes de encerrar. Sem merge automático, TinyFish, nova despesa ou mudança no ledger.

## 5. Correções do review formal 6343495314

- Classificação compartilhada em `base04b_comparison_diagnostics.reference_bucket`, exclusivamente para apresentação. No recorte público de 39 × 68: 900 referências indicativas, 29 datadas/opções, 111 integrais não ferroviárias, 34 locais, 27 disputadas e 1551 pendentes; nenhuma referência satisfaz simultaneamente mínimo explícito, dois terminais nomeados e escopo comparável estrito. Não é redução da cobertura REC10, nem negação dos mínimos publicados: faltam condições para apresentá-los como mínimos de estações reconciliadas. Sem mudança de ranking.
- Serviços diretos A (independente) e B (mesmo operador) separados. Único match B permanece Nancy, Brumath/Saverne no domingo. Modalidades do snapshot são trem, trem + não ferroviário e não ferroviário não discriminado; não inferir ônibus exclusivo quando a fonte não discrimina. Consulta exibe estados dos suplementos por direção, horários/terminais/hipóteses da janela padrão, fonte/escopo e ressalva de 4h no terminal.
- [Replay independente e persistência aprovados](https://github.com/clevertondecker/europe-trip/actions/runs/49450420901): baseline congelado da1c903, HEAD 57d0c3a, produção 34 × 68 (2312 células), dois replays de prioridades/pesos (136 células cada), hashes da matriz, resultado de recomendação e REC11 idênticos, além de perfis, REC06 e REC04. Sem regressão detectada.
- [Relatório durável](base04b_public_comparison_2026_12.json) versionado: 39 bases, 170 comparações, dez resultados regionais e digests de baseline; payload SHA256 `ca0bb171638523816c149074b475298bf8e19726fb2904e4b1af830220683666`. Os extratos originais de A continuam sujeitos a guarda durável; o resumo não substitui os arquivos brutos.
- [Testes da consulta](https://github.com/clevertondecker/europe-trip/actions/runs/49450309321) e [diagnóstico](https://github.com/clevertondecker/europe-trip/actions/runs/49450309207) aprovados, benchmark 5 × 68 0,162 s (caches B limpos) / 0,091 s (repetição). [QA navegador](https://github.com/clevertondecker/europe-trip/actions/runs/49450309250) aprovado em 1440 e 390, artefato 16837876696 SHA256 `99e97ef6e33927b0ac95fd155a40afa8283a4dae7a75aa2fb3aefccb00bf8dae`; captura mobile inspecionada. Testes finais incluem mudança de escopo, aliases, modalidade, dados ausentes e integridade do resumo. CI geral do HEAD final deve ser verificada após o commit normal (o commit automático do relatório exigiu aprovação do workflow).
