# FIN18 — Tarifas interurbanas comparáveis das 15 bases

**Prompt de implementação — trabalho a executar.** Atue como engenheiro de dados e pesquisador de transporte europeu. O objetivo é tornar comparáveis os custos de deslocamento do casal, em vez de produzir mais uma matriz de tempos sem preço.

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

## Implementação e estratégia

1. Reproduzir o baseline com `tools/log01d_fare_audit.py`, REC08 (`project_economics`) e `log01d_fare_planning_model.project_fare_planning` na cesta acima. Reusar o caminho explícito de avaliação BASE04D/E. Inventariar acervo DATA26B1, referências direcionais, tarifas e passes regionais já admitidos; diferenciar termos não refletidos no consumidor de falta real de pesquisa. Verificar especialmente tarifas das candidatas já pesquisadas em BASE04C, sem promoção automática.
2. Criar fila por base × destino × sentido faltante, priorizando Paris, destinos próximos (<=60/90/120 min), viagens de alto custo e cidades menores economicamente promissoras. Pesquisar em lotes por corredor/operador: SNCF/TER Fluo e tarifas regionais, DB, CFL, SNCB, SBB e transportes locais pertinentes. Utilizar sites/fontes oficiais primeiro, depois fontes secundárias rastreáveis para contexto.
3. Capturar tarifa concreta ou tabela regular aplicável, operador, origem/destino/estações, direção, data da amostra e vigência, classe (segunda por padrão), passageiro/casal, moeda EUR/CHF, condições, trocas, compra antecipada vs flexível, canal, desconto e eventuais adicionais. Se setembro–novembro/2027 não estiver comercializado, usar janela futura disponível ou tarifa regular com evidência, rotulada como referência, nunca cotação garantida 2027. Não inverter preço de ida, multiplicar "a partir de" como integral ou somar preços promocionais incompatíveis.
4. Pesquisar passes (regionais, casal/grupo, fim de semana, transfronteiriços) como opções alternativas, registrando preço de aquisição, validade, viajantes, restrições, elegibilidade e deslocamentos elegíveis. Explicitar o ponto de equilíbrio e distinguir tarifa regular, tarifa com passe já adquirido e custo amortizado no cenário; não cobrar o passe a cada trecho nem combinar descontos não cumulativos. Feeder interurbano necessário pode ser incluído se comprovado; acesso urbano/atrações ficam FIN20. Rotas sem logística utilizável vão para LOG04 com contexto, sem inventar tarifa de rota.
5. Alimentar os produtores existentes de tarifas e/ou catálogo público de evidência usando validação oficial; preservar observações anteriores e não duplicar bancos. Consumir de modo comparável em REC08/LOG01D e na avaliação das 15 bases sem habilitar adoção. Quando houver integração material, provar que a nova fonte alcança a projeção de custo existente sem novo cálculo no consumidor. Não alterar fluxo UX ou assumir que tipo promocional equivale a orçamento provável.

## Critérios de aceite
- Meta **>=90% (173/192)** de relações não locais com referência utilizável em ambos os sentidos; acompanhar separadamente só um sentido, ausência, preço regular, referência indicativa e cotação integral exata (não exigir data 2027 impossível). Não bloquear entrega técnica por mercado fechado; apresentar lacunas por motivo e solicitar decisão se meta não atingida.
- Mesma cesta para todas as 15 bases, atenção explícita a Benfeld, Brumath, Rouffach, Barr, Châtenois, Haguenau, Thionville e Belfort. Comparar preço para dois adultos no mesmo escopo, por direção e passeio; custo ausente permanece nulo.
- Testes de sentido, moeda/unidade, classe, vigência, passe compartilhado, tarifa sem elegibilidade, exclusão de local, deduplicação, candidatos e paridade 34 bases fora do novo escopo onde não houve evidência nova. Validar comparação de cesta comum e limites sem dupla contagem.
- Relatório final: cobertura por base, por destino e sentido, preços de referência/condições, passagens onde passe muda a decisão e fila de lacunas; listar observações que de fato alimentam o consumidor.
- Não implementar planejamento de janelas ou viabilidade (LOG04), hospedagem (FIN19), nem composição total de passeios (FIN20). FIN18 pode iniciar agora e entregar referências para FIN20; LOG04 executa em paralelo com coordenação de corredores.
## Complemento da revisão integrada

