# FIN20 — Suficiência do custo dos passeios e decisão econômica de base

**Prompt de implementação — trabalho a executar.** Consolidar as referências dos outros lotes em uma comparação útil de estadia + turismo, reutilizando a autoridade financeira existente. Não construir motor, ranking, interface paralela nem plano oficial novo.

## Escopo comum de pesquisa (aprovado em 17/12/2026)

- 15 bases de avaliação: Colmar, Sélestat, Strasbourg, Mulhouse, Metz, Saverne, Saint-Louis, Benfeld, Brumath, Rouffach, Barr, Châtenois, Haguenau, Thionville e Belfort.
- IDs: `colmar selestat strasbourg mulhouse metz saverne saint_louis benfeld brumath rouffach barr chatenois haguenau thionville belfort`.
- Cesta pública comum: `amsterdam basel belfort colmar freiburg haut_koenigsbourg interlaken lauterbrunnen obernai paris riquewihr strasbourg vianden`. Resolver aliases por `destination_identity`; Paris é obrigatório para a comparação, com referência preferencial de até 180 min por sentido, sem mudar a política REC10 ou vetar automaticamente lacunas.
- 195 células (15 × 13), 3 locais (Colmar, Strasbourg e Belfort), 192 relações não locais/384 direções. A cobertura bilateral é medida na relação não local; se a população mudar, congelar e explicar novo denominador, nunca comparar percentuais incompatíveis. Recorte sintético, não lista de desejos privada nem roteiro oficial.
- Baseline indicativo reproduzido em main `2f1986cbc68fd1ece23c0d0ad94beba923c5ed91` usando `evaluation_catalog`, `evaluation_projection_options`, `ux132_research_coverage_model` e REC08/LOG01D: 134/192 (69,8%) relações bilaterais utilizáveis de logística; 17/192 (8,9%) com referência indicativa de tarifa em ambos os sentidos. Reproduzir na main atual antes de qualquer coleta e reconciliar diferenças; esses números não são operação/checkout 2027.
- Candidatas menores integram a mesma pesquisa; não equiparar capacidade de avaliação a capacidade de adoção. Não promover automaticamente para TripPlan, excluir por dado ausente ou mudar ranking/pesos. Novas cidades fora da lista somente como fila exploratória justificada por evidência econômica e conectividade, sem alterar o denominador principal.

| Base | Bilateral logística / não locais | Bilateral preços / não locais |
|---|---:|---:|
| Colmar | 8/12 | 3/12 |
| Sélestat | 13/13 | 0/13 |
| Strasbourg | 12/12 | 5/12 |
| Mulhouse | 13/13 | 5/13 |
| Metz | 9/13 | 3/13 |
| Saverne | 13/13 | 0/13 |
| Saint-Louis | 10/13 | 0/13 |
| Benfeld | 8/13 | 0/13 |
| Brumath | 7/13 | 0/13 |
| Rouffach | 9/13 | 0/13 |
| Barr | 7/13 | 0/13 |
| Châtenois | 5/13 | 0/13 |
| Haguenau | 8/13 | 0/13 |
| Thionville | 6/13 | 0/13 |
| Belfort | 6/12 | 1/12 |
| Total | 134/192 | 17/192 |

## Dependências

- Consumir FIN18 (tarifas interurbanas e passes comparáveis), FIN19 (hospedagem integral comparável ou componente desconhecido), LOG04 (sentidos/janelas e cadeias utilizáveis). Iniciar inventário independente e pesquisa complementar antes; integrar/reexecutar após merge das entregas relevantes a partir da main atualizada. Se componente não entregue, declarar parcial, não usar branch não revisada como autoridade nem repetir pesquisa dos outros PRs.
- Partir de FIN06C2, FIN09A/B/D, FIN11A/C, FIN12A/B, REC08/09, `outing_financial_projection`, `route_budget_model`, `budget_composition_model`, `financial_dashboard_model` e `financial_comparison_model`. Reusar catálogos de atrações, ingressos, último trecho, e evidência de pernoite. Verificar #500 e fluxo de cobertura do orçamento antes de alterar apresentação.

## Etapas

