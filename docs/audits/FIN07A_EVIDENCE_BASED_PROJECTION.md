# FIN07A — Etapa A: contratos financeiros (incremento inicial)

Base main 7db52ec; proposta aprovada para iniciar Etapa A em 6203e10. Nenhuma coleta externa, fonte privada, adoção automática ou alteração de persistência.

A implementação inicial cria um caminho opt-in transitório italiano para exercitar o contrato do ledger real antes da integração de dados na etapa B. O contrato exige inventário explícito de oito escopos não sobrepostos, origem automática, evidência, cobertura e justificativa. Valores BRL quantificados são conciliados por scenario_total e compose_budget, sem somar provisão integral nem fabricar residual. Desconhecido e não aplicável são nulos; zero exige gratuidade documentada. A referência italiana fica separada; diferenças de escopo não se apresentam como economia, e margem/meta não é indicada para estimativa italiana incompleta. FX e elegibilidade de fonte são responsabilidade dos adaptadores a integrar. O campo estruturado de decisão diferencia manual/adotada no resultado; mantém-se o booleano legado para consumidores existentes, exceto que estimativa automática nunca o ativa. Rótulos e comportamento legado preservados nesta etapa; migração completa dos consumidores e semântica do booleano na UI ficam para E.

O modo automático NÃO foi ativado na UI nem resolve catálogos; a política operacional por categoria já consta no prompt revisado, mas a seleção efetiva, validação de escopo completo do roteiro (datas/cidades/visitas) e testes de candidatos concorrentes dependem dos adaptadores B–D. Não extrapolar a fixture para uma estimativa real. A política de desempate e documentação das escolhas serão testadas com as respectivas integrações. Os demais componentes permanecem no comportamento anterior.

Testes adicionados: cenário sintético Metz 70/10/60, composição parcial 9k+3k, nulidade e gratuidade, incompatibilidade de duração, dupla substituição, origens manual/adotada/automática, meta independente, perda de cobertura, ausência total de referência e paridade com dashboard. Checkout local bloqueado por DNS; nenhuma execução integral local, CI ainda a verificar. Não declarar gate A aprovado antes de revisão e resultados reais. Não iniciar B enquanto houver inconsistências financeiras.

## Correções do review e limites do gate

Escopo reutiliza FIN06B por datas, distribuição e visitas, sem persistência. Proveniência monetária opcional estruturada preservada por componente; zero documentado e nulidade distintos. Fallback histórico somente sem valores e sem distribuição/visitas explícitas na duração de referência, marcado parcial; caso contrário histórico contextual. Origem manual/adotada separada no resultado e ledger, flag aplicada distinta para consumidores; comparação automática sem delta certificado, faixa de meta suprimida se Itália parcial e gráficos ignoram nulos. Testes ampliados com adoção real, remoção, mudança de distribuição, proveniência e comparação. A validação dos candidatos concorrentes e reconciliação de proveniência com preços unitários reais permanecem vinculadas aos adaptadores de B–D; não inventar seleção sem evidências. CI e revisão do novo HEAD pendentes; não ativar modo automático nas telas nem iniciar B.

Ajuste de regressões legadas: fixtures FIN03B/FIN04A e replay FIN06A que apenas aplicam hipótese em simulação devem afirmar `manual`, `applied=true`, `adopted=false`; manter todos os testes de valores, reversibilidade, consentimento e paridade. Não reclassificar a fixture sintética como decisão persistida para satisfazer asserções antigas.

Último review: preservada origem adotada em simulação que herda decisão FIN06B; caminho direto de route_budget_projection exige escopo e composição da estimativa; proveniência quantificada reconcilia conversão e soma, sem dupla conversão de BRL, e não aceita positivos arredondados a zero. Dashboard distingue estimativa e fallback; aviso de meta parcial; adicionados testes de proveniência contraditória, API direta, faixa sem delta e AppTest do consumidor real. A política de escolha de candidatos continua documentada para adaptadores B–D. Não há execução local integral; o novo HEAD exige CI. Nenhuma ativação automática de preços ou pesquisa externa.

