# DATA41A — revisão independente: coleta orientada por fontes de alto rendimento

**Status: proposta para investigação e segunda opinião. Substitui o MVP de processamento em lote originalmente apresentado no PR #316. Não implementar, alterar o catálogo ou fazer merge nesta etapa.**

## Prompt

Atue como Staff Software Engineer, especialista em Python, GTFS, qualidade de dados, transporte multimodal e arquitetura pragmática. Realize uma investigação crítica e independente no repositório `clevertondecker/europe-trip`. O objetivo é acelerar a obtenção de informações confiáveis para decidir a cidade-base da viagem, e não construir uma plataforma de engenharia de dados. Não presuma que esta proposta é superior à anterior; procure evidências que possam refutá-la e considere alternativas mais simples.

## 1. Contexto verificável

- PR #315 (DATA41A), HEAD de referência `d481350e07819f4b1c90fe36d9f09998504c92c7`. [CI 46678935022](https://github.com/clevertondecker/europe-trip/actions/runs/46678935022): 1.725 testes, 3 ignorados, zero falhas.
- Catálogo: 34 bases × 59 destinos = 2.006 pares dirigidos. Baseline antes do DATA41A: 832 utilizáveis, 863 documentados. HEAD do PR: 836 utilizáveis (41,67%), 867 documentados. Cesta de 11 prioritários: 245/374 utilizáveis, 254/374 documentados. Não confundir cobertura documental e utilizável.
- [Coleta 46665255556](https://github.com/clevertondecker/europe-trip/actions/runs/46665255556): seis redes, duas datas (02 e 05/12/2026), 93 amostras GTFS e 33 pares distintos. Quatro novas admissões: Baden-Baden–Lyon (serviço datado corroborado pelo mesmo operador); Saarbrücken–Baden-Baden e Saarbrücken–Offenburg (mínimos históricos com suporte oficial); Esch–Trier (tabela oficial rodoviária, pesquisa complementar).
- Três admissões pertenciam aos 33 candidatos; restam 30 (Baden-Baden 11, Saarbrücken 10, Lörrach 9, Esch zero). Quatro têm candidatos diretos. Isso indica geração de candidatos já parcialmente automatizada, mas não prova a causa da baixa conversão.
- Meta anterior: 30/59 utilizáveis em cada uma das quatro bases. Lörrach 10, Baden-Baden 12, Esch-sur-Alzette 14, Saarbrücken 15; faltam 69 pares. Questione a utilidade de perseguir uniformemente essa meta; não a altere silenciosamente.
- Viagem: casal em trabalho remoto durante a semana, base francesa ou região próxima, passeios em fins de semana, possibilidade de pernoite uma ou duas vezes por mês. Paris é obrigatório, mas não precisa estar a menos de três horas. A decisão deve considerar hospedagem, logística e destinos prioritários, sem inventar preferências ou declarar uma base vencedora sem evidência.
- As 36 revalidações documentais do DATA40C permanecem um assunto separado. Não as contabilizar como novos pares nem presumir que foram formalmente encerradas.

## 2. Hipóteses concorrentes

H1 — **Source-Driven Data Collection:** pesquisar primeiro fontes com itinerários completos ou redes/corredores de alto rendimento e extrair os pares relevantes que já estejam semanticamente sustentados. Isso pode reduzir consultas individuais e esforço humano por admissão.

H2 — **Reaproveitamento dos candidatos:** a coleta existente pode ser suficiente, e melhorar a confirmação dos 30 candidatos pendentes pode produzir maior ganho com menos trabalho.

H3 — **Pesquisa orientada à decisão:** uma pesquisa pontual de lacunas importantes pode gerar mais valor para a viagem do que aumentar a cobertura geral, mesmo se produzir menos pares.

H0 — Nenhuma dessas estratégias produz ganhos materiais sob as restrições atuais de evidência e acesso; o gargalo pode ser documental e não tecnológico. Uma solução híbrida só deve ser recomendada se houver benefício demonstrável. Não usar a existência de um feed, API ou PDF como prova de aumento de cobertura.

## 3. Inspeção obrigatória do projeto

Inspecione o HEAD de referência do #315, a proposta anterior no commit `45db0f9a2ae3e314f076b1eeee28498d94a34985` do #316 e os resultados históricos pertinentes.

Use principalmente:
- `docs/audits/DATA37_BATCH_RESEARCH.md`, `DATA39A_DOCUMENTARY_RECOVERY.md`, `DATA39B_LAST_MILE_RESEARCH.md`, `DATA40A_CATALOG_COVERAGE.md`, `DATA40B_REGIONAL_RESEARCH.md`, `DATA40C_REVIEW.md`, `DATA41A_RESEARCH.md` e seus manifestos JSON.
- `docs/audits/data41a_candidates_2026_12.json`, `tools/data41a_research.py`, `tools/data41a_review.py`, `tools/data40c_replay_sources.py`, `tools/data40c_low_coverage_scan.py`, `tools/data37_gtfs_candidates.py`, `tools/data37_crossfeed_candidates.py`.
- `tools/audit_data40a_catalog.py`, `rec06_base_research_model.py`, `base_recommendation_model.py`, `tools/audit_rec11_evidence.py` e os testes DATA37/39/40/41 e REC06/10/11.

Identifique quais fontes já foram exploradas, o que os coletores e validadores realmente fazem, os bloqueios por tipo de evidência e o histórico de admissões. Calcule conversão por fonte ou método somente quando numerador, denominador e atribuição forem verificáveis; fontes compartilhadas podem contribuir para o mesmo par. Não invente histórico de horas ou produtividade. Identifique duplicações ou relatórios que não agregam valor, mas não proponha refatoração como condição para pesquisar.

## 4. Pesquisa orientada por fontes reais

Pesquise na internet fontes efetivamente relevantes à geografia e às lacunas do catálogo. Considere tabelas oficiais ferroviárias/rodoviárias, corredores regionais, PDFs de horários, APIs públicas de planejamento, datasets de operadores, agregadores com itinerários completos e ferramentas existentes. Verifique acesso permitido, calendário/edição, granularidade, cobertura, condições de uso, estabilidade, formato e adequação aos contratos de evidência.

Pontos de partida — pistas, não fontes aprovadas nem necessariamente inéditas:
- DB Regio / Rheintalbahn: https://regional.bahn.de/regionen/baden-wuerttemberg/ueb/partner/rheintalbahn
- DB Kursbuch: https://www.bahn.de/service/fahrplaene/kubu-updates
- CFL Fiches horaires: https://www.cfl.lu/fr-fr/timetable/sheets
- SNCF TER Grand Est: https://www.ter.sncf.com/grand-est/se-deplacer/infos-trafic/travaux
- Horários suíços: https://www.fahrplanfelder.ch/en/
- Open Journey Planner: https://data.opentransportdata.swiss/en/dataset/ojp2-0

Não restrinja a pesquisa aos 30 candidatos nem expanda indiscriminadamente. Use a medição existente para identificar lacunas reais, destinos da cesta prioritária, bases competitivas ou insuficientemente comparadas, trajetos plausíveis de fim de semana e fontes com múltiplas oportunidades relevantes. Inclua a possibilidade de investigar lacunas em bases menos cobertas para evitar viés a favor das bases já bem pesquisadas. Não criar novo ranking, pontuação ou algoritmo de recomendação. Explique quais pares priorizou e por quê; não descartar uma base apenas pela falta de dados.

Para cada fonte realmente consultada, informe URL específica, data/edição, conteúdo observado, acesso, limitações, se já foi usada, quais pares dirigidos faltantes ela pode sustentar e qual contrato REC06/10/11 seria aplicável. Distinga fonte apenas descoberta, inspecionada e capaz de sustentar uma proposta verificável.

Uma tabela com N estações não significa N×(N−1) admissões: confirme o sentido, serviço, sequência, horários, calendário, embarque/desembarque, identidade de estações e conexões pertinentes. Não multiplicar combinações nem inverter o sentido sem evidência. Não transformar tempos de serviço isolados em mínimos publicados. Se a evidência exigir confirmação complementar, mantenha o par pendente.

## 5. Comparação crítica das estratégias

Compare pesquisa individual, lote dos 30 candidatos GTFS existentes, coleta orientada por fontes, pesquisa orientada às lacunas decisivas e estratégia híbrida. Para cada uma, estime com premissas explícitas: potencial de admissões, esforço humano, desenvolvimento necessário, manutenção, risco de falsos positivos, dependência externa, escalabilidade e impacto na decisão da viagem.

Não invente estimativas numéricas se os dados forem insuficientes. Mostre o que já pode ser feito com scripts e ferramentas disponíveis, inclusive open source, mas não sugira instalação ou integração antes de demonstrar necessidade. Questione se estamos acumulando scripts, manifestos e mecanismos de validação em proporção maior do que o valor entregue.

## 6. Menor experimento possível, sem implementação

Proponha e, se viável na sessão de investigação, realize uma demonstração documental limitada. Orçamento inicial proposto para o experimento posterior: **até 120 minutos de esforço humano ativo**, não uma promessa de duração da IA nem autorização de trabalho assíncrono. Sugestão de distribuição:
- 15 min: selecionar lacunas relevantes a partir da medição existente.
- 30 min: inspecionar até três fontes promissoras e escolher a de maior rendimento demonstrável.
- 60 min: extrair e revisar pares reais faltantes com evidência completa, incluindo confirmações exigidas pelo contrato.
- 15 min: consolidar rendimento, limitações e recomendação.

Não gastar todo o orçamento inventariando fontes. Se nenhuma das três fontes entregar evidências aproveitáveis na inspeção inicial, registrar o bloqueio, testar a alternativa mais simples dentro do orçamento e encerrar. Não insistir em fonte bloqueada, não contornar CAPTCHA/403, não repetir consultas sem justificativa.

O entregável é uma tabela de propostas de admissão verificáveis, não um novo coletor: base/destino dirigidos, lacuna atual, URL e página/linha/serviço, edição e data, estações, partida/chegada, duração e tipo de evidência, conexões/permissões relevantes, confirmação complementar e ressalvas. Classifique cada par como elegível para proposta, pendente ou rejeitado, com justificativa. A tabela deve ser suficiente para outra pessoa reproduzir a análise.

Preferir zero código permanente, zero dependências e reuso de mecanismos existentes. Nenhuma alteração de catálogo, regras, motor, workflows ou snapshots nesta revisão. Se a investigação não puder ser concluída no acesso ou tempo disponível, entregue os resultados verificáveis parciais e diga o que falta; não alegue conclusão futura.

## 7. Métricas, rendimento e critérios de parada

- Principal: pares distintos novos efetivamente utilizáveis por hora de trabalho humano ativo e por fonte consultada. Nesta fase sem alteração de catálogo, contabilizar **propostas elegíveis verificadas**, separadamente das admissões efetivas (que permanecem zero no experimento documental). Ganho efetivo só após aprovação, incorporação e projeção real/CI.
- Secundárias: consultas únicas e tentativas por proposta elegível; tempo humano de pesquisa/revisão; tempo de máquina separado; novos pares da cesta dos 11; lacunas decisivas resolvidas; distribuição por base; bloqueios; custo de implementação e manutenção.
- Denominador explícito: fontes realmente inspecionadas, pares faltantes distintos avaliados e tempo medido. Não contar duplicatas, pares existentes, possibilidades matemáticas, apenas documentados ou confirmações de dados antigos como novos utilizáveis. Não atribuir duas vezes um par a fontes diferentes.
- Reportar rendimento potencial (hipótese), propostas comprovadas (evidência observada) e ganho confirmado (projeção após admissão) como métricas diferentes. Não inventar baseline histórica; se não houver comparável, proponha pequena comparação prospectiva com mesma duração, critérios e dificuldade de lacunas.
- Sinal mínimo para considerar uma fonte de alto rendimento: demonstrar mais de um par faltante elegível com a mesma fonte/corredor, sem perda de qualidade, e verificar custo por par. Isso não prova escalabilidade. Se houver menos pares, mas alto valor decisório, justificar separadamente.
- Não impor +10 admissões nem 50% uniforme como condição para validar a hipótese. Sugira um limiar de ganho e de produtividade fundamentado no experimento; explicite critérios go/no-go antes de recomendar código. Resultado negativo é válido.
- Só propor automação se uma atividade repetitiva comprovadamente produtiva estiver consumindo esforço relevante, puder ser automatizada com baixo risco e tiver benefício superior ao custo de desenvolver/manter. Caso contrário, recomendar pesquisa documental ou outra fonte, sem novo código.

## 8. Contratos e limites inegociáveis

Preservar REC06/REC10/REC11. Não alterar critérios, confundir mínimo de rota, mínimo de dia, opção integral ou serviço datado; não atribuir independência a fontes com feed compartilhado. Não somar mínimos de trechos; não inferir equivalência de estações por nomes; não reduzir destinos de última milha a estações próximas. Capturas antigas não confirmam data atual. Ausência de evidência não é ausência de serviço. Não inferir operação efetiva, retorno, frequência, preço, garantia de conexão ou validade em setembro de 2027 sem evidência específica.

Sem OTP, bancos, microsserviços, novos frameworks, dependências, reescrita de coletores ou arquitetura genérica. Não modificar UI, orçamento, recomendação, catálogo ou critérios de qualificação. Qualquer futura admissão requer review, preservação de históricos, delta exato de pares e CI; não afrouxar asserts.

## 9. Entrega da segunda opinião

Apresente:
1. Diagnóstico fundamentado no código, manifestos e logs, com referências a caminhos/funções e execuções.
2. Fontes concretas efetivamente inspecionadas, respectivas URLs e exemplos de pares ainda faltantes; separe descobertas teóricas de evidências verificadas.
3. Oportunidades de reaproveitamento, fontes de melhor rendimento e lacunas de maior valor para a viagem.
4. Comparação crítica de todas as estratégias, inclusive a original, com limitações e estimativas justificadas.
5. Demonstração documental possível nesta sessão e proposta do menor experimento restante, com orçamento e critérios de parada.
6. Métricas com denominadores claros, evidências, riscos de falsos positivos, viés de seleção e de overengineering.
7. Parecer explícito: **seguir source-driven, seguir com estratégia alternativa/híbrida ou não investir em automação**. Diga qual é a próxima ação concreta de maior retorno e que evidência poderia mudar sua conclusão.

Não implemente nem modifique arquivos, dados ou PRs. O usuário decidirá após comparar esta segunda opinião.