1. Congelar cesta sintética comparável: casal, mesma janela de temporada (primária 49 noites, outras janelas separadas), uma visita a cada um dos 13 destinos, sem assumir que todos cabem no calendário. Distinguir caso de bate-volta, pernoite justificado e grupo de visitas compartilhado; estes últimos somente com hipótese explícita de itinerário, não contar as três estratégias simultaneamente. Incluir Paris; respeitar a preferência de poucas pernoites. Não assumir que todas as semanas são de férias.
2. Reproduzir baseline de cobertura de componentes, não só subtotal: intercity ida/volta (FIN18), última milha (ônibus/vilas/montanha), transporte urbano necessário ao passeio, taxas/acessos/ingressos selecionáveis, pernoites extras para casal quando aplicáveis, diferença de alimentação/ocasião já versus prevista para residência, e custo de passes/serviços com unidade de consumo correta. Separar custo local documentado, zero aplicável, desconhecido, contextual e hipótese. Atrações não selecionadas são alternativas, não cobrar todas.
3. Pesquisa complementar focal: preços oficiais de ingressos/teleféricos/transporte de montanha na Suíça (Interlaken, Lauterbrunnen), castelo/vilas, acesso a Vianden, cidades internacionais. Fonte e vigência, pessoa/casal, faixa/temporada, condição de desconto, moeda EUR/CHF, reservas exigidas e serviço coberto. Investigar pernoites de verdade apenas em variantes justificadas, unidade privativa para dois, total de taxas/condições. Preços de 2027 indisponíveis ficam como referência histórica/observada ou lacuna, nunca cotação garantida. FIN18 é proprietário das tarifas interurbanas; FIN20 complementa rubricas específicas de visita.
4. Reutilizar ledger atual, escopo das rubricas e reconciliador. Deslocamento compartilhado conta uma vez, passe conta uma vez, transferências já incluídas não se repetem, ingressos unitários × pessoas quando aplicável, pernoite extra não substitui automaticamente aluguel da base, alimentação só diferencial se já incluída na rotina, reserva não é despesa nova, caução fora de custo, FX explícito sem reprecificar adoções. Não misturar orçamento oficial/provisão/subtotal/envelope, não zerar lacunas, não inventar composição total ou delta entre cestas incompatíveis. A revisão italiana e as hipóteses de lua de mel permanecem fora de alteração nesta etapa.
5. Comparar as 15 bases usando exatamente mesmos destinos e consumo (com local explícito), mesma janela e moeda/unidade; mostrar subtotal comparável das rubricas comuns e cobertura integral/pendências separadamente. Distinguir custo de morar, custo de chegar ao destino, custo da visita e custo total do cenário. Para moradia pendente não apresentar ranking financeiro completo; simulações e faixa fundamentada somente conforme contrato. Mostrar alternativas de passes, pernoite/agrupamento apenas se evidência compatível, explicitar trade-offs e sensibilidade sem efetuar adoção.
6. Se for necessário ajuste de consumidor, estender a projeção/visualização existente com leitura clara de conhecido, estimado e pendente, sem tela nova. Não antecipar mudanças de produto ou adoção de candidatas; reusar avaliação sem modificar TripPlan. Verificar entrega visual se UI mudou.

## Critérios de aceite

- Matriz das 15 bases × cesta comum, com cobertura e denominadores por rubrica/ocorrência aplicável, e diagnóstico explícito do ganho real de FIN18/FIN19/LOG04. Exemplo: tarifa nos dois sentidos não prova ingressos/pernoite, documento de ingresso não é preço integral do passeio. Medir também componentes locais e agrupados sem inflar denominadores. Meta de priorização: suprir as lacunas com maior impacto na decisão e deixar desconhecidos visíveis, sem quota artificial.
- No recorte em que todos os componentes forem compatíveis, oferecer comparação fundamentada do custo de moradia + rotina + turismo. Só mostrar total comparável se escopo/valores efetivamente completos segundo contratos; de outro modo subtotal comum e lacunas. Nenhuma afirmação de economia garantida ou ranking global derivado de cobertura desigual.
- Testes de reconciliação por centavos, unidades/FX, local/não aplicável/unknown, passa regional compartilhado, passeio agrupado/individual/pernoite, rubricas sobrepostas, ida sem volta, ingresso não escolhido, alimentação duplicada, manutenção das decisões e adoções privadas; replays da projeção REC08 e ledger vigente. Conferir consistência com Orçamento e Planejamento existentes quando houver integração de produtor.
- Relatório final conciso: tabelas por base/destino/rubrica, fontes, desconhecidos, cenários comparáveis e 3–5 maiores alavancas de decisão baseadas em evidência. Identificar o que exige confirmação com datas reais de 2027, não esconder limitações para fechar entrega.
## Complemento da revisão integrada