### Correção da CI do HEAD 403c359

Validate Streamlit app falhou em três testes: AppTest FIN07A por formatação de None na meta; duas fixtures FIN05B marcavam apenas o booleano legado de adoção e deixavam o novo campo applied=false. Visual QA passou. Corrigidos o tratamento de nulos na meta e nos dois ledgers (sem mudar o formatador estrito global), as fixtures sintéticas de origem coerente mantendo suas asserções e ampliado o AppTest para verificar os valores explícitos de ausência e não comparabilidade. A nova CI deve confirmar a correção; etapa B permanece bloqueada até aprovação.

## Etapa B — primeiro incremento (após gate A)

CI do HEAD 4420a80 aprovada (Validate Streamlit app e Visual QA — comparison). Adaptador italiano opt-in `use_researched_italy=True` reutiliza escopo FIN06B, stay_reference, cálculo de alimentação compartilhado FIN03B e ticket_sample; alimenta o mesmo ledger. Apenas ofertas de casal com janela documental compatível, preço pontual único/equivalente e condições comparáveis são selecionadas. Referências de período textual ambíguo, alternativas conflitantes, preços desde e retornos não verificados ficam pendentes. Cafés documentados na diária selecionada são deduzidos; taxas e encargos conhecidos separados. Traslados de aeroporto sem atribuição não somados. Experiências sem bilhete compatível, transporte urbano/frequência e complementos ainda pendentes, incluindo anúncios de experiências com alternativas; próxima rodada B deve avaliar os preços publicados adicionais sem duplicação. Não há escolha automática de mínimos ou cotação 2027. Testes sintéticos com catálogos reais (Roma/Maiori/Minori, 10/12/15 dias), seleção ambígua, mudança de cidade e visitas, ausência de catálogo. Sem ativação geral nas telas ou alteração de archive. CI do novo HEAD pendente.

### Etapa B — complementos e review do adaptador

Integração do BIT Roma usa a frequência editorial já documentada na FIN06C3 (2 viagens por adulto por noite), não o cenário fixo nem passe cumulativo. Transfer costeiro Maiori/Minori → estação de Nápoles é hipótese parcial apenas se há pernoite separado em Nápoles; saída para aeroporto e alternativas de Salerno/Amalfi sem condição inequívoca não entram. Atrações selecionadas com referência própria e sem variantes conflitantes (Ravello), acessos públicos documentados e não seleção de ingresso têm estados distintos; não duplicar bilhetes FIN03B. Aula de culinária com almoço fica pendente até atribuição alimentar; barco compartilhado/privativo e preços desde permanecem alternativas. Equipamento de praia 2025 não é automaticamente somado. Detalhes de escolha/alternativas de hospedagem preservados nas razões. Testes de frequência, visitas gratuitas, experiências, pernoite e precedência real. A etapa B não pressupõe dados privados, nem promete preço de 2027; lacunas para FIN07B: ofertas comparáveis de quartos na costa/Roma/Nápoles, taxas, tarifas de trem completas, retorno costeiro, acesso a Ravello/Pompeia, atribuição de traslados e preços de experiências com condição. A ativação nas telas permanece E. CI do novo HEAD necessária para aprovar gate B.

### Review B — correções

Validar catálogos fornecidos pelo chamador com os mesmos validadores públicos, incluindo duplicatas e preços inválidos. Janela de bilhetes considera data exata de experiência quando conhecida e dia de troca de hospedagem definido pela distribuição; sem data mantém janela conservadora da etapa. Taxa vencida só é reutilizada como referência histórica explicitamente rotulada se a vigência de 2026 cobre a janela equivalente em 2027; outras incompatibilidades ficam pendentes. Desempate de hospedagem considera estadia mínima, período e natureza temporal, e alternativas incluem URL. Perfil alimentar por estilo permanece hipótese editorial, não escolha confirmada. Testes adicionais de catálogos, datas, taxa e condições. Main avançou por DATA54 (arquivos de logística; sem sobreposição direta com adaptador italiano); validação final deve incluir main atualizada. Gate B depende da nova CI.

