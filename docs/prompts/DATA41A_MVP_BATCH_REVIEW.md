# DATA41A-MVP — prova de produtividade da coleta, antes de investir em arquitetura

**Status: proposta para revisão independente. Não implementar, não fazer merge, nem admitir dados antes da avaliação.**

## Prompt para a segunda opinião

Atue como Staff Software Engineer com experiência em Python, qualidade de dados, GTFS, transporte multimodal e experimentação pragmática. Faça uma revisão crítica desta proposta no repositório `clevertondecker/europe-trip`. Não assuma que a solução é correta nem que a automação produzirá o ganho desejado. Inspecione o código e os dados reais; proponha uma abordagem menor ou rejeite o MVP caso haja evidências de que ele não resolverá o gargalo. **Nesta etapa, apenas revise; não escreva código nem modifique dados.**

### 1. Contexto e baseline verificável

- PR #315 (DATA41A), HEAD `d481350e07819f4b1c90fe36d9f09998504c92c7`, branch `data41a-low-coverage-research`. [CI 46678935022](https://github.com/clevertondecker/europe-trip/actions/runs/46678935022): 1.725 testes, 3 ignorados, zero falhas.
- Catálogo: 34 cidades-base × 59 destinos = 2.006 pares dirigidos. Main antes do DATA41A: 832 utilizáveis, 863 documentados. HEAD do PR: 836 utilizáveis (41,67%), 867 documentados. Não confundir dados documentados com utilizáveis.
- Meta do DATA41A: 30/59 utilizáveis em cada uma das quatro bases. Lörrach 10, Baden-Baden 12, Esch-sur-Alzette 14, Saarbrücken 15; faltam 69 pares para a meta.
- [Coleta 46665255556](https://github.com/clevertondecker/europe-trip/actions/runs/46665255556): seis redes, duas datas (02 e 05/12/2026), 93 amostras, 33 pares distintos. Três desses pares foram admitidos; a quarta admissão (Esch–Trier) veio de pesquisa complementar. Restam **30 pares**, sendo 11 Baden-Baden, 10 Saarbrücken, 9 Lörrach, zero Esch. Quatro têm candidatos diretos: Baden-Baden–Mulhouse, –Colônia, –Kehl e Saarbrücken–Stuttgart.
- O ritmo manual tem sido baixo. O gargalo pode ser a falta de evidências externas equivalentes, e não a geração de candidatos. Não presumir que uma nova arquitetura resolva indisponibilidade de dados.
- A meta da viagem é escolher cidade-base com informações confiáveis; não construir uma plataforma genérica de roteamento.

### 2. Inspeção obrigatória antes de recomendar implementação

Leia no HEAD de referência:

- `docs/audits/DATA41A_RESEARCH.md` e `docs/audits/data41a_candidates_2026_12.json`;
- `tools/data41a_review.py`, `tools/data41a_research.py`, `tools/data40c_replay_sources.py`, `tools/data40c_low_coverage_scan.py`;
- `tools/data37_gtfs_candidates.py` e `tools/data37_crossfeed_candidates.py`;
- `tools/audit_data40a_catalog.py`, `rec06_base_research_model.py`, `base_recommendation_model.py`, `tools/audit_rec11_evidence.py`;
- testes DATA37, DATA40C e DATA41A, especialmente `tests/test_data41a_admissions.py` e `tests/test_data40c_replay_sources.py`.

Verifique os contratos REC06/REC10/REC11, as dependências de snapshots históricos e os resultados dos jobs. Determine quais verificações já são feitas na extração e quais são efetivamente adicionais. Não duplicar trabalho por conveniência.

### 3. Hipótese experimental

O processamento em lote dos 30 candidatos remanescentes, com reaproveitamento dos coletores e da reprodução de fontes, pode aumentar a taxa de admissão útil e reduzir intervenções manuais sem relaxar os critérios existentes.

Hipótese nula: a limitação principal é documental (fontes inacessíveis, identidade de estações, calendário, confirmação cruzada), de modo que automatizar a classificação apenas produz mais relatórios e não mais cobertura. O MVP deve permitir rejeitar a hipótese de ganho, não apenas demonstrar que um script roda.

### 4. Experimento mínimo proposto — sujeito à sua crítica

1. Fixar o manifesto e o universo de 30 pares dirigidos faltantes. Deduplicar os 93 registros por par, mantendo amostras alternativas e origem; excluir admissões existentes pela projeção real, não apenas por chave do overlay.
2. Reutilizar a coleta e os validadores atuais. Verificar registros brutos de serviço, calendário/exceções, sequência de paradas, permissões de embarque/desembarque, horários e fusos, IDs de estações, transferências explícitas e cálculo da duração. Reusar hashes e artefatos existentes quando suficientes; download de cada feed apenas quando necessário. Mudança de digest é nova observação, não replay idêntico.
3. Priorizar os quatro diretos e, depois, trajetos com conexões integralmente documentadas e menor ambiguidade. Priorizar cesta de 11 dentro das classes quando aplicável; não escolher somente pares fáceis e esconder a distribuição dos demais.
4. Buscar evidências complementares agrupadas por operador, com concorrência limitada (por exemplo, até 4 workers, sujeito aos limites da fonte), timeouts, tentativas limitadas, cache por URL/data e registro de bloqueios. Não contornar HTTP 403, CAPTCHA ou restrições de acesso. Se não houver fonte disponível, registrar pendência e avançar.
5. Classificar cada par com justificativa e evidências: `eligible` (proposta que atende integralmente ao contrato), `needs_crosscheck`, `endpoint_mismatch`, `connection_unresolved`, `source_unavailable`, `rejected`, `already_covered`. Permitir mais de um motivo; indicar status principal determinístico. Um candidato não é uma admissão. Indisponibilidade de fonte não é ausência de serviço.
6. Produzir um único relatório JSON/artefato, com identificadores de execução, fontes, datas, hashes, amostras e razões de bloqueio. Propor somente registros compatíveis com o esquema REC06 existente. Não escrever automaticamente no catálogo. Após review humano, incorporar um lote e executar a projeção real e CI integral.
7. Medir tempo de coleta, tempo de revisão humana, consultas únicas, tentativas, distribuição de bloqueios e número de pares novos efetivamente utilizáveis. Medir trabalho manual por par admitido; se não houver medição histórica comparável, declarar a limitação e estabelecer uma baseline prospectiva comparável (mesmo universo, mesmos critérios, sem repetir consultas desnecessárias).

Possível interface, apenas se realmente necessária:
```bash
python -m tools.data41a_review --kind batch --limit 30 --workers 4 --output review
```
Não é um comando existente. Preferir uma pequena extensão de `data41a_review.py` ou execução dos scripts atuais se isso bastar; não impor novas classes, módulos ou serviços. Se a prova puder ser feita sem novo código permanente, prefira isso. Esch-sur-Alzette não possui candidatos neste lote e deve ser tratado em pesquisa separada, não como sucesso do MVP.

### 5. Restrições de qualidade e escopo

- Não mudar critérios REC06/REC10/REC11 para aumentar cobertura. Se o contrato exigir confirmação exata de serviço direto, mesmo calendário, estações, horários e número de serviço, preservar isso. Não tratar GTFS isolado como mínimo publicado, nem mínimos de rota como confirmação de um serviço.
- Não atribuir independência a fontes que compartilham dados de operador. Capturas antigas, datas divergentes ou amostras incompatíveis não confirmam uma data específica. Diferenciar referência histórica, opção integral e serviço datado conforme contratos já existentes.
- Não somar mínimos de trechos nem presumir conexão por nome da cidade. Não substituir o destino por estação periférica sem evidência do percurso restante. Não inventar horários, frequência, preço, retorno, operação ou validade em 2027.
- Não adicionar OTP, bancos, microsserviços, frameworks, dependências ou abstrações genéricas. Não reescrever coletores, motor de recomendação, UI ou orçamento. Nenhum refactor abrangente.
- Não incluir os 36 rechecks documentais pendentes do DATA40C neste indicador de sucesso; continuar rastreando-os separadamente.
- Testes direcionados durante o experimento, CI completa antes de qualquer merge. Preservar baseline byte a byte, delta exato de conjuntos, pares antigos, campos de hospedagem/urbano e snapshots. Não afrouxar asserts para passar CI.

### 6. Critérios de decisão (proposta, não promessa)

- Objetivo experimental: +10 pares efetivamente utilizáveis, com pelo menos 8 como sinal mínimo de valor; denominador fixo 30, ganho incremental sobre 836, confirmado pelo motor e pela CI. Não contar candidatos, duplicatas, pares apenas documentados ou admissões de outras pesquisas.
- 0–3 admissões: não expandir infraestrutura; priorizar fontes alternativas e examinar causas. 4–7: investigar gargalo específico antes de investir. 8–14: considerar extensão incremental **somente se o esforço por par diminuir de forma demonstrável**. 15+: considerar aplicar a outros grupos, condicionada a confiabilidade e custo. Não inferir generalização a partir de um único operador ou a partir de casos fáceis.
- Proponha um limite de esforço concreto (tempo, linhas de código e consultas) antes de iniciar. Sugestão para discussão: uma sessão de trabalho delimitada e nenhuma nova dependência; se o experimento ultrapassar o limite, registrar o resultado parcial e decidir, sem ampliar escopo automaticamente.
- Se não houver evidência suficiente para 8 admissões, isso é um resultado válido do experimento. Não perseguir a meta alterando as regras.
- Comparar conversão (admissões/30), cobertura antes/depois, trabalho humano por admissão, tempo total e causas das pendências. Identificar viés de seleção e custo de manter qualquer código novo.

### 7. O que espero da segunda opinião

Responda com análise fundamentada no código, manifesto e logs, citando caminhos/funções e trechos pertinentes:

1. O problema e o gargalo estão corretamente identificados? O que já é automatizado e o que realmente falta? Há alguma premissa falsa?
2. Quantos dos 30 pares parecem **potencialmente** admitíveis sob os contratos atuais? Separe diretos e conexões; não afirme confirmação sem observar a fonte. Identifique os bloqueios reais e se automatizar teria efeito.
3. O piloto é viável, pequeno e capaz de testar a hipótese? O comando proposto é necessário ou bastaria reusar os scripts existentes? Estime esforço com premissas explícitas, não invente resultado.
4. Que riscos de overengineering, duplicação, falsos positivos, divergência de fontes e enviesamento de produtividade existem? Proponha correções.
5. Os critérios de sucesso e o limite de esforço são bons? Como medir ganho comparável sem fabricar uma baseline manual?
6. Existe uma alternativa ainda mais simples (por exemplo, validar os quatro diretos primeiro, aproveitar tabelas de operadores ou mudar a fonte)? Compare custo/benefício.
7. Dê um parecer explícito: **seguir como está, seguir com ajustes ou não implementar**. Justifique e proponha o menor próximo passo concreto, com arquivos a alterar e critérios de parada, se houver.

Não implemente neste review. O usuário decidirá após comparar a segunda opinião.
