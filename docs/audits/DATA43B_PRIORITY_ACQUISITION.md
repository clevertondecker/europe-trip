# DATA43B — aquisição de evidências prioritárias (incremento 1)

## Escopo e plano

Base de cobertura DATA42: 245/374 utilizáveis na cesta, 129 lacunas; 836/2006 global. Objetivo de +55 admissões pertence à etapa posterior, não a este PR. Reaproveitar os resultados do Transitous, consultar fontes oficiais e preservar evidência bruta/proveniência. Ordenar a fila pela cobertura global de cada base, começando pelas abaixo de 40%, usando measure() do DATA40A; não congelar a fila histórica como se fosse atual. A regressão imprime DATA43B_QUEUE com os pares pendentes atuais, classificação de candidatos em lacuna ou já utilizáveis por coorte e por base. Não há novo cliente, motor, chamada HTTP na CI, nem mutação de catálogo.

## Resultado deste incremento

[Manifesto](data43b_priority_acquisition_2026_12.json) contém seis novos candidatos compostos para Belfort-Ville, dois candidatos históricos recuperados (Interlaken) e referências às duas capturas reais de Baden-Baden (11 pares, 24 alternativas por captura). Não contabilizar 22 pares distintos: são duas consultas ao mesmo conjunto. Os lotes continuam sem metadados completos e são triados pelo DATA43A, mas não aceitos na matriz canônica. O controle Obernai é um resumo, não os bytes detalhados; permanece exploratório.

A SNCF publica amostras até Belfort-Montbéliard TGV. A tabela oficial Mobigo em PDF (páginas 1 e 2, conferidas visualmente) comprova horários programados de Meroux a Belfort-Ville e informa que Meroux e a estação TGV ocupam o mesmo local. A composição mantém as datas e horários efetivamente observados, contabiliza espera nominal e não pressupõe que a ligação entre plataformas seja garantida. Escolhemos esperas de pelo menos 20 minutos no último trecho como triagem, não como regra oficial. Algumas rotas atravessam Paris entre estações: deslocamento urbano ainda não validado. Não somar mínimos de horários incompatíveis.

| Base | Data da tabela SNCF | Chegada à estação TGV | Candidato até Belfort-Ville |
| --- | --- | --- | --- |
| angers | 2026-12-01 | 16:38 | 11:44–17:15 (331 min) |
| annecy | 2026-12-02 | 10:57 | 05:59–12:15 (376 min) |
| le_mans | 2026-12-02 | 16:38 | 12:26–17:15 (289 min) |
| rennes | 2026-12-02 | 16:38 | 11:35–17:15 (340 min) |
| luxembourg_city | 2026-12-01 | 10:19 | 07:13–11:15 (242 min) |
| thionville | 2026-12-01 | 10:19 | 07:41–11:15 (214 min) |

Os horários são amostras históricas ou futuras programadas na data de pesquisa; não confirmam execução, disponibilidade, menor tempo, passagem de volta ou 2027. Todos os resultados compostos precisam de revisão antes de admissão. Os dois registros Interlaken já estavam no DATA41A: não contam como nova pesquisa. Páginas inacessíveis não significam ausência de transporte. Angers→Obernai já possui referência REC06, não conta como ganho; o TER Strasbourg→Obernai observado em 02/12 é somente suporte parcial, não confirmação do controle de 05/12.

## Bloqueio e próximos dados

Política de uso consultada em 01/12/2026: https://transitous.org/api/. Sem coordenação documentada, nenhuma coleta automatizada nova; nenhum acesso por endpoint interno ou staging. O escopo de 129 lacunas não foi concluído. A primeira rodada usa a nova fonte **por reaproveitamento** e fontes oficiais para novas evidências. Prosseguir com as lacunas restantes, em particular bases de baixa cobertura; DATA43C deve confirmar a composição dos trechos e a correspondência de itinerários antes de qualquer admissão. Cobertura oficial não muda neste incremento.

## Incremento 2 — 01/12/2026

Oito novos candidatos compostos para 02/12/2026. Todos os trechos SNCF foram observados em tabelas explicitamente datadas de 02/12; o trecho Mobigo é uma tabela oficial válida nessa data (páginas 1 e 2 conferidas visualmente). A composição não é uma viagem publicada de ponta a ponta e não prova operação. A espera nominal mínima escolhida neste incremento foi 15 minutos, não regra oficial de conexão. A única transferência urbana entre estações de Paris (Rennes–Obernai) permanece não verificada. Os trechos do mesmo dia não foram misturados com tabelas de novembro.

| Base | Destino | Saída | Chegada | Minutos | Trocas |
|---|---|---|---|---:|---:|
| baden_baden | obernai | 07:55 | 10:22 | 147 | 2 |
| saarbrucken | obernai | 06:10 | 09:23 | 193 | 2 |
| luxembourg_city | obernai | 07:13 | 09:53 | 160 | 1 |
| annecy | obernai | 05:59 | 13:23 | 444 | 2 |
| rennes | obernai | 07:48 | 13:23 | 335 | 2 |
| saarbrucken | colmar | 06:10 | 09:21 | 191 | 2 |
| baden_baden | belfort | 15:35 | 18:15 | 160 | 1 |
| saarbrucken | belfort | 06:10 | 11:15 | 305 | 3 |

