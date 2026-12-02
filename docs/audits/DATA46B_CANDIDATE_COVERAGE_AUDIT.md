# DATA46B — Auditoria de viés de cobertura das cidades-base

## Objetivo

Mulhouse, Colmar, Freiburg e Belfort são preferências de pesquisa anteriores, não finalistas demonstradas. Uma candidata com menos evidência não deve perder por isso. Auditar o catálogo inteiro (34 cidades na baseline DATA46A), preservando a cesta histórica de 11 destinos e a política REC02/REC07/REC10. A cobertura DATA46A é 301/374; nenhum ganho deve ser atribuído a esta auditoria.

## Execução

```bash
python -m tools.audit_data40a_catalog --candidate-audit --audit-must-visit paris --prefer-base mulhouse --prefer-base colmar --prefer-base freiburg --prefer-base belfort
```

Paris é imperdível nesta análise explícita. Os demais destinos da cesta recebem o peso padrão de interessado; não é leitura da wishlist ativa nem alteração do plano. Sem parâmetros de preferência, todas as cidades continuam avaliadas da mesma forma. O relatório DATA40A mantém o formato e o escopo padrão; DATA46B gera separadamente `data46b-candidate-audit.json`. Executar `--research-opportunities` (DATA45B) separadamente: a fila seletiva não deve substituir a triagem uniforme.

## Triagem mínima uniforme (revisão)

Antes de selecionar finalistas, exigir a mesma base documental para todas as cidades, inclusive as favoritas. A cesta de triagem tem seis destinos escolhidos pela diversidade geográfica e pelos interesses da viagem, não pela facilidade de coletar dados: Paris (imperdível), Strasbourg (Alsácia), Basel (Suíça e conexões), Freiburg (Alemanha), Interlaken (Alpes) e Vianden (Luxemburgo e última milha). Outros imperdíveis explicitamente fornecidos são adicionados à cesta, sem alterar o universo histórico de 11 destinos. Na baseline de 34 cidades isso representa 204 pares essenciais. Os cinco destinos restantes continuam integralmente no relatório original.

Para cada candidata, exigir também: pelo menos uma referência individual acionável de preço de hospedagem (REC06 com prazo mínimo compatível, oferta histórica individual com dois adultos e estadia curta documentados, ou observação estruturada da janela); referência de custo diário específica da cidade (restaurante para duas pessoas, não cesta genérica); referência plausível de trabalho remoto (internet anunciada como incluída em imóvel com prazo compatível, observação estruturada com internet e espaço verificados, ou coworking com horário documentado e sem incompatibilidade noturna explícita). Catálogos genéricos, internet excluída ou desconhecida e coworking sem horário ou incompatível permanecem contexto, não completam o requisito. Nenhuma dessas referências garante adequação de dois postos de trabalho, disponibilidade ou preço de 2027. Não comparar preços heterogêneos como equivalentes; investigar hospedagem mobiliada para duas pessoas, período de 56–60 noites, taxas, disponibilidade, internet e espaço para ambos antes de uma decisão.

O campo minimum_screening identifica os mesmos requisitos e tarefas pendentes por cidade, sem favorecer as quatro preferidas. Se faltar qualquer requisito, o sinal editorial fica indeterminado; as evidências e a qualificação logística REC10 permanecem visíveis separadamente em observed_logistics_signal. O sinal de desvantagem logística conhecida não desaparece, mas tampouco elimina automaticamente uma candidata. O resumo contém todos os pares essenciais faltantes, com motivo REC10 (inclusive disputed/inconclusive) e indicação de imperdível, e tarefas de custo/hospedagem/trabalho remoto. A fase global permanece uniform_baseline_research, com selective_deepening_allowed=false e lista de alternativas vazia, enquanto qualquer candidata estiver pendente. Sinais individuais são diagnósticos, não uma autorização para aprofundamento seletivo. Não há promessa de pesquisa realizada ou dado novo: a próxima rodada deve executar as tarefas faltantes. A triagem documental concluída habilita comparação aprofundada, não confirma viabilidade operacional, econômica ou de estadia.