## Etapa C — temporada (primeiro incremento)

Gate B: HEAD 4424505, 2.565 testes (12 específicos B), Visual QA e Validate Streamlit app aprovados. Adaptador read-only opt-in `use_researched_stay=True`: escopo base/janela/dias/cenário, FIN02 e DATA47E com qualificação da identidade, mensalidade integral apenas em janela exata, média por 30 noites apenas quando anunciada; não selecionar preço entre imóveis distintos. Caução fora do subtotal, taxas/contas sem dupla contagem da provisão geral. Cesta FIN06C1 proporcional aos dias de consumo via produtor existente, compra inicial não cumulativa; hipótese editorial de duas saídas semanais, preço de prato por dia compatível, alternativas e bebidas pendentes. Urbano usa períodos REC08, sem presumir cartão/elegibilidade. Base estrangeira não herda preços franceses como equivalentes. Fallback genérico francês parcial apenas quando não há parcela quantificada. Adoções prevalecem; novo cálculo usa scenario_total/compose_budget, comparações/metas suprimidas quando cobertura insuficiente. Aéreo/seguro/instalação permanecem referências históricas (FIN06C3 sem cotação compatível); opcionais sem frequência/necessidade não adicionados. Gate C requer CI e revisão; sem ativação geral nas telas.

### Review C — segunda rodada

Corrigidos argumentos das fixtures reais FIN06B; escopo inclui dias de passeios explicitamente atribuídos, que não geram refeição local adicional; cesta doméstica mantém hipótese de compras do período, sem repetir alimentação em D. Contrato exige inventário de rotina coerente, janela e dias; mantém estado unknown quando nenhuma evidência ou fallback existe. Taxas obrigatórias sem atribuição permanecem nulas (não exibir zero fictício); utilidades quantificadas e explicitamente separadas do aluguel de cotação estruturada entram no cálculo canônico uma vez. Caução separada; teste sintético público exato verifica R$12.600 aluguel, R$126 utilidades, R$3.150 caução e taxas sem duplicidade. Comparações por categoria não apresentam delta de escopo não certificado; adoções válidas preservadas. AppTest de ledger com nulos, teste de passeio datado e escopo revalidado. A nova CI ainda deve confirmar o gate C.

Reanálise estática: simplificada condição de comparabilidade do dashboard para evitar parênteses redundantes e manter grupos adotados independentes. Nenhuma ativação geral ou nova pesquisa.

## Etapa D — passeios (primeiro incremento)

Gate C: HEAD 0d98dd0, CI e Visual QA aprovados, 2.573 testes incluindo oito C. Novo modo opt-in `use_researched_outings=True` usa LOG01D/REC08 por sentido e resolve_fares antes de selecionar complemento automático. Preços desde são hipóteses históricas parciais, nunca tarifa normal garantida; condições especiais explícitas excluídas, calendário por dia da semana quando definido, diferenças de preço/serviço permanecem alternativas. Adoção unilateral preservada; retorno não espelhado; grupos UX48 e datas adjacentes sem percurso definido excluem bate-voltas. FIN06C2 complementa ingressos selecionados desconhecidos (Basel entrada geral) e transporte doméstico gratuito documentado (Luxemburgo/Vianden), sem repetir ingressos conhecidos. Última milha e pernoite ficam como referências/pedências quando quantidade, percurso ou preço pontual não defensáveis; nenhuma refeição duplicada. package_cost agrega, route_budget_projection reconcilia por destino e substitui verba de passeios uma vez; subtotal nulo para parcela sem evidência, comparação/meta suprimida. Testes sintéticos e catálogos reais. Sem alteração de archive ou ativação de UI; gate D depende da CI.