- No handoff para LOG04/FIN20, preservar referência original, sentido, estações, operador, serviço ou conjunto de serviços cobertos, classe, validade e elegibilidade. Distinguir tarifa documental bilateral de tarifa compatível com a opção logística selecionada; incompatibilidade ou elegibilidade não demonstrada permanece pendente. Reusar `directed_fare_references`, `regular_direction_references` e `common_fare_scope`; este último não certifica compatibilidade de serviço. Testar tarifa bilateral de operador/estação incompatível e tarifa condicional sem elegibilidade.

## Regras de execução e entrega

- Ler `AGENTS.md`, [contrato de pesquisa](../RESEARCH_CONTRACT.md), [planejamento](../PLANNING_CONTRACT.md), [logística](../LOGISTICS_CONTRACT.md) e [política habitual](../POLITICA_CONECTIVIDADE_HABITUAL.md); para valores, [contrato financeiro](../FINANCIAL_CONTRACT.md). Código e testes vigentes prevalecem. Reusar produtores/validadores/consumidores; não criar motor, armazenamento ou painel paralelo.
- Atualizar branch a partir de main; revisar alterações concorrentes (incluindo #497 e #500 se ainda abertos) sem empilhar branches. Trabalhar em lotes de tamanho razoável com progresso e revisão de evidência; reaproveitar acervo e fontes oficiais antes de gastar créditos; sem nova API paga, login, contato externo, pagamento/reserva ou dados pessoais sem autorização. Respeitar termos/licenças e rate limits, não tentar contornar bloqueios.
- Registrar fonte/URL exata, consulta, validade, escopo, unidade, identidade, moeda, método e limitações; preservar registros e hashes disponíveis antes de admitir. Ausência/bloqueio/incompatibilidade não é zero, inexistência, tarifa alta ou evidência utilizável. Não fabricar amostras para obter cobertura.
- Separar catálogo público de estado/plano/cotações privados; não ler ou publicar dados privados nem alterar roteiro ativo, adoções, ranking, orçamento salvo ou hipóteses do mantenedor. Dados de referência sustentam simulações; não implicam adoção, disponibilidade ou contratação.
- Medir baseline/delta por base e destino no mesmo universo, candidatos/admitidos/rejeitados, lacunas e materialidade. Meta é orientativa; se não atingir, explicar bloqueios, próxima evidência e suficiência real por cidade; não rebaixar gates. Relatório compacto e reproduzível, não inventário permanente duplicado.
- Testar contratos relevantes, regressão de seleção/paridade dos dados anteriores, casos negativos e reconciliação do consumidor real (fixtures sintéticas); executar validação/CI padrão e QA visual apenas se mudar apresentação. Review formal de código e dados/fontes no HEAD final, corrigir e revalidar. Não mergear sem autorização do mantenedor. No fechamento, consolidar decisões duráveis nos contratos existentes e tratar este prompt como especificação histórica, seguindo a política DOC02.

## Evidência Carte Fluo — 20/12/2026

- Fonte primária: https://www.ter.sncf.com/grand-est/tarifs-cartes/cartes-reduction/carte-fluo ; condições de venda de 08/12/2026: https://mmt.vsct.fr/sites/default/files/swt/CGRE/2026-12/Conditions%20g%C3%A9n%C3%A9rales%20des%20produits%20TER%20au%2008%2012%202026%20VF.pdf#page=10 .
- EUR 30 por titular com 26 anos ou mais, validade anual; desconto de 50% sobre tarifa normal elegível. Um acompanhante no TER Fluo aos sábados, domingos e feriados, com titular presente. Não cumulativo com tarifas promocionais; não equivale a passe ilimitado.
- Basel é exceção transfronteiriça nas condições do operador; Alemanha e Luxemburgo excluídos. O distribuidor https://www.sncf-connect.com/catalogue/description/grand-est-carte-fluo apresenta restrição genérica à Suíça; manter Basel pendente de confirmação do serviço específico antes de calcular economia.
- Paris somente serviços Fluo elegíveis, não TGV; verificar reserva e disponibilidade. Exemplo publicado Colmar–Mulhouse EUR 10,80 tarifa normal individual, não inferir retorno ou validade em 2027.
- Evidência documental, não adotada. Não inserir como passe diário nem somar desconto ao Pass Groupe Week-End. A representação estruturada deve distinguir custo anual, tarifa base, elegibilidade e validade; nenhuma economia automática no orçamento.

### Amostra direcional de preços com Carte Fluo — consulta em 20/12/2026

22 direções documentadas em 11 corredores da cesta FIN18 (pares físicos únicos, não células base × destino). Páginas oficiais por sentido consultadas separadamente; preços anunciados por pessoa e trecho, em EUR, dependentes de elegibilidade e do serviço TER Fluo. Não são observações de checkout, nem tarifas normais, nem confirmação para 2027. Classe, data de viagem, condições de oferta específica e disponibilidade não demonstradas pela página de corredor; não inserir nas referências regulares/calendar nem incrementar cobertura utilizável REC08/LOG01D.

| Corredor | EUR/pessoa por sentido com cartão | Fonte ida | Fonte volta |
|---|---:|---|---|
| selestat – strasbourg | 5,60 | [TER](https://www.ter.sncf.com/grand-est/trajet-selestat-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-selestat) |
| colmar – strasbourg | 7,90 | [TER](https://www.ter.sncf.com/grand-est/trajet-colmar-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-colmar) |
| mulhouse – colmar | 5,40 | [TER](https://www.ter.sncf.com/grand-est/trajet-mulhouse-colmar) | [TER](https://www.ter.sncf.com/grand-est/trajet-colmar-mulhouse) |
| mulhouse – strasbourg | 11,70 | [TER](https://www.ter.sncf.com/grand-est/trajet-mulhouse-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-mulhouse) |
| saint-louis – strasbourg | 14,40 | [TER](https://www.ter.sncf.com/grand-est/trajet-saint-louis-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-saint-louis) |
| saverne – strasbourg | 5,80 | [TER](https://www.ter.sncf.com/grand-est/trajet-saverne-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-saverne) |
| benfeld – strasbourg | 3,80 | [TER](https://www.ter.sncf.com/grand-est/trajet-benfeld-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-benfeld) |
| haguenau – strasbourg | 4,70 | [TER](https://www.ter.sncf.com/grand-est/trajet-haguenau-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-haguenau) |
| brumath – strasbourg | 2,60 | [TER](https://www.ter.sncf.com/grand-est/trajet-brumath-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-brumath) |
| strasbourg – obernai | 4,00 | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-obernai) | [TER](https://www.ter.sncf.com/grand-est/trajet-obernai-strasbourg) |
| metz – strasbourg | 16,90 | [TER](https://www.ter.sncf.com/grand-est/trajet-metz-strasbourg) | [TER](https://www.ter.sncf.com/grand-est/trajet-strasbourg-metz) |

O valor de aquisição (EUR 30/titular/ano) continua separado; não multiplicar a tarifa condicional para o casal sem demonstrar elegibilidade de ambos no dia e serviço. Para tarifas normais, buscar tarifa publicada aplicável ou oferta regular observada, sem inferir por inversão do desconto. As amostras acima ficam exclusivamente documentais, sem efeito em plano, ranking ou orçamento. A meta de cobertura bilateral utilizável permanece pendente.