## Critérios

- REC10 permanece a classificação oficial de investigação logística. O sinal editorial DATA46B não cria ranking nem recomenda a cidade para hospedagem.
- Comparações de REC02/REC07 são exibidas por par, com IDs comuns, omitidos, imperdíveis omitidos e diferença de mínimos no mesmo subconjunto. Uma vitória em poucos trajetos não é evidência de superioridade geral.
- Contar destinos próximos e longos já avaliados. Com M lacunas, o limite superior de próximos é próximos conhecidos + M; o limite inferior de longos é longos conhecidos. Esses limites são aritmética de contagem, não horários imputados. Uma maioria conhecida de trajetos longos pode evidenciar desvantagem logística mesmo se todas as lacunas forem curtas. Não exclui a cidade nem prova desvantagem econômica.
- Sinais editoriais: logística competitiva (REC10 recommended); potencialmente competitiva (REC10 promising, desde que a triagem documental mínima esteja completa); desvantagem logística documentada (maioria longa em todo o escopo); indeterminada (triagem mínima pendente ou evidência insuficiente/mista). Cidades sem nenhum dado permanecem indeterminadas e podem entrar no grupo de lacunas capazes de mudar a qualificação.
- Preferências anteriores são apenas metadados. Não mudam qualificação, limites, comparações ou grupos de pesquisa. Nenhuma cidade é excluída.
- REC08 é chamado por cidade com a mesma cesta, período e fontes carregadas uma vez. Registrar componentes ausentes, referências de moradia, observações da janela e coworking. Não comparar subtotais diferentes, somar estimativas nem inventar aluguel, tarifas, internet ou custos. REC09 continua sendo a comparação aprofundada de duas a cinco candidatas escolhidas; não reimplementar sua lógica nem extrapolar para 34 cidades.
- O corredor e país vêm do perfil existente; não são provas de conexão internacional, infraestrutura de internet ou facilidade de retorno.

## Entrega para DATA46C

Primeiro executar a fila uniforme de minimum_screening.research_tasks; nenhum aprofundamento seletivo substitui essa etapa. O relatório lista todas as lacunas por candidata e grupos não ordenados: lacunas capazes de mudar a qualificação, imperdíveis pendentes, outras lacunas, custo/estadia pendentes. Somente depois da triagem documental de todas as cidades, inclui alternativas com sinal logístico positivo fora das preferências anteriores. O grupo de pesquisa não exclui casos indeterminados; todas as cidades continuam disponíveis para investigação. Examinar os motivos, pares comparáveis e custo/estadia antes de escolher as próximas pesquisas. Não confundir cobertura com vantagem.

## Validação e limites

Testes sintéticos de viés (candidata pouco pesquisada, candidata sem dados, desvantagem robusta, comparabilidade condicional), invariância a preferências, validação de escopo, saída CLI e integração com catálogo real/REC06/REC08. A CI deverá publicar DATA46B_SUMMARY e DATA46B_BASE para uma revisão de resultados.

Não há alteração de dados de transporte, contratos, dependências, UI, orçamento ou plano oficial. Não se conclui que não existe candidata melhor: lacunas, retorno, frequência, hospedagem equivalente e trabalho remoto ainda precisam de pesquisa, e cidades fora do catálogo/escopo histórico não são cobertas.

## Revisão do HEAD 2aecf7c

Corrigidos falsos positivos de referência de moradia/trabalho remoto, separação entre fase uniforme e aprofundamento seletivo, preservação do motivo das lacunas na fila e separação da CLI DATA45B. Os testes cobrem catálogos genéricos, internet excluída, coworking incompatível ou sem horário, invariância de preferências e bloqueio global. A CI final ainda precisa ser executada/conferida. Nenhum dado novo admitido.