Total: 14 novos candidatos compostos distintos em dois incrementos; dois históricos recuperados e 11 pares históricos Transitous (não somar a este total, há sobreposição). A CI DATA43A 46731568838 confirma 245/374 utilizáveis e 836/2006 global; os candidatos ainda não foram medidos como lacunas individualmente pela CI do #319. Não presumir +14 de cobertura. Testes novos conferem datas, sequência, fontes por trecho, esperas e endpoints. Nenhuma consulta nova Transitous nem alteração de produção. O PR #319 foi retargetado para main após o merge do #318. A CI do novo HEAD deve reproduzir a medição.

## Correções do review — contrato v2

- Todos os 14 candidatos compartilham o mesmo contrato por trecho: URL, data de tabela ou vigência, serviço, estações, data de observação e relação da conexão. As seis composições iniciais foram normalizadas a partir das informações já registradas, sem inventar capturas. Não houve nova conferência externa: todas as fontes de operador têm `reported_observation_no_archived_source_snapshot`, sem bytes arquivados ou hash. O registro é uma transcrição com proveniência declarada, não uma evidência reproduzível ou corroborada; DATA43C deve obter evidência verificável antes da promoção.
- Quatro conexões entre estações de Paris permanecem explicitamente não cronometradas: Angers/Le Mans/Rennes→Belfort (60/60/67 min) e Rennes→Obernai (67 min). Meroux/TGV é co-localização, não mesma parada. Todas as conexões são não verificadas; `transfers` conta trocas de serviços ferroviários, não trocas multimodais. Triagem única de 15 min intermediários e 20 min Meroux, não garantia de conexão.
- Um único validador de composições testa data, origem/destino, fonte, serviço, cronologia, conexão, estado experimental e ausência de snapshot. Testes negativos verificam mutações de origem, datas, vínculo e classificação de conexão, promoção e cronologia.
- A fila usa `measure()` live e separa candidatos novos, históricos recuperados e Transitous não qualificado. Cada coorte tem contagens e pares já utilizáveis/pendentes, inclusive por base; união deduplicada para não somar sobreposições. Candidatos já utilizáveis permanecem no registro histórico, mas não contam como progresso na fila de lacunas. O relatório não declara ganho oficial nem congela resultados ainda não medidos. A meta +55 permanece na admissão posterior.

## Reobservação documental — 01/12/2026

A CI 46742187698 confirmou 14 novos pares em lacunas, dois históricos e cinco lacunas Transitous (duas sobreposições), totalizando 19. O [registro de reconferência](data43b_documentary_recheck_2026_12.json) cobre todos os 19.

- 11 composições tiveram todos os serviços e horários de seus trechos reencontrados em tabelas explicitamente datadas de 02/12/2026 e PDF Mobigo vigente (páginas 1–2 verificadas visualmente). Angers, Luxemburgo e Thionville → Belfort também coincidiram integralmente, mas em 02/12 em vez de 01/12; são novas amostras, sem validar retrospectivamente a data original.
- As quatro trocas urbanas de Paris têm orientação SNCF para 15 min de metrô a Gare de l'Est e 20 min a Gare de Lyon. Sobra nominal de 40–52 min, não garantia de conexão, pois acesso às plataformas, espera e operação não foram confirmados. O PDF Mobigo comprova co-localização Meroux/TGV, não tempo de caminhada.
- Outros cinco pares: três Interlaken têm confirmação do corredor IC61 Basel SBB–Interlaken West, não da viagem completa. Haut-Koenigsbourg: calendário Fluo, 05/12/2026 ativo e último trecho de 30 min. Vianden: RGTR 181 documentado; sem ligação completa a partir de Baden-Baden.
- O registro preserva horários factuais, URLs e localizadores por trecho, sem inventar hashes ou snapshots. Não é confirmação independente do mesmo operador nem validação do itinerário integral do Transitous. Nenhuma admissão, nenhuma mudança de cobertura; os cinco pares parciais e as conexões completas permanecem pendentes.

## Fechamento parcial e review de elegibilidade

[Registro do follow-up](data43b_followup_eligibility_2026_12.json) preserva as evidências anteriores e as alternativas novas para Interlaken West em 02/12/2026: Lörrach 08:30–11:22 (172 min), Saarbrücken 05:10–11:22 (372 min), Baden-Baden 06:27–11:22 (295 min, trechos alemães somente no texto indexado datado; página integral retornou agosto). Os quadros suíços 501, 500 e 310 foram visualmente revisados. São composições novas, não confirmação exata das amostras anteriores; a de Baden-Baden também diverge da data do Transitous. Todos os horários de conexão são nominais, nenhuma promoção.

Haut-Koenigsbourg: Fluo 500 funciona em 05/12, não 02/12; não combinar dias incompatíveis. Vianden: RGTR 181 confirmado, mas CFL e cadeia completa não reproduzidas. Assim, dois pares ainda não têm alternativa integral, e os cinco originais não foram confirmados exatamente.

Review dos 14: nenhum se enquadra, como está registrado, em um tipo admitido pelo REC06 sem reinterpretar a duração composta como mínimo publicado ou serviço direto. REC11D multimodal exige evidências retidas de serviço, calendário e regras de transferência. REC11 é diagnóstico, não veto adicional. DATA43C deve obter itinerários publicados equivalentes ou evidências compatíveis com o contrato existente, resolver as conexões e divergências de data, sem alterar catálogo neste PR. Não foram encontrados erros de cronologia nas novas composições; novos testes protegem escopo, aritmética e não admissão. CI do novo HEAD necessária.