### Review D — seleção, escopo e consumidores

Condições distintas com mesmo preço não são equivalentes; normalização de datas apenas, sem alterar cláusulas. Fonte HTTPS e data da referência obrigatórias; complementos documentados validados por categoria/atração. Memória por destino preserva unidade, quantidade, origem e FX; BRL atribuído pelo arredondamento acumulado canônico (não recalcular por item isolado). Pernoite com janela definida filtra temporada, visita de um dia não admite hotel, faixa observada segue contexto; nenhum preço de hotel escolhido. Ingresso complementar já incorporado não aparece como exclusivamente não utilizado. Modo opt-in nos consumidores, rótulos de ida/retorno considerados e origem automática/adotada. Comparação não certificada não tem delta. Testes de cláusulas, temporada, FX múltiplo e AppTest. DATA26B contém zero cotações completas; não inventar preço de ida/volta. FIN07B deverá priorizar tarifas regulares e retornos, escopo de última milha, pernoites e refeições incrementais. CI do novo HEAD pendente.

Última reanálise D: grupo de destino único, mesma base e janela datada com pernoite usa as duas datas da janela para seleção direcional; grupo sem pernoite não inventa data de retorno. Dashboard suprime delta de passeios não comparáveis; ingresso por pessoa convertido corretamente para casal na apresentação. Adicionado teste focado. O gate depende do HEAD resultante, não das execuções canceladas.

## Etapa E — ativação e consumidores (primeiro incremento)

Gate D: HEAD 8a1a1ca, Validate e Visual QA aprovados, 2.585 testes (12 D). Projeção fundamentada como padrão da Visão, Planejar, Memória e contexto de Cotações; referência histórica separada e preservada. Simulações escolhem base fundamentada (default) ou histórica explicitamente; entradas manuais/adotadas têm precedência por parcela, não mutam decisões. FX automático 6,30/7,10 quando não personalizado. Cenário alternativo usa ID correto. Memória expõe escopo, cobertura, fonte, data, moeda, unidade, quantidade e FX; valores conhecidos somados uma única vez. Delta não comparável e ausência de margem na projeção incompleta. Cotações recebe aluguel realmente considerado, não número fictício zero. Mantidos contratos legados para referência e testes. Sem pesquisa externa ou merge do PR. Validação E ainda necessária.

### Review E — escopo e testes de paridade

Incorporação da main DATA54 (6cbd766) por merge de 47 arquivos sem conflitos de conteúdo, HEAD 80f21e3. Datas de passeios que ficam fora da janela simulada não voltam a ser preços de passeio sem data; trechos ficam pendentes, adoção incompatível revisável. Rótulos de câmbio e referência histórica explicitam qual projeção é exibida. Testes UX127 e FIN06B passam a confrontar o novo consumidor com a projeção fundamentada; contratos históricos seguem testados separadamente. Fixture pública Metz 70/10/60, Roma/Minori, Paris/Colmar/Strasbourg/Basel/Interlaken: teste imprime categorias antes/depois, cobertura e deltas comparáveis; resultado a registrar após CI, sem usar captura privada como objetivo. Novos testes de memória/dashboard/Planejar, ajuste manual isolado e duração. Não presumir conclusão antes de CI.

Reanálise E: prévia da seleção de imóvel usa o valor realmente considerado (aluguel e utilidades conhecidas), não necessariamente a antiga provisão; referência desconhecida não produz delta. Mock da indisponibilidade de Cotações aponta para o novo produtor. Benchmark focado de cinco repetições, mesmos dados públicos, registra mediana e máximo para os dois modos, sem limite inventado. Gate visual global existente acionado para Planejar/Orçamento, desktop/mobile no PR FIN07A; demais PRs mantêm a matriz anterior. Resultados pendentes.