- Derivar diagnóstico conjunto no mesmo universo de 192 relações não locais: logística bilateral, tarifa bilateral, interseção com compatibilidade demonstrada de serviço/estações/operador/condições, e viabilidade nominal no mesmo dia separadamente. Reportar numeradores, denominadores e lacunas por base/destino; não inferir interseção de percentuais marginais. Reusar REC08/LOG01D/UX132 e DATA47D quando compatível com o recorte; não criar motor ou ranking. Reproduzir baseline antes de afirmar delta.
- Usar `project_economics` e `compare_stay_scenarios` para exploração; orçamento oficial somente onde capacidades existentes permitem. Comparar economia de moradia integral na mesma janela com acréscimo de rotina e turismo em escopo comum; ponto de equilíbrio = economia de moradia menos custos adicionais comparáveis. Se componentes materiais faltarem, mostrar apenas subtotal/limiar condicional, não economia total. Não prorratear mensalidade sem contrato. Testar inversão da vantagem por transporte, incompatibilidade tarifa/serviço e ausência de componente sem zero implícito.

## Regras de execução e entrega

- Ler `AGENTS.md`, [contrato de pesquisa](../RESEARCH_CONTRACT.md), [planejamento](../PLANNING_CONTRACT.md), [logística](../LOGISTICS_CONTRACT.md) e [política habitual](../POLITICA_CONECTIVIDADE_HABITUAL.md); para valores, [contrato financeiro](../FINANCIAL_CONTRACT.md). Código e testes vigentes prevalecem. Reusar produtores/validadores/consumidores; não criar motor, armazenamento ou painel paralelo.
- Atualizar branch a partir de main; revisar alterações concorrentes (incluindo #497 e #500 se ainda abertos) sem empilhar branches. Trabalhar em lotes de tamanho razoável com progresso e revisão de evidência; reaproveitar acervo e fontes oficiais antes de gastar créditos; sem nova API paga, login, contato externo, pagamento/reserva ou dados pessoais sem autorização. Respeitar termos/licenças e rate limits, não tentar contornar bloqueios.
- Registrar fonte/URL exata, consulta, validade, escopo, unidade, identidade, moeda, método e limitações; preservar registros e hashes disponíveis antes de admitir. Ausência/bloqueio/incompatibilidade não é zero, inexistência, tarifa alta ou evidência utilizável. Não fabricar amostras para obter cobertura.
- Separar catálogo público de estado/plano/cotações privados; não ler ou publicar dados privados nem alterar roteiro ativo, adoções, ranking, orçamento salvo ou hipóteses do mantenedor. Dados de referência sustentam simulações; não implicam adoção, disponibilidade ou contratação.
- Medir baseline/delta por base e destino no mesmo universo, candidatos/admitidos/rejeitados, lacunas e materialidade. Meta é orientativa; se não atingir, explicar bloqueios, próxima evidência e suficiência real por cidade; não rebaixar gates. Relatório compacto e reproduzível, não inventário permanente duplicado.
- Testar contratos relevantes, regressão de seleção/paridade dos dados anteriores, casos negativos e reconciliação do consumidor real (fixtures sintéticas); executar validação/CI padrão e QA visual apenas se mudar apresentação. Review formal de código e dados/fontes no HEAD final, corrigir e revalidar. Não mergear sem autorização do mantenedor. No fechamento, consolidar decisões duráveis nos contratos existentes e tratar este prompt como especificação histórica, seguindo a política DOC02.