Correção de fixture revelada pela CI cancelada c9bc598: Paris tem pesquisa de transporte mas não pertence ao catálogo canônico de escolhas (18 destinos + Obernai/Lucerne); fixture usa Obernai e API de escolha real para cinco destinos válidos. Adicionado caso de seleção obsoleta indisponível, nunca custo zero. CONS01 usa o novo produtor em todos os consumidores e mantém verificação de referência histórica. Aviso principal destaca quantidade e nomes de parcelas nulas (não percentual de cobertura); subtotal anterior consultável separadamente. Nenhuma alteração nos catálogos nem mascaramento de erro de produção.


## Medição E — fixture pública (HEAD ef56193)

Metz, 70 dias (10 Itália + 60 base), cenário histórico 70k, cinco destinos selecionáveis. Não representa o roteiro privado nem uma cotação final. Valores em BRL, com reserva incluída no subtotal.

| Categoria | Histórico | Fundamentado | Comparação |
|---|---:|---:|---|
| Aéreo | 16.920,00 | 16.920,00 | Provisão |
| Itália | 14.636,00 | 13.104,00 | Cobertura insuficiente |
| Moradia | 10.937,00 | 10.937,00 | Provisão + lacunas |
| Alimentação | 13.832,00 | 9.422,97 | Parcial |
| Transporte | 1.158,00 | 1.735,02 | Parcial |
| Passeios | 425,88 | 856,80 | Parcial |
| Outros | 3.700,00 | 3.700,00 | Provisão |
| Reserva | 5.000,00 | 5.000,00 | Incluída |
| Subtotal | 66.608,88 | 61.675,79 | Não comparável como custo final |

Lacunas explícitas: atrações na Itália, transfer aeroporto na Itália, outros custos italianos, taxas/utilidades da moradia; caução desconhecida e separada. A diferença de subtotais não demonstra economia. Benchmark (5 repetições, runner CI): mediana histórica 5,52 ms, fundamentada 31,03 ms; máximos 5,61 ms e 31,07 ms. Evidência: execução 48698460619, shard 1. QA global 48698460735: 39 cenários, 180 capturas desktop/mobile, sem falhas de captura/legibilidade; 3.133 achados diagnósticos de contraste, não equivale a auditoria de acessibilidade nem aprovação humana. Regressões antigas de paridade e rótulo corrigidas em seguida; aprovação final depende da CI do novo HEAD.

### FIN07B — lacunas prioritárias de pesquisa

1. Moradia: preço mensal efetivamente cobrado, períodos mínimos, taxas, limpeza, utilidades, caução e adequação para trabalho remoto.
2. Itália: hospedagem por datas, atrações, transfer aeroportuário, mobilidade entre cidades e complementos ainda desconhecidos.
3. Passagens e seguro: cotações por data e cobertura contratual, sem inferir valores de 2027.
4. Passeios: tarifas para ida e retorno, última milha, pernoites e elegibilidade de destinos no catálogo.
5. Alimentação e consumo doméstico: completar escopo e evidências locais; distinguir refeições, higiene e compras.

### Validação após atualização da main — 2026-12-11

HEAD 6b44daf: QA global e QA comparison aprovados (48699320468, 48699320435). Validação 48699320451: dois testes de apresentação falharam — FIN05C esperava legenda independente de passeios e UX121 esperava distinção explícita entre os 15 dias atuais e os 10 históricos. Corrigida apresentação sem alterar cálculo: modo da projeção e legenda de passeios são independentes; duração histórica incompatível explicitamente não substitui a etapa. Teste UX121 reforçado. Incorporação de DATA55 (main 47fc8cd), 32 arquivos sem conflito de conteúdo. Novo gate CI obrigatório; dados de pesquisa novos podem afetar a projeção e a medição anterior não constitui cotação atual.
