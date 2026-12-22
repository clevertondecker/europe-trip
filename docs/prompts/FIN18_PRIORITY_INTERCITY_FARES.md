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

### FIN18 — Faixas integrais publicadas TGV INOUI/OUIGO (20/12/2026)

Fonte: [SNCF Voyageurs — Tarifs TGV INOUI et OUIGO](https://ressources.data.sncf.com/explore/dataset/tarifs-tgv-inoui-ouigo/), [espelho oficial data.gouv.fr](https://www.data.gouv.fr/datasets/tarifs-tgv-inoui-et-ouigo), [CSV original](https://www.data.gouv.fr/api/1/datasets/r/cffcec3b-1c13-4e92-b530-1db00bb3ac1b). Licença **ODbL 1.0** ([texto](https://opendatacommons.org/licenses/odbl/1-0/)); atribuição SNCF Voyageurs, recorte abaixo sob a mesma licença, sem modificar preços. Download consultado em 20/12/2026; atualização publicada em 17/03/2026; SHA-256 do CSV original: `bb64b9e744066b343fc15de2a2793ce1be0995e1ddc19b6fa649d457b2980bbe`.

36.349 linhas no arquivo de origem. Filtro: classe 2, perfil Tarif Normal, uma estação de base e outra estação de destino da cesta (ou sentido oposto) por correspondência literal. Bases: COLMAR, SELESTAT, STRASBOURG, MULHOUSE VILLE, METZ VILLE, SAVERNE, THIONVILLE, BELFORT VILLE, BELFORT-MONTBELIARD TGV. Destinos: COLMAR, STRASBOURG, PARIS EST, PARIS GARE DE LYON, BELFORT VILLE, BELFORT-MONTBELIARD TGV. Obtidas 40 linhas, 37 pares direcionais de estações (34 TGV INOUI, 6 OUIGO). Data de entrada em vigor publicada: TGV INOUI 01/04/2026, OUIGO 02/01/2026. Valores mínimo/máximo por passageiro/trecho em EUR; não inferir simetria nem preço em 2027. Não confundir Belfort Ville e Belfort-Montbéliard TGV; acesso complementar não incluído. Não confundir estações parisienses. Não há prova de disponibilidade horária, duas vagas ou compatibilidade logística no recorte.

| Transportador | Origem (UIC) | Destino (UIC) | Mín EUR | Máx EUR |
|---|---|---|---:|---:|
| OUIGO | METZ VILLE (87192039) | PARIS EST (87113001) | 16.0 | 79.0 |
| OUIGO | METZ VILLE (87192039) | STRASBOURG (87212027) | 10.0 | 39.0 |
| OUIGO | PARIS EST (87113001) | METZ VILLE (87192039) | 16.0 | 79.0 |
| OUIGO | PARIS EST (87113001) | STRASBOURG (87212027) | 16.0 | 99.0 |
| OUIGO | STRASBOURG (87212027) | METZ VILLE (87192039) | 10.0 | 39.0 |
| OUIGO | STRASBOURG (87212027) | PARIS EST (87113001) | 16.0 | 99.0 |
| TGV INOUI | BELFORT VILLE (87184002) | PARIS GARE DE LYON (87686006) | 20.5 | 115.0 |
| TGV INOUI | BELFORT-MONTBELIARD TGV (87300822) | SELESTAT (87214056) | 15.0 | 43.0 |
| TGV INOUI | BELFORT-MONTBELIARD TGV (87300822) | THIONVILLE (87191007) | 20.5 | 66.0 |
| TGV INOUI | COLMAR (87182014) | BELFORT-MONTBELIARD TGV (87300822) | 13.3 | 31.0 |
| TGV INOUI | COLMAR (87182014) | MULHOUSE VILLE (87182063) | 12.3 | 12.4 |
| TGV INOUI | COLMAR (87182014) | PARIS EST (87113001) | 25.5 | 129.0 |
| TGV INOUI | COLMAR (87182014) | PARIS GARE DE LYON (87686006) | 25.5 | 129.0 |
| TGV INOUI | COLMAR (87182014) | SAVERNE (87212225) | 7.1 | 16.0 |
| TGV INOUI | COLMAR (87182014) | SELESTAT (87214056) | 8.2 | 8.3 |
| TGV INOUI | COLMAR (87182014) | THIONVILLE (87191007) | 20.5 | 54.0 |
| TGV INOUI | METZ VILLE (87192039) | BELFORT-MONTBELIARD TGV (87300822) | 15.0 | 63.0 |
| TGV INOUI | METZ VILLE (87192039) | COLMAR (87182014) | 15.0 | 51.0 |
| TGV INOUI | METZ VILLE (87192039) | PARIS EST (87113001) | 20.5 | 89.0 |
| TGV INOUI | METZ VILLE (87192039) | PARIS GARE DE LYON (87686006) | 20.5 | 89.0 |
| TGV INOUI | METZ VILLE (87192039) | STRASBOURG (87212027) | 15.0 | 46.0 |
| TGV INOUI | MULHOUSE VILLE (87182063) | BELFORT-MONTBELIARD TGV (87300822) | 13.3 | 17.5 |
| TGV INOUI | MULHOUSE VILLE (87182063) | PARIS EST (87113001) | 20.5 | 137.0 |
| TGV INOUI | MULHOUSE VILLE (87182063) | PARIS GARE DE LYON (87686006) | 20.5 | 137.0 |
| TGV INOUI | PARIS EST (87113001) | BELFORT-MONTBELIARD TGV (87300822) | 20.5 | 115.0 |
| TGV INOUI | PARIS EST (87113001) | SAVERNE (87212225) | 25.5 | 100.0 |
| TGV INOUI | PARIS EST (87113001) | SELESTAT (87214056) | 25.5 | 129.0 |
| TGV INOUI | PARIS EST (87113001) | THIONVILLE (87191007) | 20.5 | 95.0 |
| TGV INOUI | PARIS GARE DE LYON (87686006) | BELFORT-MONTBELIARD TGV (87300822) | 20.5 | 115.0 |
| TGV INOUI | PARIS GARE DE LYON (87686006) | SAVERNE (87212225) | 25.5 | 100.0 |
| TGV INOUI | PARIS GARE DE LYON (87686006) | SELESTAT (87214056) | 25.5 | 129.0 |
| TGV INOUI | PARIS GARE DE LYON (87686006) | THIONVILLE (87191007) | 20.5 | 95.0 |
| TGV INOUI | STRASBOURG (87212027) | BELFORT-MONTBELIARD TGV (87300822) | 15.0 | 43.0 |
| TGV INOUI | STRASBOURG (87212027) | COLMAR (87182014) | 8.2 | 16.5 |
| TGV INOUI | STRASBOURG (87212027) | MULHOUSE VILLE (87182063) | 12.3 | 24.0 |
| TGV INOUI | STRASBOURG (87212027) | PARIS EST (87113001) | 25.5 | 125.0 |
| TGV INOUI | STRASBOURG (87212027) | PARIS GARE DE LYON (87686006) | 25.5 | 125.0 |
| TGV INOUI | STRASBOURG (87212027) | SAVERNE (87212225) | 5.1 | 12.6 |
| TGV INOUI | STRASBOURG (87212027) | SELESTAT (87214056) | 4.1 | 12.4 |
| TGV INOUI | STRASBOURG (87212027) | THIONVILLE (87191007) | 15.0 | 47.0 |

**Admissão pendente:** estas são faixas normais publicadas; o contrato DATA26B1 atual para tarifa publicada exige um valor único e escopo FIN10 Swiss, não aceita este tipo. Não publicar os extremos como duas observações de calendário e não usar diretamente no orçamento/indicador bilateral. Próximo passo: qualificar contrato de faixa regular por estação, serviço e vigência, teste de compatibilidade e consumo no modo de pesquisa sem adoção automática. A tabela regional TER usa distância tarifária do operador, não distância geográfica; não estimar com quilometragem não comprovada.

**Integração do recorte:** `fin18_published_fare_ranges` no catálogo DATA26B1, validado por UIC, estação, operador, perfil, unidade, vigência e origem do snapshot. `published_fin18_range_index` preserva os limites e as alternativas por estação/operador, converte apenas a unidade para dois passageiros e sinaliza acesso complementar a Belfort-Montbéliard TGV. REC08/LOG01D expõem `published_normal_ranges` separadamente, sem substituir referências escalares, sem somar alternativas, sem inferir volta e sem entrar na projeção oficial. O audit FIN18 informa presença documental da faixa separada da cobertura de preços anteriores: 4 relações bilaterais, 24 unilaterais, 164 ausentes (192 relações; 32/384 slots documentados), não uma medida de compatibilidade logística ou preços utilizáveis. Os 40 registros foram reconciliados individualmente contra o CSV original e seu SHA-256. A compatibilidade do serviço e a disponibilidade permanecem pendentes, inclusive se houver ambas as direções publicadas. A interface visual e o orçamento não foram alterados.


### FIN18 — Lote regional e alternativas rodoviárias (20/12/2026)

**Consulta sem admissão ferroviária:** 26 sentidos de SNCF Connect consultados em `/train/trajet/{origem}/{destino}` (slugs abaixo). Não havia preço de passagem qualificado nas páginas públicas; resultados monetários de bicicleta, bagagem, classe ou publicidade foram excluídos. Rouffach–Colmar também foi aberto no navegador: a página mostrava horários sem preço e o formulário de pesquisa não retornou uma lista de ofertas verificável. Não tratar essa lacuna como ausência de serviço ou tarifa zero.

- Ida e volta: rouffach–colmar, rouffach–strasbourg, benfeld–colmar, brumath–colmar, barr–colmar, saverne–colmar, haguenau–colmar, thionville–colmar, belfort–colmar, selestat–bale, barr–obernai e selestat–obernai (24 sentidos).
- Consulta adicional: saint-louis–colmar e saint-louis–bale (2 sentidos).
- [CGV TER Grand Est, 10/2026, p. 23](https://mmt.vsct.fr/sites/default/files/swt/CGRE/2026-10/V42_Template%20national%20-%2027102026_CGV%20et%20transport%20TER%20GE.pdf#page=23): preço normal regional de segunda classe depende de distância tarifária específica; não derivar da distância exibida no horário.

**Evidência de preço de ônibus / acesso complementar, não tarifa ferroviária:** 

| Relação / produto | Tarifa publicada e unidade | Fonte operacional e limitação |
|---|---|---|
| Colmar Gare SNCF ↔ Riquewihr Poste, Car Fluo 68 linha 816 | EUR 4 por passageiro, bilhete válido 4h; EUR 2 somente com cartão elegível | [Tarifa oficial Fluo](https://www.fluo.grandest.fr/tarifs/?_sft_frequences=occasionnel&_sft_profils=grand-public&_sft_reseaux=68-haut-rhin), [ida](https://services.fluo.grandest.fr/en/schedules/line/30671?direction=RETURN), [volta](https://services.fluo.grandest.fr/fr/schedules/line/30671). Horário nominal de 20/12/2026 indica perturbação; não confirmar operação. Uma validação pode cobrir conexões dentro de 4h; não presumir ida e volta com um bilhete. |
| Sélestat Gare ↔ Haut-Koenigsbourg, Fluo 67 L500 | EUR 3 por passageiro/sentido, EUR 6 por passageiro ida e volta; somente dinheiro | [Tarifa e calendário oficial 2026](https://www.haut-koenigsbourg.fr/les-actualites/la-navette-du-haut-koenigsbourg-infos-2026/), [calendário e linha](https://www.haut-koenigsbourg.fr/infos-pratiques/la-navette-du-haut-koenigsbourg-l500/). Casal EUR 12 por ida e volta, sem ingresso. De setembro até 03/01/2027 nos fins de semana/feriados; não extrapolar para out–dez 2027. Entrada reduzida por apresentar bilhete é benefício separado, não abatimento automático do transporte ou do ingresso. |
| Sélestat ↔ Riquewihr, car SNCF P810 | Alsa+ Groupe Journée: EUR 28/grupo de 2–5 no Bas-Rhin; EUR 45 Alsácia; bilhete unitário não verificado | [Horário ida](https://services.fluo.grandest.fr/fr/schedules/line/42466), [parada e sentido volta](https://services.fluo.grandest.fr/fr/proximity/stopPoints/4700889?fromTimetable=true), [Alsa+ perímetro](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-regionaux/alsa%2B-groupe-journee). O operador inclui a linha Sélestat–Ribeauvillé inteira no passe Bas-Rhin; confirmar serviço escolhido e condições, sábado/domingo/feriado somente. Não aplicar tarifa de Car Fluo 68 a Car SNCF. |
| Colmar ↔ Freiburg via Breisach, Regio-Elsass-Ticket | EUR 19 individual/24h, EUR 37 grupo até 5/24h | [RVF](https://www.rvf.de/fahrkarten/einzel-und-tageskarten/regio-elsass-ticket): reconfirma produto já no catálogo, ônibus R26/R026 e rede RVF; não inclui TER francês, TGV/ICE, ônibus urbanos franceses. Confirmar canal de compra/serviço, não somar alternativa individual e grupo. |
| Sélestat/Colmar — navetas especiais de Natal | Colmar–Riquewihr, EUR 17 por pessoa/dia sexta–domingo em 2026 | [Guia oficial turismo Colmar 2026 p.16](https://reservation.tourisme-colmar.com/medias/documents/documentation/documentation-NAVNOEL26-FR.pdf#page=16). Vigência 27/11–20/12/2026, distinta da linha 816; EUR 8 dias úteis não se aplica às linhas 1/2 para Riquewihr. Alsa+ exclui navetas de Natal. Sem garantia 2027. |
| Ettelbruck ↔ Vianden, RGTR 180/181 | Segmento doméstico gratuito | [Mobilitéit L180](https://www.mobiliteit.lu/en/lines-and-maps/all-lines/line-details/bus-180-rgtr/), [mapa oficial RGTR março 2026](https://www.mobiliteit.lu/wp-content/uploads/2026/02/EN-RGTRCARD-MAR26.pdf#page=2). Não implica gratuidade desde base francesa nem para trecho transfronteiriço. |

**Consumo:** FIN18 expõe candidatos dos produtos já versionados em `corridor_candidates(..., fin18_corridors=...)` para Colmar–Riquewihr (Haut-Rhin), Sélestat–Riquewihr (Bas-Rhin, exceção de linha), Sélestat–Haut-Koenigsbourg (Fluo 67 turística L500) e Colmar–Freiburg (RVF). A elegibilidade de corredor é apenas geográfica, não certificação de serviço, data ou vendedor. Mantém o gate de agrupamento, a exclusão de pernoite e o fluxo financeiro anterior. Tarifas unitárias rodoviárias permanecem documentais até contrato apropriado; nenhum registro artificial de trem, nenhuma contagem nova de cobertura ferroviária escalar. 


### FIN18 — Lote internacional: alternativas transfronteiriças (20/12/2026)

- [TNW TriRegio](https://www.tnw.ch/en/tickets-preise/grenzueberschreitende-angebote/angebote-ch-d-f), [tarifário 651.0 p.48](https://www.tnw.ch/assets/images/content/T651.0_2026_Version_Final_DL.pdf#page=48), vigência a partir de 13/12/2026, fim não publicado. Sem U-Abo/GA: mini CHF 12,70/adulto/24h (CHF 25,40 casal), integral CHF 26,50/adulto/24h (CHF 53,00 casal). Mini atende Basel SBB–Sierentz e Distribus, não Mulhouse; integral atende Basel–Mulhouse e a rede regional indicada, não TGV. Valores originais do canal suíço, alternativos aos EUR 10,70/22,30 do TER francês, não comparar numericamente moedas ou combinar passes. Verificar possibilidade de compra no canal suíço desde base francesa. Dois registros estruturados adicionais no catálogo DATA26B1.
- [TNW tarifa 651.0 pp.34–35 e 51](https://www.tnw.ch/assets/images/content/T651.0_2026_Version_Final_DL.pdf#page=51): bilhete adulto segunda classe desde zona 10 até Saint-Louis CHF 7,60 (2h), Mulhouse CHF 12,60 (4h), limitado a TER com parada Basel St. Johann. Não inferir o mesmo preço na volta: comprar bilhete correspondente da SNCF. Tarifas de conexão CHF 3,10/8,10 exigem U-Abo/GA ou bilhete prévio até St. Johann. Não adicionar como tarifa direta genérica de Basel ou preço bilateral.
- [Tarif Inflex TNW](https://www.tnw.ch/en/tickets-preise/grenzueberschreitende-angebote/angebote-ch-f/tarif-inlfex-basel-saint-louis): CHF 3,60 por pessoa/trecho, explicitamente bilateral, tram 3 Gare de Saint-Louis–Barfüsserplatz ou linhas 603/604 Saint-Louis–Schifflände; não TER nem viagem adicional em Basel. Casal CHF 14,40 para quatro bilhetes independentes de ida/volta, não pacote ou cotação.
- [Pass Groupe Week-End](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-regionaux/pass-groupe-week-end): EUR 40/grupo 2–5 em um sábado/domingo/feriado, Fluo segunda classe; FAQ confirma Basel e Luxemburgo. Paris somente TER elegível com reserva de EUR 0 e quota disponível; não TGV. [Alsa+ Groupe Journée](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-regionaux/alsa%2B-groupe-journee): EUR 45/grupo para Alsácia, inclui Basel em TER elegível; não estender para Lorraine.
- [CFL Luxembourg–Lorraine 1 jour](https://www.cfl.lu/en-gb/ticket/international/france/lorraine-1-jour-%282%29): EUR 17,80/adulto ida e volta Metz desde gare luxemburguesa, regional segunda classe. Não inverter a origem. [SNCF Lorraine–Luxembourg](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-transfrontaliers/tickets-Lorraine-Luxembourg) e [Billet Luxembourg](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-transfrontaliers/billets-Luxembourg) exigem seleção de estação fronteira, não publicam valor de Metz/Thionville na página. Não preencher lacuna com preço do CFL em sentido inverso.
- [Europass 24h](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-transfrontaliers/ticket-europass-24h) e [mini](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-transfrontaliers/ticket-europass-24h-mini): €11 e €7,80 anunciados sem discriminação da variante no preço; não inferir tarifa Family nem cobertura de Freiburg (perímetro Kehl/Offenburg).

**Triagem de calendário:** 20 consultas francesas indexadas por par (Basel com Sélestat, Metz, Saverne, Belfort e Thionville; Freiburg com Strasbourg, Colmar e Mulhouse; Amsterdam com Strasbourg e Metz; todas em ambos os sentidos), complementadas por 17 consultas via `/fr-ch/train/trajet/{origem}/{destino}` (os cinco pares Basel acima, Saint-Louis–Basel, Amsterdam–Metz e Amsterdam–Colmar nos dois sentidos e Amsterdam–Strasbourg). 24 pares direcionais distintos consultados; resultados de outro corredor, captura antiga e direção já coberta não geram nova referência. Basel–Saint-Louis variante fr-ch exibia preço de dias 21 e 26/12, mas direção já tinha evidência; não preencher simetricamente Saint-Louis–Basel. Sem novas direções escalares elegíveis neste lote.

**Consumo FIN18:** candidatos geográficos de passe para Basel em 13 bases francesas (11 da Alsácia, Metz e Thionville), mais Paris desde Strasbourg/Mulhouse via TER elegível. TriRegio integral em Mulhouse e Saint-Louis, mini somente Saint-Louis. Belfort e Châtenois excluídos deste mapeamento até prova do acesso, não da cesta. Produtos/dias alternativos não são somados, não implicam compatibilidade operacional e ficam fora do orçamento oficial. Nenhum aumento artificial da métrica bilateral. CI do checkpoint `90b6d5af` anterior ao lote: validação principal, comparação visual e benchmark aprovados.


### FIN18 — Correção de paridade UX135C e evidência complementar (20/12/2026)

A execução UX135C do checkpoint `d52f6ffb` falhou em 2 bases / open_logistica: alteração de saída LOG01D após substituir dados da candidata pelos dados históricos da baseline (`2f1986cb`). Render e projeção divergiram, não houve indicação de regressão de latência naquele ponto. A causa era ativar as regras novas de passe a partir do código mesmo sem as evidências FIN18 no catálogo controlado. Não alterar o gate nem normalizar artificialmente a saída do benchmark.

As 19 relações de passe previamente pesquisadas foram migradas do mapeamento incondicional de código para `fin18_regional_corridors` no catálogo DATA26B1. O validador exige escopo e IDs de produto existentes, sem duplicatas; REC08 repassa as relações somente quando presentes. LOG01D usa esse recorte exclusivamente no comparador não financeiro. Na ausência da coleção (replay histórico), os candidatos anteriores permanecem idênticos; plano oficial e orçamento continuam isolados. Foram adicionados testes de ausência da coleção, escopo, produto desconhecido e duplicidade. Sintaxe e teste isolado de candidatos aprovados; CI completa e benchmark no novo HEAD devem confirmar a paridade.

Evidência complementar (sem inclusão indevida de referência de calendário):
- [DB Freiburg–Strasbourg](https://www.bahn.de/reisen/view/verbindung/freiburg/strassburg.shtml), snapshot 15/12/2026 03:01: 29/12/2026 conexões RB/SWE 06:00–07:34 e 18:00–19:34 com preço anunciado desde EUR 33,60. O TGV direto 06:36 não tinha preço. Classe, perfil, taxas e disponibilidade de oferta não demonstrados na tabela. A consulta inversa não retornou página utilizável; não inferir preço de ida nem bilateralidade.
- [SBB Point-to-Point Ticket](https://www.sbb.ch/en/offers/point-to-point-ticket) exige selecionar percurso e data no horário; preço adulto normal sem Half Fare está definido como categoria, mas a página não publica valor Basel–Interlaken. A tabela [Jungfraubahnen 2027](https://dam.media.jungfrau.ch/image/upload/v1796629497/Jungfraubahnen_Fahrpreise_Preisliste_2027.pdf#page=1) já é a fonte FIN10 catalogada: válida 13/12/2026–11/12/2027, distingue temporada de outubro e novembro; não duplicar esses valores nem estender a Basel ou à base francesa.
- [DB ofertas Europa](https://www.bahn.de/angebot/international/sparpreis-europa/) fornece preços iniciais genéricos condicionados ao itinerário; não comprova tarifa França–Amsterdam. Nenhuma alteração no indicador escalar FIN18 neste lote.


### FIN18 — Lote de tarifas publicadas de superfície (20/12/2026)

O catálogo DATA26B1 recebe `fin18_surface_fares`: 12 referências direcionais de cinco relações, com paradas, linha, modo, preço unitário adulto, moeda, mercado de compra, fontes independentes de tarifa/itinerário e limitações. Cada sentido foi comprovado por tabela de ambos os sentidos ou declaração bilateral; não se presume simetria por proximidade.

| Relação | Linha | Adulto/trecho | Casal/trecho | Casal ida e volta (4 bilhetes) |
|---|---|---:|---:|---:|
| Colmar–Riquewihr | Car Fluo 68 816 | EUR 4 | EUR 8 | EUR 16 |
| Rouffach–Colmar | Car Fluo 68 830 | EUR 4 | EUR 8 | EUR 16 |
| Strasbourg–Obernai | Car Fluo 67 257 | EUR 3 | EUR 6 | EUR 12 |
| Sélestat–Haut-Koenigsbourg | Car Fluo 67 500 | EUR 3 | EUR 6 | EUR 12 |
| Saint-Louis–Basel | Tram 3 Inflex (compra FR) | EUR 3,80 | EUR 7,60 | EUR 15,20 |
| Saint-Louis–Basel | Tram 3 Inflex (compra CH) | CHF 3,60 | CHF 7,20 | CHF 14,40 |

- [Tarifa unitária Fluo](https://www.fluo.grandest.fr/cars-fluo/): EUR 4 fora do Bas-Rhin, sem aplicação a car TER ou tarifa escolar. Linha 816: [Colmar→Riquewihr](https://services.fluo.grandest.fr/en/schedules/line/30671?direction=RETURN) e [volta](https://services.fluo.grandest.fr/fr/schedules/line/30671), horários de 20/12/2026. Linha 830: [ficha oficial da comunidade de Rouffach, duas direções](https://www.cc-paysderouffach-vignobles-chateaux.fr/wp-content/uploads/2026/09/830.pdf), desde 01/09/2026. Não presumir operação aos domingos.
- [CTBR ficha 257](https://www.ctbr67.fr/wp-content/uploads/2026/08/67R257.pdf): EUR 3, duas direções, calendário de serviço até 31/08/2027. Não estender vigência para outono de 2027.
- [Castelo, navette 500](https://www.haut-koenigsbourg.fr/les-actualites/la-navette-du-haut-koenigsbourg-infos-2026/): EUR 3/trecho, EUR 6 ida/volta, dinheiro; operação sazonal. Ingresso separado.
- [TNW FAQ original alemão](https://www.tnw.ch/tickets-preise/grenzueberschreitende-angebote/angebote-ch-f/tarif-inlfex-basel-saint-louis) explicita preço idêntico nos dois sentidos, CHF 3,60 no mercado suíço e EUR 3,80 no francês; [tabela 651.0 p.51](https://www.tnw.ch/assets/images/content/T651.0_2026_Version_Final_DL.pdf#page=51), vigente desde 13/12/2026. **Complementa a nota anterior que só documentava CHF.** Alternativas por mercado de compra, não conversões nem determinação de mercado pelo sentido. Só tram 3 Gare de Saint-Louis–Barfüsserplatz foi estruturado; linhas 603/604 têm paradas diferentes. Sem continuidade/transferência ou TER. Valores condicionais à compra no respectivo mercado.
- Sem atribuir preço a outras bases a partir de uma tarifa de rede; Châtenois–Sélestat (linha 510) documentada nesta triagem mas não pertence à cesta de destinos congelada. TER Fluo exige consulta de itinerário, sem tabela pública de normal por par localizada nesta rodada.

LOG01D `directed_fare_references` entrega a nova coleção separada `published_surface_fares`, com preço para dois adultos e marcações de não inclusão no orçamento e não comprovação de compatibilidade. `fin18_fare_audit` mede `published_surface_presence` à parte; os 32/192 bilaterais ferroviários não são inflados nem se somam contagens sem deduplicação. Próxima integração precisa verificar modo/serviço em LOG04/FIN20 antes de qualquer uso financeiro. A mesma auditoria agora identifica os 19 candidatos regionais de passe sem reclassificá-los como tarifa.

Validação local isolada: quatro módulos Python compilados, 12 registros aceitos e cinco casos inválidos rejeitados. Benchmark UX135C do checkpoint anterior `aa4ce230` aprovado; CI integral do novo lote pendente.


### FIN18 — Tarifas de rede com correspondências (20/12/2026)

Três relações novas documentadas sem inferir tarifa ferroviária ou declarar compatibilidade com o serviço selecionado. A coleção `fin18_surface_connections` do DATA26B1 registra seis sentidos, cada um com cadeia de paradas/linhas, fonte por segmento, produto tarifário e condições. O LOG01D disponibiliza `published_surface_connections` no produtor de pesquisa; a auditoria mede esta categoria separadamente das cinco relações de superfície diretas e das tarifas ferroviárias.

| Relação | Cadeia documentada | Adulto/trecho | Casal/trecho | Casal ida/volta |
|---|---|---:|---:|---:|
| Benfeld–Obernai | Fluo 263 → 262, correspondência Erstein Gare | EUR 3 | EUR 6 | EUR 12 |
| Saverne–Strasbourg | Fluo 404 → 220, correspondência Truchtersheim | EUR 3 | EUR 6 | EUR 12 |
| Thionville–Vianden | RGTR 501 → tram T1 → CFL 10 (2ª classe) → RGTR 180 | EUR 3 | EUR 6 | EUR 12 |

- [Fluo 67](https://www.fluo.grandest.fr/tarifs/?sf_paged=3): bilhete unitário EUR 3 válido com ou sem correspondência no próprio réseau, não somar duas tarifas. Fichas oficiais [263](https://www.ctbr67.fr/wp-content/uploads/2026/08/67R263.pdf) e [262](https://www.ctbr67.fr/wp-content/uploads/2026/08/67R262-1.pdf) explicitam correspondência em Erstein Gare. [404](https://www.ctbr67.fr/wp-content/uploads/2026/08/67R404.pdf) explicita conexão em ambos os sentidos com Strasbourg; [220 ficha](https://www.ctbr67.fr/wp-content/uploads/2026/08/67R220.pdf) e [itinerário Fluo](https://services.fluo.grandest.fr/fr/schedules/line/16534) identificam o serviço via Collège du Kochersberg. Verificar horários, dias, parada exata e capacidade; as fichas CTBR vigentes até 31/08/2027 não confirmam passeio no outono.
- [RegioZone França](https://www.mobiliteit.lu/fr/tarifs-et-infos-pratiques/frontaliers/) EUR 3 por 2h ou EUR 5 por dia. [RGTR 501](https://www.mobiliteit.lu/fr/lignes-et-plans/toutes-les-lignes/ligne/501/) Thionville Foch Kiosque–Kirchberg Luxexpo e volta; [tram T1](https://www.mobiliteit.lu/en/lines-and-maps/all-lines/line-details/tram-t1-luxtram/) Luxexpo–Gare Centrale; [CFL 10](https://www.mobiliteit.lu/en/lines-and-maps/all-lines/line-details/train-10-cfl/) Gare Centrale–Ettelbruck; [RGTR 180](https://www.mobiliteit.lu/fr/lignes-et-plans/toutes-les-lignes/ligne/bus-180-rgtr/) Ettelbruck–Vianden, com tarifa doméstica gratuita explicitada. [Regra de transporte gratuito](https://www.mobiliteit.lu/en/fares-and-practical-information/free-public-transport-and-fares/) inclui ônibus, tram e trem de segunda classe para visitantes. O custo pago é somente a passagem da fronteira; o período de duas horas aplica-se ao produto RegioZone, não à duração integral da viagem dentro do território gratuito. Alternativa diária EUR 5/adulto ou EUR 10/casal se o retorno ocorrer no mesmo dia, sujeita à validade do produto; não somar à opção EUR 3 por trecho. Nenhum ingresso turístico incluído. Não extrapolar para Metz (sem linha regional transfronteiriça equivalente demonstrada) nem declarar conexão/viabilidade 2027.
- Triagem FlixBus: 19 corredores consultados — Belfort com Colmar, Strasbourg, Paris e Basel; Metz, Strasbourg, Mulhouse e Colmar com Amsterdam; Thionville, Metz, Colmar e Mulhouse com Paris; Metz–Strasbourg; Mulhouse, Colmar e Strasbourg com Basel; Strasbourg, Colmar e Mulhouse com Freiburg. Os resultados de páginas promocionais sem data e com preços conflitantes entre capturas não geram nova observação: por exemplo, [Metz–Amsterdam](https://www.flixbus.fr/voyages-car/metz-amsterdam) variou inclusive entre cabeçalho e FAQ, e EuroAirport não equivale a Basel cidade. Calendários BlaBlaCar recuperados apenas parcialmente, alguns misturam carona/bus; não admitir sem qualificar modo, par e data.
- Outras opções investigadas: Brumath–Hœnheim linha 201 termina fora de Strasbourg centro; existe título combinado Fluo+CTS EUR 3,50, mas a cadeia tram ainda não foi admitida. P810 Sélestat–Riquewihr é car SNCF e não recebe automaticamente a tarifa Fluo 68. Sem aumento indevido da métrica principal de tarifas ferroviárias.

Validação isolada: quatro módulos compilados, seis registros aceitos e cinco casos inválidos rejeitados. Benchmark UX135C do checkpoint `38492016` aprovado; CI do lote atual ainda não concluída.


### FIN18 — Auditoria consolidada e complemento Brumath (21/12/2026)

Checkpoint `c49b626b`: CI Streamlit integral aprovada, quatro shards (3.143 testes executados), comparação visual e benchmark UX135C aprovados; UX149 não aplicável/skipped. Logs confirmam 32/192 relações com tarifa ferroviária escalar bilateral, 3 unilaterais, 157 ausentes e 67/384 slots direcionais com referência. Dos 19 corredores de passe explicitamente mapeados, 13 não têm referência ferroviária escalar nem faixa publicada. Não equivalem a 13 viagens tarifadas.

- [CTBR 201](https://www.ctbr67.fr/wp-content/uploads/2026/08/67R201.pdf) Brumath Hôtel de ville–Hœnheim Gare, ambas as direções. [CTS linha B](https://carto.cts-strasbourg.eu/public-transport/lines/6612/backward/281617) Hœnheim Gare–République (Strasbourg), rede atual; O mapa e [ficha B 2026](https://media.cts-strasbourg.eu/fiches-horaires/lignes/travaux%20avril%202026/FH%20WEB_B.pdf) corroboram as paradas; não presumir que o horário de obras ainda esteja vigente. [CTBR bilhete combinado Fluo+CTS](https://www.ctbr67.fr/tarifs/voyageurs-occasionnels/billet-unitaire/) EUR 3,50/adulto/trecho, EUR 7/casal/trecho, EUR 14/casal ida e volta. Somente os segmentos necessários ao trajeto até Strasbourg; transporte urbano adicional não incluído. Duas referências direcionais estruturadas novas. Agora quatro relações com tarifas compostas e cinco com tarifas diretas de superfície.
- A mesma fonte CTBR especifica transferência em no máximo 1h30 da validação e nova validação a cada embarque. Registros de Benfeld–Obernai e Saverne–Strasbourg complementados; exigir compatibilidade na data. Não confundir o produto combinado EUR 3,50 com o bilhete exclusivamente Fluo de EUR 3.
- Freiburg: RVF mantém na página atual Regio-Elsass EUR 19/adulto e EUR 37/grupo (já catalogados); [comunicado de 26/10/2026](https://www.rvf.de/fileadmin/user_upload/ueber-rvf/presse/2026/rvf_pm_tarifanpassung-2027_hr_final_2.pdf) informa alteração dos bilhetes físicos internos RVF a partir de 01/01/2027. A tarifa de ônibus Colmar–Breisach de EUR 4 aparece em fonte associativa, e o site RVF a descreve para portadores de abono; sem confirmação oficial de tarifa unitária avulsa transfronteiriça completa e zona RVF do trecho, não somar automaticamente preço de dois produtos nem alterar valores 2027.

Relatório `tools/fin18_fare_audit.py`: classificação mutuamente exclusiva por relação: tarifa escalar ferroviária bilateral, alternativa documental bilateral (mesma categoria de evidência em ambos os sentidos), documental parcial, somente candidato de passe, nenhuma evidência. `any_bilateral_documentary` é uma união deduplicada, NÃO um indicador de cotação integral, compatibilidade ou cumprimento da meta ferroviária. Faixas e alternativas modais mantêm as métricas separadas. A fila `rail_scalar_gap_queue` lista precisamente cada sentido faltante, priorizando Paris e depois ausência de evidência, com recorte por base/destino e sem inventar causa de lacuna. Testes isolados de classificação aprovados (4); oito registros de conexão validados, cinco casos inválidos rejeitados. CI do novo HEAD pendente. A métrica escalar permanece 32/192 até nova evidência elegível.

### FIN18 — Reconciliação da coleta externa (21/12/2026)

Entrada recebida para o HEAD `840313e93bcb2ffa82aaa5176e98ed8d83dab780`: fila CSV de 315 sentidos únicos; JSONL de 349 observações e relatório de reconciliação. Validação independente: cada ID de tarefa corresponde exatamente à origem e ao destino da fila original, sem extras ou faltantes; 315 pares direcionais únicos, 30 IDs com múltiplos registros (34 observações adicionais). A classificação de 308 tarefas sem mínimo ferroviário anunciado mais sete com mínimo anunciado é exaustiva e disjunta. Os arquivos recebidos não incluem capturas dinâmicas; não foram incorporados ao catálogo produtivo como se fossem preços verificados.

- SHA-256 da fila CSV: `35a3b04fcaf8553b7e6697657eeaf521dfb6c1b60f27df4df6a269f0e3f9dd27`.
- SHA-256 do JSONL: `893fd24f98ca90841a30afba762bf61e26a11c1962b914518eed733143d28462`.
- SHA-256 da reconciliação JSON: `326d998f1a1c147688146816850b017c4f496bd27540cc5983c4a6bb5becf23e`.

| Lote | Sentidos | Pesquisa individual | Evidência compartilhada sem consulta individual | Não processados | Mínimos ferroviários anunciados (sentidos) |
|---|---:|---:|---:|---:|---:|
| Paris | 12 | 10 | 2 | 0 | 0 |
| Grand Est | 73 | 16 | 41 | 16 | 0 |
| Freiburg | 30 | 6 | 0 | 24 | 2 |
| Basel | 23 | 2 | 17 | 4 | 1 |
| Suíça | 58 | 1 | 30 | 27 | 0 |
| Amsterdam | 29 | 6 | 0 | 23 | 4 |
| Vianden | 30 | 0 | 30 | 0 | 0 |
| Vilas e castelo | 60 | 4 | 56 | 0 | 0 |
| **Total** | **315** | **45** | **176** | **94** | **7** |

**Triagem para admissão.** 21 observações marcadas `found` correspondem a 13 IDs distintos (14 mínimos de calendário comercial secundário em sete sentidos; cinco registros de superfície, dois passes, um ID compartilhado pelas duas últimas categorias). Nenhuma nova observação de tarifa normal ferroviária para adulto sem desconto comprovada. Não converter mínimo anunciado em tarifa integral, nem duplicar para dois adultos ou usar no ranking/orçamento. Os links Omio abaixo foram consultados, mas seu conteúdo dinâmico/histórico não permite reproduzir com segurança todas as células recebidas. A fonte secundária não satisfaz o contrato oficial SNCF Connect de `fin18_calendar_references`; não flexibilizar o validador apenas para elevar cobertura. Datas de fim de ano tampouco representam outubro–dezembro de 2027.

| ID | Sentido | Mínimos relatados, EUR/pessoa/ida (não admitidos) | Fonte secundária |
|---|---|---|---|
| 112 | Freiburg→Strasbourg | 26/12/2026: 31; 03/01/2027: 22 | [Omio](https://www.omio.fr/voyage/fribourg-en-brisgau/strasbourg-rmnyr) |
| 113 | Strasbourg→Freiburg | 26/12/2026: 21; 03/01/2027: 20 | [Omio](https://www.omio.fr/voyage/strasbourg/fribourg-en-brisgau-tpbtm) |
| 129 | Metz→Basel | 26/12/2026: 40; 27/12/2026: 49 | [Omio](https://www.omio.fr/voyage/metz/bale) |
| 208 | Colmar→Amsterdam | 26/12/2026: 135; 03/01/2027: 282 | [Omio](https://www.omio.fr/voyage/colmar/amsterdam) |
| 211 | Amsterdam→Metz | 27/12/2026: 258; 02/01/2027: 323 | [Omio](https://www.omio.fr/voyage/amsterdam/metz-digjf) |
| 214 | Mulhouse→Amsterdam | 23/12/2026: 272; 26/12/2026: 306 | [Omio](https://www.omio.fr/voyage/mulhouse/amsterdam) |
| 223 | Amsterdam→Strasbourg | 02/01/2027: 315; 09/01/2027: 108 | [Omio](https://www.omio.fr/voyage/amsterdam/strasbourg) |

Reconsulta das páginas oficiais SNCF Connect para Colmar→Amsterdam, Mulhouse→Amsterdam, Amsterdam→Metz, Amsterdam→Strasbourg e Metz→Basel mostrou horários sem calendário tarifário datado recuperável. A [página DB](https://www.bahn.de/reisen/view/verbindung/freiburg/strassburg.shtml) corrobora a observação anterior do mínimo EUR 33,60 em 29/12/2026, não os valores/condições Omio nem o sentido inverso. Nenhum desses resultados cria novo escalar.

**Alternativas e passes verificados por fonte primária:**
- 278/279 Colmar↔Riquewihr: [tarifa Fluo](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-lignes-routieres-Fluo68/billet-unitaire) EUR 4 e [linha 816](https://services.fluo.grandest.fr/fr/schedules/line/30671), já estruturados nos dois sentidos.
- 294/295 Sélestat↔Haut-Koenigsbourg: [navette 500](https://www.haut-koenigsbourg.fr/infos-pratiques/la-navette-du-haut-koenigsbourg-l500/) EUR 3 por trecho, dinheiro e calendário publicado até 03/01/2027; ambos os sentidos já estruturados. Não estender a 2027 inteiro.
- 132 Saint-Louis→Basel: o [guia geral Distribus](https://www.distribus.com/se-deplacer/se-rendre-en-suisse) ainda exibe EUR 3,30, desatualizado. O [comunicado oficial de 17/11/2026](https://www.distribus.com/actualites/evolution-des-tarifs-des-transports-suisses-compter-du-13-decembre-2026) confirma reajuste em 13/12/2026 a EUR 3,80 e a [ficha específica do título](https://www.distribus.com/titres-de-transport/ticket-inflex) mostra EUR 3,80. A [TNW](https://www.tnw.ch/tickets-preise/grenzueberschreitende-angebote/angebote-ch-f/tarif-inlfex-basel-saint-louis) confirma EUR 3,80 no mercado FR e CHF 3,60 no CH, válidos para ambos os sentidos na linha 3. Manter catálogo e rejeitar EUR 3,30 como preço atual; não criar alternativa duplicada.
- 097 Freiburg→Colmar: [Regio-Elsass RVF](https://www.rvf.de/fahrkarten/einzel-und-tageskarten/regio-elsass-ticket) confirma EUR 37/grupo até cinco pessoas e EUR 19 individual, 24h; já catalogados e mapeados em Colmar–Freiburg. Não afirmar compra na França nem tarifa unitária por sentido.
- 132 adicional: [Tri-Régio TER](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-transfrontaliers/tickets-tri-regio) publica mini EUR 10,70 e integral EUR 22,30, já identificados como canal TER. O comunicado Distribus acima publica mini EUR 13,40 e integral EUR 27,90 naquele canal. Não confundir os canais, nem afirmar que os valores TER estão reserváveis ou confirmados no outono de 2027; requer nova verificação de venda/validade antes de uso financeiro.

**Próxima pesquisa.** A reconciliação de IDs não é pesquisa tarifária. 270 sentidos não tiveram consulta individual, dos quais 94 nem evidência compartilhada; priorizar os 94 e os sete mínimos secundários para validação com operador, sem perder os demais. Os 116 trechos parciais permanecem apenas pistas de itinerário (não somar tarifas de rede/trecho para fabricar preço de ponta a ponta). A classificação da ausência dos 308 mínimos é: 63 condições insuficientes, sete sem preço, 94 não processados, cinco endpoints ambíguos, um passe sem escalar, 17 conflitos, cinco alternativas sem escalar e 116 trechos parciais. IDs prefixados FIN18- dos 94 não processados: 023–024, 027–028, 031–042, 086–095, 098–101, 104–111, 114–115, 118–119, 124–125, 139–140, 143–144, 147–148, 151–152, 155–156, 161–162, 165–177, 179–180, 197–206, 209–210, 213, 215–222, 224–225.

**Resultado da importação:** zero novas tarifas escalares e zero novas alternativas/passes produtivos. Preservada a cobertura do HEAD anterior: 32/192 bilateral ferroviária (16,7%), 3 unilateral, 157 ausentes; 67/384 slots (17,4%), 315 sentidos únicos ainda faltantes. União documental bilateral 38/192 (19,8%), distinta da meta escalar. Nenhuma alteração no código, catálogo, ranking, plano oficial ou orçamento. CI integral, visual de comparação e benchmark UX135C do HEAD de entrada `840313e9` concluídos com sucesso; UX149 skipped. A nova revisão documental requer confirmação do CI correspondente.

### FIN18 — Segunda coleta externa, revisão e admissão de alternativas (21/12/2026)

Recebidos `FIN18_resultados(1).jsonl` (610 registros), `FIN18_reconciliacao.md` e `FIN18_handoff.md`. Apesar de solicitada a fila prioritária de 101, a entrega cobre os mesmos 315 sentidos originais. Conferidos todos os IDs e origens/destinos contra os CSVs: 315/315, zero extras, ausências ou divergências. SHA-256 dos três arquivos respectivamente: `9a8be4c590662d2e6a251ee1e81831351c5b8b3568b656d71bef401fa514dbd7`, `aa2c03bc17d505b9ef35e169a6ea0fc71de4978e4606367a24043edcb9c4e203`, `8b4f41b516e3cb82f010a1893403ea87b69f7c9b3e017c0b5244553898187a67`. 363 observações apontam para arquivos de captura que não foram entregues; não confundir caminhos com capturas verificadas. A revisão de admissão foi feita nas fontes públicas.

| Classificação exclusiva | 315 sentidos | 101 prioritários |
|---|---:|---:|
| Escalar ferroviário encontrado | 0 | 0 |
| Alternativas não ferroviárias / produto ida e volta | 18 | 0 |
| Somente passes | 99 | 2 |
| Sem preço encontrado (falha técnica, primeiro registro) | 179 | 95 |
| Sem preço encontrado (condições insuficientes, primeiro registro) | 19 | 4 |

Falhas técnicas relatadas em SNCF, DB, SBB, Omio etc. não provam ausência de serviço ou de tarifa. Nenhum preço Kombo de marketing sem data foi promovido a escalar, nenhum segmento parcial foi transformado em viagem completa. As 14 observações Omio da rodada anterior permanecem referências secundárias não admitidas.

**Admissão seletiva, duas novas relações bilaterais em `fin18_surface_connections`:**

| IDs | Relação | Cadeia | Adulto/trecho | Casal/trecho |
|---|---|---|---:|---:|
| 272/273 | Châtenois ↔ Haut-Koenigsbourg | 510 + 500 em Sélestat Gare | EUR 3 | EUR 6 |
| 304/305 | Rouffach ↔ Riquewihr | 830 + 816 em Colmar Gare SNCF | EUR 4 | EUR 8 |

- [Ficha 510 bilateral](https://img-scoop-cms.airweb.fr/uploads/sites/49/Ligne-510-fluo-grand-est-1.pdf), [ficha 500 bilateral](https://www.haut-koenigsbourg.fr/media/gduhsbbx/chateau-haut-koenigsbourg-ligne-500-fh-2026-web.pdf), [guia Fluo 67](https://storage.googleapis.com/is-wp-130-prod/uploads-prod/2026/03/guide-des-tarifs-fluo67-mars2026.pdf): tarifa EUR 3 e validade 1h30 com transferência. Exemplo de sábado dentro da janela: 510 Châtenois 09:02–Sélestat 09:08, 500 09:25–castelo 09:55; volta 500 12:35–13:05 e 510 13:22–13:28. O [castelo](https://www.haut-koenigsbourg.fr/infos-pratiques/la-navette-du-haut-koenigsbourg-l500/) confirma preço e dinheiro na navette; linha 500 sazonal até 03/01/2027, 510 sem domingo. Não garantir o horário/serviço 2027.
- [Ficha 830](https://www.cc-paysderouffach-vignobles-chateaux.fr/wp-content/uploads/2026/09/830.pdf), [816 Colmar→Riquewihr](https://services.fluo.grandest.fr/en/schedules/line/30671?direction=RETURN) e [Riquewihr→Colmar](https://services.fluo.grandest.fr/fr/schedules/line/30671) têm paradas e cadeia explicitamente mapeadas. [Tarifa Fluo](https://www.fluo.grandest.fr/cars-fluo/) EUR 4; [CGV regional, p.3](https://storage.googleapis.com/is-wp-130-prod/uploads-prod/2026/01/27012026_CGV.pdf#page=3) cobre transferências dentro de 4h com nova validação. Confirmar horários efetivamente compatíveis, dias comuns e prazo de validade; a ficha 830 não lista domingo. Não afirmar que ida e volta se enquadram no mesmo bilhete.
- Contrato de conexão preservado: novos pares de escopo explícito, URL direcional 816 verificada no sentido correspondente (não reutilizar evidência de ida para volta); nenhum valor escalar, inclusão no orçamento ou compatibilidade de serviço. 12 registros de conexão (6 relações), antes 8 (4). Testes ajustados a valores exatos, direção/fonte e rejeição de registros incompatíveis.

**Outras 14 direções com alternativas:** 11 já têm evidência correspondente no catálogo (Benfeld/Obernai, Colmar/Rouffach, Saint-Louis→Basel Inflex, Thionville/Vianden, Colmar/Riquewihr, Sélestat/castelo). O adicional Zone 10 EUR 5,70 permite conexão TNW, mas não foi admitido como rota integral até Basel SBB sem especificar serviços e transferências. Colmar↔Freiburg (096/097) tem hipótese mais forte: [turismo Breisach](https://www.tourismus.breisach.de/_Resources/Persistent/a3908074c3b9deba4d9a8817066fc7bebf1d7501/Fahrplan%20-%20Timetable_Bus%20Breisach%20-%20Colmar.pdf) explicita EUR 4 por trecho do 826 (horário sujeito a alteração desde 01/12/2026); Fluo [826 ida](https://services.fluo.grandest.fr/fr/schedules/line/30680) e [volta](https://services.fluo.grandest.fr/fr/schedules/line/30680?direction=RETURN) corroboram paradas. [RVF](https://www.rvf.de/fahrkarten/einzel-und-tageskarten/einzelfahrschein) EUR 6,90 classe de preço 3, [mapa](https://www.rvf.de/fileadmin/user_upload/fahrtinfo/karten/tarifzonenplaene/rvf_25_tarifzonenplan_mit_uebereich_web.pdf) A/B/C, [DB Regio](https://regional.bahn.de/regionen/baden-wuerttemberg/ueb/partner/netz-breisgau-ost-west) confirma corredor. EUR 10,90 é soma de dois títulos independentes, não tarifa única; comprovar vigência específica do título 826 e estruturar preços por segmento antes de admitir a composição. RVF [tabela janeiro 2027](https://www.rvf.de/fileadmin/user_upload/fahrtinfo/tarife/rvf_27_tarifuebersicht_web_b.pdf) não autoriza extrapolar a soma. Vianden→Metz (241), [CFL Lorraine 1 jour](https://www.cfl.lu/fr-fr/ticket/international/france/lorraine-1-jour-(2)), EUR 17,80 ida e volta no mesmo dia a partir de gare luxemburguesa, não admite dividir por dois ou transferir ao sentido francês; manter como pista de produto de ida/volta separado.

**Passes.** Dois corredores candidatos explícitos adicionais: Rouffach–Freiburg (104/105) via 830 e 826, [Regio-Elsass RVF](https://www.rvf.de/fahrkarten/einzel-und-tageskarten/regio-elsass-ticket), cobertura de ônibus Fluo Haut-Rhin e rede RVF EUR 19/adulto ou EUR 37/grupo; Mulhouse–Freiburg, [TER Dual](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-transfrontaliers/tickets-Dual) e [RVF Dual](https://www.rvf.de/fr/fahrkarten/einzel-und-tageskarten/dual-fahrkarte), já existia candidato no produtor LOG01D, agora explícito também na auditoria. Não admitir Dual 2 família TER como elegível a casal sem crianças; manter versões/canais separados. 21 mapeamentos geográficos explícitos, antes 19. Passes só evidência de pesquisa, não preço por trecho ou prova de elegibilidade/disponibilidade na origem. Outros candidatos genéricos não importados em massa. [FAQ TER](https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-regionaux/pass-groupe-week-end) afirma validade do Pass Groupe Week-End para Basel/Luxemburgo, enquanto [autoridade Fluo](https://www.fluo.grandest.fr/actualites/pass-groupe-week-end/) exclui linhas internacionais. Conservar como candidato com conflito documentado, não confirmar cobertura de serviço. Para Paris, passe EUR 40/grupo no TER elegível com reserva gratuita limitada (não TGV); verificar itinerário completo e reserva, não considerar simples passagem garantida.

**Resultado:** 4 novos sentidos de conexão, 2 novos mapeamentos de passes, zero novos escalares. Cobertura ferroviária segue 32/192 (16,7%); união documental bilateral deve passar de 38 para 40/192 (20,8%) pois as duas relações novas estavam sem evidência na fila original; confirmar no audit/CI. Não alterar orçamento, ranking ou plano oficial. CI anterior `0b5f3526` aprovado (benchmark, validação integral e visual de comparação, UX149 skipped). Validação isolada deste lote: compilação dos módulos, 12 conexões e 21 corredores validados pelo contrato real, 13 mutações inválidas rejeitadas. CI integral do novo commit a executar.


### FIN18 — Consulta direta TER Grand Est (21/12/2026)

O mecanismo oficial de venda regional foi aberto e consultado diretamente, sem cartão de redução, para dois adultos. Expandiu-se o detalhe de cada oferta, identificando `Tarif Normal`, dois adultos, segunda classe, operador SNCF Voyageurs, horários e números dos trens. Não houve seleção de produto para compra, reserva ou pagamento. A observação é datada, não uma promessa de disponibilidade nem um valor aplicável a qualquer dia do outono de 2027. O sistema exibiu preços promocionais em algumas ofertas; admitiu-se somente o valor normal explicitamente detalhado.

| IDs | Sentido | Data da viagem | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---|---|---:|---:|
| 015 | Barr → Colmar | 21/12/2026 | 16:33–17:21 | 831714, 96229 | EUR 10,40 | EUR 20,80 |
| 016 | Colmar → Barr | 09/01/2027 | 17:33–18:12 | 832322, 831759 | EUR 10,40 | EUR 20,80 |
| 043 | Benfeld → Colmar | 09/01/2027 | 13:35–14:21 | 832049, 96221 | EUR 10,20 | EUR 20,40 |
| 044 | Colmar → Benfeld | 09/01/2027 | 21:30–21:50 | 832348 | EUR 10,20 | EUR 20,40 |
| 047 | Brumath → Colmar | 09/01/2027 | 09:29–10:21 | 835037, 96215 | EUR 19,10 | EUR 38,20 |
| 048 | Colmar → Brumath | 09/01/2027 | 09:06–10:00 | 96214, 830320 | EUR 19,10 | EUR 38,20 |

Os URLs exatos de consulta constam em `fin18_ter_regular_directions`. São parâmetros de pesquisa do site, potencialmente efêmeros; a evidência foi verificada na interface, não há captura de tela persistida neste lote. A quantidade original é dois adultos e o valor original é o total para dois; preservar ambos, não multiplicar o preço novamente. O produtor direcional LOG01D usa o tipo existente `observed_regular`, mantendo título integral e separando esta evidência das referências SNCF Connect calendar-from e dos bilhetes segmentados FIN11A. A indicação `valid_for_2027=false` significa ausência de validação anual/da janela oficial, não nega a oferta datada em janeiro. Nenhum valor oficial, ranking, plano ou orçamento foi alterado.

Consultas de páginas SNCF Connect para Barr/Obernai, Barr/Colmar, Benfeld/Colmar, Brumath/Colmar, Rouffach/Strasbourg não forneceram mínimo tarifário correspondente nas páginas amostradas. Os resultados indexados de buscas específicas para Paris retornaram outras relações, portanto não foram admitidos. Os [CGV TER Grand Est de outubro 2026](https://mmt.vsct.fr/sites/default/files/swt/CGRE/2026-10/V42_Template%20national%20-%2027102026_CGV%20et%20transport%20TER%20GE.pdf#page=23) publicam fórmula e coeficientes tarifários por distância ferroviária tarifária, mas não foi encontrada matriz de distâncias tarifárias origem-destino que permita derivar preço seguro em escala — não substituir por distâncias rodoviárias, em linha reta ou estimadas. A busca oficial TER é a via de maior retorno para próximas relações regionais, priorizando Obernai, Haguenau, Rouffach, Saverne e Belfort; Paris permanece prioritário porém pode exigir SNCF Connect/TGV em vez do buscador regional.

A meta de 90% é indicativa, não critério para admitir preços sem evidência. Notas de método: as observações em 09/01/2027 são amostra de sábado, não comprovação de uma ida e volta compatível no mesmo dia (Benfeld/Colmar e Brumath/Colmar incluem horários que não correspondem necessariamente a uma excursão com retorno); Barr usa datas diferentes. Cobertura projetada após admissão: 35/192 bilateral escalar (18,2%), 73/384 slots (19,0%), 309 sentidos únicos sem escalar; união documental bilateral 43/192 (22,4%). Confirmar em CI/auditoria.


### FIN18 — Ampliação do lote TER (21/12/2026)

Cinco observações adicionais de tarifa normal, quatro sentidos distintos, para sábado 09/01/2027, dois adultos sem cartão, segunda classe e bilhete integral. A consulta mostrou uma diferença importante de preço conforme o caminho mesmo dentro de `Tarif Normal`; não inferir que todo serviço na mesma relação custa o mesmo.

| IDs | Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---|---:|---:|
| 058 | Haguenau → Colmar | 09:23–10:55 | 830635, 832343 | EUR 22,00 | EUR 44,00 |
| 057 | Colmar → Haguenau | 09:31–10:50 | 832314, 832912 | EUR 22,00 | EUR 44,00 |
| 059 | Colmar → Obernai | 09:31–10:59 | 832314, 831644 | EUR 20,90 | EUR 41,80 |
| 060 | Obernai → Colmar | 10:01–10:55 | 831746, 832343 | EUR 11,60 | EUR 23,20 |
| 059 | Colmar → Obernai | 10:33–11:28 | 832304, 831751 | EUR 11,60 | EUR 23,20 |

Onze observações efetivas / dez sentidos / cinco pares bilaterais no lote TER acumulado. O resultado anterior da correção do teste (commit `3af8ebaf`) passou validação integral, benchmark e QA visual de comparação; UX149 skipped. A auditoria daquele commit confirmou 32/192 escalar bilateral, 67/384 slots, 40/192 bilateral documental e 21 corredores candidatos. Com os dez novos sentidos, a projeção é 37/192 escalar bilateral (19,3%) e 77/384 slots (20,1%), 305 sentidos únicos ainda ausentes; união bilateral documental 45/192 (23,4%). Aguardando confirmação do CI no novo HEAD. Não elevar cobertura por repetições do mesmo sentido.


### FIN18 — TER, lote regional adicional (21/12/2026)

Oito novas consultas de tarifa normal (quatro pares), sábado 09/01/2027, grupo de dois adultos sem cartão, segunda classe, SNCF Voyageurs. Nos cartões com promoção, abriu-se o detalhe e considerou-se somente Tarif Normal.

| IDs | Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---|---:|---:|
| 017 | Barr → Obernai | 09:16–09:27 | 831749 | EUR 3,20 | EUR 6,40 |
| 018 | Obernai → Barr | 09:01–09:11 | 831640 | EUR 3,20 | EUR 6,40 |
| 080 | Obernai → Sélestat | 10:01–10:33 | 831746 | EUR 6,60 | EUR 13,20 |
| 081 | Sélestat → Obernai | 10:52–11:28 | 831751 | EUR 6,60 | EUR 13,20 |
| 084 | Rouffach → Strasbourg | 09:23–10:09 | 832314 | EUR 18,00 | EUR 36,00 |
| 085 | Strasbourg → Rouffach | 09:21–10:05 | 832305 | EUR 18,00 | EUR 36,00 |
| 065 | Saverne → Colmar | 09:15–10:21 | 835037, 96215 | EUR 24,70 | EUR 49,40 |
| 064 | Colmar → Saverne | 09:06–10:14 | 96214, 830320 | EUR 24,70 | EUR 49,40 |

As ofertas de ida e volta foram consultadas separadamente; horários não constituem roteiro de excursão validado. Acumulado TER: 19 observações, 18 sentidos únicos, nove pares bilaterais. Projeção da cobertura escalar bilateral: 41/192 (21,4%); 85/384 slots (22,1%), 297 sentidos únicos ainda sem escalar. União documental bilateral projetada 49/192 (25,5%). Próxima prioridade: conexões de Obernai e Belfort com outras bases; Paris com serviço apropriado não coberto pelo TER regional. Sem alteração de plano, ranking ou orçamento.

CI do HEAD de entrada `a3b45bb9` aprovado para validação integral, benchmark e visual de comparação (UX149 skipped). Auditoria confirmada: 37/192 bilateral escalar, 77/384 slots, 45/192 bilateral documental. O novo lote foi compilado e verificado isoladamente: 19 observações, 18 sentidos, 12 mutações rejeitadas; validação integral pendente no novo commit.


### FIN18 — TER, Obernai e Belfort (21/12/2026)

Oito ofertas integrais verificadas em SNCF TER Grand Est, sábado 09/01/2027, tarifa Normal de segunda classe para dois adultos sem desconto. Belfort-Ville (não a estação TGV). Cada conexão usa dois trens Fluo e o cartão indicou Billet direct (bilhete integral).

| IDs | Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---|---:|---:|
| 049 | Brumath → Obernai | 09:47–10:59 | 832013, 831644 | EUR 11,80 | EUR 23,60 |
| 050 | Obernai → Brumath | 09:30–10:30 | 831749, 835036 | EUR 11,80 | EUR 23,60 |
| 025 | Belfort → Colmar | 10:04–11:04 | 830449, 96220 | EUR 20,40 | EUR 40,80 |
| 026 | Colmar → Belfort | 10:34–11:59 | 831411, 830440 | EUR 20,40 | EUR 40,80 |
| 069 | Obernai → Haguenau | 09:30–10:50 | 831749, 832912 | EUR 15,00 | EUR 30,00 |
| 068 | Haguenau → Obernai | 09:42–10:59 | 830519, 831644 | EUR 15,00 | EUR 30,00 |
| 035 | Belfort → Saint-Louis | 10:04–11:00 | 830449, 96215 | EUR 17,80 | EUR 35,60 |
| 036 | Saint-Louis → Belfort | 10:47–11:59 | 96112, 830440 | EUR 17,80 | EUR 35,60 |

Acumulado: 27 observações, 26 sentidos únicos, 13 pares bilaterais. O CI anterior (HEAD b64fea6b) passou validação integral, benchmark e QA visual de comparação; UX149 skipped. Auditoria confirmou 41/192 relações escalares bilaterais, 85/384 slots e 49/192 relações documentais bilaterais. Novo lote acrescenta quatro pares geográficos (cinco relações de escopo, pois Colmar e Belfort são tanto base quanto destino); aferir contagem final no CI, sem duplicar registros. Horários observados independentemente; não equivalem a ida e volta compatível nem a oferta de outubro–dezembro de 2027. Sem mudança de plano, ranking ou orçamento.


### FIN18 — TER, lote suplementar Obernai e Belfort (21/12/2026)

Oito ofertas observadas separadamente para 09/01/2027, bilhete integral, segunda classe, dois adultos sem cartão, SNCF Voyageurs, estação Belfort-Ville.

| Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---:|---:|
| Obernai → Rouffach | 10:01–11:04 | 831746, 832343 | EUR 14,00 | EUR 28,00 |
| Rouffach → Obernai | 10:24–11:28 | 832304, 831751 | EUR 14,00 | EUR 28,00 |
| Belfort → Sélestat | 10:04–11:17 | 830449, 96220 | EUR 25,10 | EUR 50,20 |
| Sélestat → Belfort | 10:11–11:59 | 96215, 830440 | EUR 25,10 | EUR 50,20 |
| Obernai → Saverne | 09:30–10:44 | 831749, 835036 | EUR 17,20 | EUR 34,40 |
| Saverne → Obernai | 09:19–10:59 | 832013, 831644 | EUR 17,20 | EUR 34,40 |
| Belfort → Rouffach | 10:04–11:24 | 830449, 832342 | EUR 18,10 | EUR 36,20 |
| Rouffach → Belfort | 10:44–11:59 | 831411, 830440 | EUR 18,10 | EUR 36,20 |

Acumulado TER: 35 observações, 34 sentidos únicos, 17 pares geográficos bilaterais. Nenhum horário comprova por si só uma excursão de ida e volta; preços não confirmam outubro–dezembro de 2027. Nenhuma mudança de plano, ranking ou orçamento. A cobertura global será recalculada pelo CI; não somar ofertas repetidas como novos sentidos. 

CI integral do HEAD de entrada `4d7444ab` aprovado, incluindo o teste TER, benchmark e visual de comparação. Auditoria confirmou 46/192 relações escalares bilaterais (24,0%), 95/384 slots e 54/192 documentais bilaterais (28,1%). Projeção pós-lote: 50/192 escalares bilaterais e 58/192 documentais bilaterais, sujeita à auditoria integral. Validação isolada do lote: 35 observações, 34 sentidos, 11 mutações rejeitadas.


### FIN18 — TER, ligações adicionais das bases (21/12/2026)

Oito ofertas integrais verificadas na SNCF TER Grand Est, 09/01/2027, tarifa normal, segunda classe, dois adultos sem desconto. Belfort-Ville; todos os segmentos Fluo. Em Obernai–Mulhouse e Obernai–Saint-Louis havia serviços mais caros no mesmo dia; os valores abaixo referem-se aos serviços identificados.

| Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---:|---:|
| Obernai → Mulhouse | 10:01–11:25 | 831746, 832343 | EUR 19,60 | EUR 39,20 |
| Mulhouse → Obernai | 10:05–11:28 | 832304, 831751 | EUR 19,60 | EUR 39,20 |
| Belfort → Benfeld | 10:04–12:18 | 830449, 832342, 832018 | EUR 27,90 | EUR 55,80 |
| Benfeld → Belfort | 09:36–11:59 | 832045, 96215, 830440 | EUR 27,90 | EUR 55,80 |
| Obernai → Saint-Louis | 10:01–12:00 | 831746, 96217 | EUR 25,20 | EUR 50,40 |
| Saint-Louis → Obernai | 09:30–11:28 | 96218, 831751 | EUR 25,20 | EUR 50,40 |
| Belfort → Saverne | 10:04–12:12 | 830449, 96220, 830322 | EUR 39,90 | EUR 79,80 |
| Saverne → Belfort | 09:15–11:59 | 835037, 96215, 830440 | EUR 39,90 | EUR 79,80 |

Belfort-Ville → Barr (FIN18-014) foi pesquisado para a mesma data e perfil; a página mostrou itinerários, todos marcados “Non vendu sur ce site” no conjunto apresentado. Não se admitiu preço, nem se concluiu inexistência de serviço. O sentido inverso permanece pendente. Acumulado TER: 43 observações, 42 sentidos únicos, 21 pares geográficos bilaterais. CI integral anterior `f4c833a` aprovado, com auditoria de 50/192 relações escalares bilaterais, 103/384 slots, 58/192 bilaterais documentais. Projeção após lote: 54/192 escalares bilaterais e 62/192 documentais bilaterais (a confirmar). Horários independentes não garantem excursão válida; não confirmar outubro–dezembro de 2027. Sem alterações ao plano, ranking ou orçamento.

Validação isolada: 43 observações, 42 sentidos, 11 mutações inválidas rejeitadas. Fonte da consulta sem oferta Belfort–Barr: https://www.ter.sncf.com/grand-est/offers?search=N4Ig9gTglg5lB2BJAJiAXCAHAdgIyYBYAGIgJhABpxo550QAhAUwBsAzSAFwFoA1KFiyaVqsBIgDOAZU5gADgAUWAQwDGwtJwgBXJlWRMJnBMuNgkqDDlK4CpAthEGjJs3QwNlECE8PH4plDmkjLySmoaWrpUcsoSEkzwMEwQEugA2qBQliAAzKq5AJxEqgCsAGzcbNjlBNwEbOrcAEbYRGzcpG2YhaTI2KWYqs0iysno8NqCVKpeyFLazRKq0M0pE1MsM3MASkxw5gAqNBDKALYbggC%2BFFk5XQOFeMrcquXIlQRMRC%2BFs6TcIhffp4XBsIj5UbjNCTaYgWYQeaLZardYwzbbRF7A7wY6wU4XdHXAC6%2BiYsQgnG0ECYABFTBpcNhCoUCJhcOUSFyqFAJIgzmcmMgoAzaeSvFSaeg2MoWAkYjSAG5BbQSACqEBY9AA9DBTvBkNw-CArkA


### FIN18 — TER, recuperação da lacuna Barr–Belfort (21/12/2026)

Duas ofertas observadas separadamente em 09/01/2027; bilhete integral, segunda classe, dois adultos sem cartão, tarifa normal reembolsável exibida individualmente. O sentido Belfort-Ville → Barr antes sem preço foi localizado em outra janela horária. Nenhuma compra realizada.

| Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---:|---:|
| Barr → Belfort-Ville | 14:14–16:59 | 831750, 96223, 830422 | EUR 28,10 | EUR 56,20 |
| Belfort-Ville → Barr | 17:06–19:10 | 830439, 832344, 831761 | EUR 28,10 | EUR 56,20 |

Acumulado TER: 45 observações, 44 sentidos únicos, 22 pares geográficos bilaterais. Os horários independentes não caracterizam excursão de ida e volta viável nem confirmação para outubro–dezembro de 2027. Sem alterações de plano, ranking ou orçamento. CI do HEAD anterior 0a62e8c aprovado (validação Streamlit, benchmark e QA visual de comparação; UX149 skipped); nova auditoria integral pendente.


### FIN18 — TER, cobertura Haguenau–Belfort (21/12/2026)

Duas ofertas comerciais de 09/01/2027, pesquisadas separadamente, SNCF Voyageurs, bilhete integral, segunda classe, dois adultos sem cartão. Tarifa Normal reembolsável exibida separadamente por viajante; nenhuma compra realizada.

| Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---:|---:|
| Haguenau → Belfort-Ville | 11:10–13:52 | 830637, 96219, 830416 | EUR 38,30 | EUR 76,60 |
| Belfort-Ville → Haguenau | 17:06–19:57 | 830439, 832344, 832940 | EUR 38,30 | EUR 76,60 |

Acumulado TER: 47 observações, 46 sentidos únicos, 23 pares geográficos bilaterais. CI do HEAD anterior 747a89e aprovado (validação, benchmark e visual de comparação; UX149 skipped). Aguardar CI e nova auditoria integral. Não confirma compatibilidade de excursão ou outubro–dezembro de 2027; orçamento e plano inalterados.


### FIN18 — TER, cobertura Brumath–Belfort (21/12/2026)

Duas ofertas comerciais de 09/01/2027, pesquisadas separadamente, SNCF Voyageurs, bilhete integral, segunda classe, dois adultos sem cartão. Tarifa Normal reembolsável exibida separadamente por viajante; nenhuma compra realizada.

| Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---:|---:|
| Belfort-Ville → Brumath | 17:06–18:58 | 830439, 96234, 830328 | EUR 35,90 | EUR 71,80 |
| Brumath → Belfort-Ville | 14:30–16:59 | 835041, 96223, 830422 | EUR 35,90 | EUR 71,80 |

Acumulado TER: 49 observações, 48 sentidos únicos, 24 pares geográficos bilaterais. CI do HEAD anterior be90f68: benchmark aprovado, visual comparison e validação Streamlit em andamento; UX149 skipped. Aguardar nova auditoria integral. Não confirma compatibilidade de excursão ou outubro–dezembro de 2027; orçamento e plano inalterados.


### FIN18 — TER, cobertura Saint-Louis–Colmar (21/12/2026)

Duas ofertas comerciais de 09/01/2027, pesquisadas separadamente, SNCF Voyageurs, segunda classe, dois adultos sem cartão. Tarifa Normal reembolsável exibida por viajante e conferida no resumo; nenhuma compra realizada. Promoções P'tits prix de EUR 6 por adulto não foram admitidas como tarifa normal.

| Sentido | Horário local | Trens Fluo | Adulto | Casal |
|---|---|---|---:|---:|
| Saint-Louis → Colmar | 17:30–18:04 | 96234 | EUR 16,30 | EUR 32,60 |
| Colmar → Saint-Louis | 13:23–14:00 | 96277 | EUR 16,30 | EUR 32,60 |

Acumulado TER: 51 observações, 50 sentidos únicos, 25 pares geográficos bilaterais. O catálogo anterior tinha mínimo anunciado apenas Colmar → Saint-Louis; a nova evidência reforça esse sentido e preenche o inverso. CI de entrada 7931a38 aprovado (validação Streamlit, benchmark e visual de comparação; UX149 skipped); nova auditoria integral pendente. Horários independentes não configuram excursão; não confirma outubro–dezembro de 2027. Plano e orçamento inalterados.


### FIN18 — TER, lote Lorraine e Belfort (21/12/2026)

Doze sentidos pesquisados em seis pares para sábado 09/01/2027; dez ofertas admitidas. Segunda classe, dois adultos sem cartão, tarifa normal reembolsável, exibida individualmente nos detalhes da oferta SNCF Voyageurs; apenas itinerários Fluo e bilhete integral. A extensão de estações admite os rótulos observados Metz e Thionville, mantendo os demais critérios de validação.

| Sentido | Horário local | Trens Fluo | Adulto EUR | Casal EUR |
|---|---|---|---:|---:|
| Metz → Obernai | 09:41–11:59 | 830321, 831748 | 38,00 | 76,00 |
| Obernai → Metz | 13:31–16:11 | 831753, 835038, 834382 | 38,00 | 76,00 |
| Belfort-Ville → Obernai | 17:06–19:26 | 830439, 832344, 831761 | 29,20 | 58,40 |
| Obernai → Belfort-Ville | 16:00–18:31 | 831752, 832349, 830426 | 29,20 | 58,40 |
| Colmar → Thionville | 18:06–20:56 | 96234, 830328, 88583 | 48,10 | 96,20 |
| Thionville → Colmar | 15:04–17:56 | 88608, 830323, 832313 | 48,10 | 96,20 |
| Metz → Belfort-Ville | 15:42–20:10 | 830323, 96233, 830432 | 57,40 | 114,80 |
| Belfort-Ville → Metz | 17:06–20:17 | 830439, 96234, 830328 | 57,40 | 114,80 |
| Obernai → Thionville | 17:31–20:56 | 831757, 830328, 88583 | 42,50 | 85,00 |
| Thionville → Obernai | 15:04–17:59 | 88608, 830323, 831756 | 42,50 | 85,00 |

Thionville ↔ Belfort-Ville: itinerários mistos exibidos, sem oferta comercializável na janela pesquisada (inclusive janela anterior no sentido Belfort → Thionville); não admitir preço nem concluir inexistência de serviço. Metz–Belfort também mostrou ofertas com MOBIGO mais baratas que as ofertas integralmente Fluo; não admitidas no contrato TER Fluo. Cinco bases menores (Benfeld, Brumath, Rouffach, Barr, Haguenau) foram verificadas no corredor Paris em buscas do índice oficial SNCF Connect: horários encontrados, preços datados não verificados; permanecem lacunas. Acumulado TER: 61 observações, 60 sentidos únicos, 30 pares geográficos bilaterais. Normal e promoções não misturadas. Horários independentes não comprovam excursão; não confirma outubro–dezembro de 2027; plano e orçamento inalterados. Nova auditoria e CI integral pendentes.

Validação isolada do lote: 61 observações, 60 sentidos e sete mutações inválidas rejeitadas. CI integral do HEAD anterior 32e89e2 aprovado (validação Streamlit, benchmark e visual de comparação; UX149 skipped).


### FIN18 — TER, lote de nove pares com Basel SBB (21/12/2026)

18 sentidos pesquisados separadamente para sábado 09/01/2027. SNCF Voyageurs, Fluo, segunda classe, dois adultos sem cartão, tarifa normal reembolsável. Produto único com valor integral do itinerário; a página não exibe o rótulo Billet direct, portanto não se comprova proteção jurídica de conexão. Nenhuma compra realizada. Os horários independentes não comprovam excursão. Oferta Thionville → Basel encontrada por Horaires précédents na busca das 17:00; outras combinações podem ter valores diferentes (inclusive Barr).

| Sentido | Horário local | Trens Fluo | Adulto EUR | Casal EUR |
|---|---|---|---:|---:|
| Belfort-Ville → Basel SBB | 17:06–18:08 | 830439, 96229 | 19,10 | 38,20 |
| Thionville → Basel SBB | 12:05–16:08 | 88524, 830327, 96223 | 59,40 | 118,80 |
| Sélestat → Basel SBB | 17:11–18:08 | 96229 | 21,70 | 43,40 |
| Basel SBB → Belfort-Ville | 15:38–16:59 | 96122, 830422 | 19,10 | 38,20 |
| Basel SBB → Thionville | 14:21–18:56 | 96226, 830326, 88579 | 59,40 | 118,80 |
| Basel SBB → Sélestat | 14:21–15:17 | 96226 | 21,70 | 43,40 |
| Basel SBB → Benfeld | 18:21–19:51 | 96238, 832324 | 25,20 | 50,40 |
| Basel SBB → Brumath | 18:21–19:59 | 96238, 835046 | 33,60 | 67,20 |
| Basel SBB → Rouffach | 18:21–19:22 | 96238, 832324 | 15,20 | 30,40 |
| Benfeld → Basel SBB | 14:36–16:08 | 832051, 96223 | 25,20 | 50,40 |
| Brumath → Basel SBB | 14:30–16:08 | 835041, 96223 | 33,60 | 67,20 |
| Rouffach → Basel SBB | 13:14–14:08 | 831417, 96277 | 15,20 | 30,40 |
| Saverne → Basel SBB | 18:14–20:08 | 835029, 96235 | 37,70 | 75,40 |
| Barr → Basel SBB | 18:14–20:08 | 831756, 96235 | 25,40 | 50,80 |
| Haguenau → Basel SBB | 18:02–20:08 | 832921, 96235 | 36,00 | 72,00 |
| Basel SBB → Saverne | 14:21–16:38 | 96226, 832022 | 37,70 | 75,40 |
| Basel SBB → Barr | 16:21–18:12 | 96262, 831759 | 25,40 | 50,80 |
| Basel SBB → Haguenau | 14:21–16:47 | 96226, 830548 | 36,00 | 72,00 |

Acumulado TER: 79 observações, 78 sentidos únicos, 39 pares geográficos bilaterais. A evidência não confirma outubro–dezembro de 2027, horários compatíveis com o roteiro ou inclusão no orçamento. Freiburg e lacunas de Paris continuam pendentes. Plano e orçamento inalterados; auditoria global e CI integral pendentes.


### FIN18 — Lote ampliado de alternativas regionais (21/12/2026)

Fonte oficial reconfirmada: https://www.ter.sncf.com/grand-est/tarifs-cartes/tarifs-regionaux/pass-groupe-week-end e https://www.ter.sncf.com/grand-est/reseau-fluo . Pass Groupe Week-End: EUR 40 por grupo de 2–5 pessoas por um sábado, domingo ou feriado; viagens ilimitadas nos serviços Fluo elegíveis no Grand Est e de/para Paris Est fora do TGV, reserva gratuita obrigatória nos TER de Paris (sujeita a lotação). Um passe por dia, não por sentido. Compra online; sem garantia de vigência no outono de 2027. Não equivale a tarifa avulsa, cotação, horário, compatibilidade ou disponibilidade de viagem.

Reutilização explícita de evidência do catálogo: 35 relações domésticas com referências Fluo em ambos os sentidos (19 com oferta normal datada em ambos; 16 com pelo menos uma referência indicativa de calendário/legada). Mais 11 bases geograficamente candidatas a Paris Est usando feeder Fluo com referências em ambos os sentidos para Strasbourg e o corredor TER Strasbourg–Paris publicado pelo operador. A marca em calendário não prova todos os segmentos; nenhuma combinação de horários ou reserva foi confirmada. Não ampliar para Châtenois (feeder rodoviário não qualificado) ou Belfort (perímetro regional incerto). Candidatos somente no consumidor de pesquisa existente, sem alteração dos valores escalares, ranking, orçamento, adoção ou itinerário.

| Destino | Novos candidatos |
|---|---|
| colmar | selestat, strasbourg, mulhouse, metz, saverne, saint_louis, benfeld, brumath, barr, haguenau, thionville |
| obernai | colmar, selestat, strasbourg, mulhouse, metz, saverne, saint_louis, brumath, rouffach, barr, haguenau, thionville |
| strasbourg | colmar, selestat, mulhouse, metz, saverne, saint_louis, benfeld, brumath, rouffach, barr, haguenau, thionville |
| paris | colmar, selestat, metz, saverne, saint_louis, benfeld, brumath, rouffach, barr, haguenau, thionville |

21 → 67 relações com candidato regional (+46). CI integral de 26f32b8 aprovado (UX149 skipped); auditoria nesse HEAD: 72/192 ferroviárias bilaterais (37,5%), 2 unilaterais, 118 sem escalar; 80/192 bilaterais incluindo alternativas (41,7%); 5 pass-only e 105 sem evidência. Este lote não aumenta cobertura escalar ou bilateral documental; nova auditoria mostrará apenas a reclassificação de candidatos pass-only. Pesquisa paralela: SNCF Connect não apresentou preços nos calendários de Colmar, Metz, Mulhouse, Strasbourg e Belfort → Freiburg; DB pesquisa Colmar → Freiburg para dois adultos em 09/01/2027 às 09h retornou página access-error/404, sem preço; resultado estático Freiburg → Strasbourg desde EUR 33,60 (29/12/2026, RB/SWE, https://www.bahn.de/reisen/view/verbindung/freiburg/strassburg.shtml) não confirma classe/condições/passageiros, não admitido. Sem nova tarifa avulsa nesta rodada; os bloqueios não significam inexistência de serviço. Próxima rota de pesquisa: ofertas integrais de operadores para sentidos faltantes em Paris/Freiburg e destinos suíços.


### FIN18 — Reconciliação de escopo e verificações complementares (22/12/2026)

Releitura do catálogo no HEAD de entrada: 156 referências de calendário FIN18, 79 observações TER regulares, 40 faixas TGV/OUIGO, 12 tarifas diretas de superfície, 12 conexões de superfície e 67 relações com alternativas regionais. Contagens de registros não equivalem a novas relações. Mantém-se o checkpoint auditado de 72/192 relações escalares bilaterais e 80/192 bilaterais documentais; não se recalculou a auditoria neste lote.

| Corredor/produto | Evidência e decisão |
|---|---|
| Strasbourg–Kehl/Offenburg, Europass Family | [Tabela oficial TGO](https://www.ortenaulinie.de/%2CLde_DE/startseite/fahrkarten/europass.html): EUR 16,60 para dois adultos por 24h; Mini EUR 12,80 (Kehl). O produto não alcança Freiburg por si só. A informação esclarece a variante Family antes não discriminada pela página francesa; não admitir como preço da relação Strasbourg–Freiburg. |
| Colmar–Freiburg, Regio-Elsass | [RVF](https://www.rvf.de/fahrkarten/einzel-und-tageskarten/regio-elsass-ticket): EUR 19 por adulto/24h, R26/R026 e rede RVF; ônibus regionais Haut-Rhin incluídos, TER e ônibus urbanos franceses excluídos. Produto já catalogado; não duplicar nem inferir tarifa ferroviária. |
| Sélestat–Riquewihr, P810 | [Horários Fluo](https://services.fluo.grandest.fr/fr/schedules/line/42466) e [parada](https://services.fluo.grandest.fr/fr/proximity/stopPoints/4700889?fromTimetable=true). Car SNCF; horários variam conforme o calendário. [Tarifa Car Fluo](https://www.fluo.grandest.fr/cars-fluo/) exclui car TER, portanto não aplicar EUR 4 a P810. Passe Alsa+ já documentado, preço unitário pendente. |
| Colmar–Riquewihr, navettes de Noël | [Guia oficial de turismo 2026, p. 16–17](https://reservation.tourisme-colmar.com/medias/documents/documentation/documentation-NAVNOEL26-FR.pdf#page=16): linhas 1/2, EUR 17 por adulto/dia (EUR 34 casal), sexta a domingo, entre 27/11 e 20/12/2026. Venda exclusivamente online, quantidade limitada. Evidência sazonal histórica, alternativa ao Car Fluo 816 já catalogado; não tarifa unitária, preço confirmado para 2027 nem nova relação bilateral. |
| Metzange–Luxembourg, RGTR 506 | [Mobilitéit](https://www.mobiliteit.lu/fr/lignes-et-plans/toutes-les-lignes/ligne/bus-506-rgtr/) identifica Metzange P+R, não Metz centro; não promover a relação Metz–Vianden sem feeder qualificado. [RGTR 180](https://www.mobiliteit.lu/fr/lignes-et-plans/toutes-les-lignes/ligne/bus-180-rgtr/) confirma gratuidade do trecho Ettelbruck–Vianden, já compatível com a evidência doméstica existente. |
| Paris, bases menores | [Paris→Benfeld](https://www.sncf-connect.com/train/trajet/paris/benfeld), [Benfeld→Paris](https://www.sncf-connect.com/train/trajet/benfeld/paris), [Paris→Barr](https://www.sncf-connect.com/train/trajet/paris/barr), [Rouffach→Paris](https://www.sncf-connect.com/train/trajet/rouffach/paris), [Haguenau→Paris](https://www.sncf-connect.com/train/trajet/haguenau/paris): índice apresenta itinerários, sem células de preço verificadas nestes resultados. Não confundir Barr com Bar-sur-Aube; não admitir preço por semelhança textual. |

Consulta em 22/12/2026 por índice público das fontes oficiais. Não houve checkout, compra, confirmação de 2027 nem admissão de novas referências escalares. Não há alteração no catálogo estruturado, plano ou orçamento. Manter como próximos alvos as ofertas integrais por sentido das bases menores com Paris e Freiburg, e as referências suíças completas desde as bases francesas. Evitar pesquisa de redes em que nenhuma origem/destino pertence à cesta FIN18, salvo para qualificar um feeder comprovado.


### FIN18 — Freiburg: decomposição tarifária e publicação RVF janeiro/2027 (22/12/2026)

- [Tabela oficial RVF 01/2027](https://www.rvf.de/fileadmin/user_upload/fahrtinfo/tarife/rvf_27_tarifuebersicht_web_b.pdf) confirma os quatro valores já estruturados: DuAL 2 EUR 28,10; DuAL 2 combi EUR 35,10; Regio-Elsass individual EUR 19; grupo até 5 pessoas EUR 37. Fonte adicional incorporada aos quatro produtos existentes, sem duplicação, sem modificar preço, escopo, elegibilidade ou a flag de confirmação para viagem no outono de 2027. DuAL 1 também consta EUR 14,80 no canal RVF. O reajuste convencional não aumenta esses quatro produtos segundo a tabela publicada.
- Colmar–Freiburg via Breisach: [linha 826 ida](https://services.fluo.grandest.fr/fr/schedules/line/30680?direction=RETURN), [volta](https://services.fluo.grandest.fr/fr/schedules/line/30680), [tarifa Fluo 68](https://www.fluo.grandest.fr/cars-fluo/) EUR 4 por adulto/sentido sem cartão; [folheto turismo Breisach](https://www.tourismus.breisach.de/_Resources/Persistent/0b1a91a914dc8cce47d69195bac2fb3728474821/Bus%20Breisach-Colmar%20_%20Colmar-Breisach%20ab%2012.2025.pdf#page=1) corrobora EUR 4 para R026. Ferrovia regional S1: [RVF horário nominal 2026](https://www.rvf.de/fileadmin/user_upload/fahrplansuche/ausfuehrlich/fahrplanjahr_26/regio_fahrplan/s1.pdf#page=15), [mapa de zonas](https://www.rvf.de/fileadmin/user_upload/fahrtinfo/tarife/rvf_26_tarifbestimmungen_web.pdf#page=50), [tarifa RVF](https://www.rvf.de/fahrkarten/einzel-und-tageskarten/einzelfahrschein), [guia FNAUT](https://fnaut-excursions-bade.eu/tarifs-de-loisirs): percurso Breisach–Freiburg atravessa A/B/C, EUR 6,90 adulto/sentido em 2026 (EUR 6,21 digital). Com dois bilhetes independentes, referência documental EUR 10,90/adulto/sentido, EUR 21,80/casal/sentido, EUR 43,60/casal ida/volta em 2026 sem desconto digital. Regio-Elsass grupo EUR 37 cobre a alternativa elegível e economiza EUR 6,60 perante quatro bilhetes de cada componente a preço convencional. Não comprova horários combinados, proteção de conexão ou disponibilidade. Em jan/2027, RVF anuncia EUR 7,30 convencional e mantém EUR 6,21 digital (nível 3); não projetar tarifa Fluo para outubro sem revalidar. Não adicionar soma de bilhetes independentes como tarifa ferroviária integral ou tarifa de superfície de rede única: requer contrato explícito de composição, análise de FIN20 e eventual compatibilidade LOG04.
- Correção de atualidade: [RVF Baden-Württemberg-Ticket](https://www.rvf.de/fahrkarten/einzel-und-tageskarten/baden-wuerttemberg-ticket) e [comunicado oficial de reajuste](https://www.bwegt.de/fileadmin/media/Pressemitteilungen/2026/BWTG-PM/Baden-W%C3%BCrttemberg-Tarifgesellschaft_Pressemitteilung_Tarifanpassung-im-bwtarif_17-11-2026_barrierefrei.pdf#page=1) confirmam EUR 28 + EUR 9 = EUR 37 para dois adultos no canal habitual, substitui EUR 36 histórico. [Perímetro oficial](https://www.bwegt.de/tickets/bwtarif-tickets): não abrange Strasbourg; eventual uso no trajeto Saint-Louis–Freiburg via EuroAirport/regiobus 220 exige feeder urbano e confirmação de todos os segmentos. Basel Bad Bf–Basel SBB com o passe estadual somente no regional. Não criar candidato de rota sem essa prova.
- Consulta comercial DB Freiburg Hbf → Strasbourg, 29/12/2026 a partir de 06h, dois adultos 27–64, segunda classe, sem descontos: formulário aceitou parâmetros, mas ao pesquisar retornou HTTP 404 em /kontakt/access-error (código 751). [Página inicial](https://www.bahn.de/reisen/view/verbindung/freiburg/strassburg.shtml) já anunciava desde EUR 33,60, insuficiente como bilhete integral. Nenhuma compra; nenhuma nova tarifa regular admitida. Não concluir ausência de serviço.
- [Strasbourg→Freiburg](https://global.flixbus.com/bus-routes/bus-strasbourg-freiburg) e [Freiburg→Strasbourg](https://global.flixbus.com/bus-routes/bus-freiburg-strasbourg): desde EUR 11,38 por trecho anunciados em páginas separadas; [Mulhouse→Freiburg](https://global.flixbus.com/bus-routes/bus-mulhouse-freiburg) desde EUR 5,48 e [Freiburg→Mulhouse](https://global.flixbus.com/bus-routes/bus-freiburg-mulhouse) desde EUR 6,48 (recência do índice de meses para Mulhouse). Não confundir mínimo genérico com tarifa datada ou preço simultâneo do casal, não incrementar cobertura documental de tarifa utilizável.

CI do HEAD de entrada 1f8d7d3: Streamlit, benchmark UX135C e QA visual comparison aprovados; UX149 skipped. A corroboração de quatro produtos não aumenta a contagem de relações (67 candidatos regionais), nem altera o último checkpoint de 72/192 escalares bilaterais e 80/192 documentais bilaterais. Nova CI pendente. Plano, ranking e orçamento inalterados.


### FIN18 — Rouffach–Colmar: lacuna ferroviária fechada (22/12/2026)

Duas consultas independentes ao canal TER Fluo, com dois adultos sem cartão, segunda classe, Tarif Normal reembolsável e operação indicada SNCF Voyageurs:

| Sentido | Data | Horário | Trem | Adulto EUR | Casal EUR |
|---|---|---|---|---:|---:|
| Rouffach → Colmar | 09/01/2027 | 21:22–21:29 | 832348 | 3,90 | 7,80 |
| Colmar → Rouffach | 10/01/2027 | 07:58–08:06 | 832303 | 3,90 | 7,80 |

URLs exatas retidas no catálogo. O segundo resultado mostrava domingo 10/01 no cabeçalho e nas ofertas embora o título mencionasse 09/01; data retida é a do resultado visível. Horários e dias não comprovam excursão compatível. Nenhuma compra efetuada. 81 observações TER, 80 sentidos únicos, 40 pares geográficos bilaterais. Teste de regressão atualizado; auditoria integral e CI pendentes. Paris Est → Barr em 09/01/2027 consultado para dois viajantes: resultados DB SNCF, TGV/OUIGO + Fluo exibiam bilhete não comercializado no canal regional; nenhum preço admitido. Por decisão do mantenedor, novas coletas priorizam pesquisa web, dados abertos e scripts autorizados, sem navegador interativo. Plano e orçamento inalterados.


### FIN18 — Atualização tarifária Cars Fluo a partir de janeiro/2027 (22/12/2026)

[Publicação oficial Cars Fluo](https://www.fluo.grandest.fr/cars-fluo/) anuncia alterações a partir de 01/01/2027, exceto Bas-Rhin e cars TER Fluo: bilhete normal EUR 4, reduzido EUR 2 mediante elegibilidade, validade de 2h em vez de 4h; acaba a gratuidade nos Cars Fluo mediante bilhete TER do dia. Pass Groupe Car EUR 15 por grupo de 2–5 pessoas, viagens ilimitadas em uma jornada. Não deduzir uma segunda gratuidade, não aplicar ao TER ou ao Bas-Rhin. A própria página ainda contém condições históricas em outra seção; prevalece a mudança expressamente datada para a hipótese de 2027. Bas-Rhin permanece 1h30. Nenhuma compra ou disponibilidade para outono de 2027 verificada.

Acervo previamente verificado: 816 Colmar–Riquewihr; 830 Rouffach–Colmar; cadeia 830+816 Rouffach–Riquewihr. Adicionada alternativa de passe diário em três relações (uma já tinha outros candidatos; 67 → 69 relações). Quatro bilhetes unitários de EUR 4 totalizam EUR 16 para dois adultos em ida/volta, versus EUR 15 do grupo se elegível no mesmo dia; não pressupor que quatro títulos são sempre necessários nem que a cadeia cabe em 2h. Preservado o histórico de 4h nos registros existentes com nota explícita de superação a partir de janeiro; preços e cobertura escalar inalterados, sem alteração do plano ou orçamento. As linhas escolares candidatas não foram admitidas sem prova suficiente de acesso e correspondência.

Descoberta complementar para coleta sem navegador: [OJP Fare Suíça](https://data.opentransportdata.swiss/en/dataset/ojpfare) é beta com dados de integração; [OSDM offline](https://opentransportdata.swiss/en/cookbook/open-sales-and-distribution-model/) cobre subconjunto de tarifas suíças de interesse internacional e pode exigir contato para acesso. [Transport API /fare](https://www.transport.opendata.ch/docs.html) oferece tarifa normal indicativa por conexão, com limites de uso, não bilhete integral France–Suíça. Não adicionar preço sem obter resposta real nem inferir a partir de exemplos da documentação. A API SNCF pública https://numerique.sncf.com/faq/api/ documenta horários e itinerários, não tabela integral de tarifas comerciais TER. Sem nova tarifa escalar neste lote.

Auditoria global executada pelo teste `test_real_catalog_documentary_baseline` no HEAD anterior `76845c1`, job 157647990891 (sucesso): 73/192 escalares bilaterais (38,0%), 2 unilaterais, 117 sem escalar, 148/384 slots direcionais com preço. Classificação disjunta: 73 rail_bilateral, 7 alternative_bilateral, 2 partial_documentary, 10 pass_only, 100 no_evidence; 80/192 bilaterais documentais (41,7%). 67 relações com candidato regional antes deste lote. A nova alternativa não altera o escalar nem os 80 bilaterais documentais; 69 candidatos previstos, a confirmar na nova CI. Teste isolado dos validadores de produto/corredores e consumidor de candidatos executado com sucesso.


**Correção da CI do lote Cars Fluo:** benchmark UX135C no HEAD ca39cfa falhou porque `official_source` não aceita o domínio do Car Fluo (intencionalmente estrito para referências ferroviárias). Adicionada admissão somente da URL exata de publicação tarifária em `official_regional_product_source`, compartilhada pelo validador de produtos e consumidor `regional_price_options`. Fontes ferroviárias permanecem inalteradas, outros endereços do domínio não são automaticamente aceitos. Testes de regressão de fonte/escopo adicionados. A validação isolada anterior usava um stub de fonte e não detectou o problema; a nova validação isolada usa a implementação real de `official_source`. CI integral nova pendente.

### FIN18 — Freiburg–Strasbourg via Kehl: alternativa multimodal (22/12/2026)

Alternativa de ida/volta no mesmo dia para dois adultos com títulos independentes: Freiburg–Offenburg no RE7 ([bwegt](https://www.bwegt.de/verkehrsmittel/regionalexpress)), Offenburg–Kehl no RS4 ([horário SWEG desde 13/12/2026](https://www.sweg.de/fileadmin/user_upload/pdf/Streckenfahrplaene/Ortenau/SWEG_RS4_Ortenau_bf_scope.pdf)), Kehl Bahnhof–Strasbourg no tram D ([mapa CTS](https://carto.cts-strasbourg.eu/public-transport/lines?area=178098&name=Kehl+Bahnhof)). Sentido inverso com os mesmos segmentos, sem assumir conexão específica.

- Trecho alemão: Baden-Württemberg-Ticket, segunda classe, EUR 37 para dois adultos no canal habitual ([tabela](https://www.bwegt.de/fileadmin/media/PDF/bwtarif-Dokumente/bwtarif_Befoerderungsbedingungen-und-Tarifbestimmungen_01-11-2026.pdf#page=54), [condições de uso](https://www.bwegt.de/tickets/bwtarif-tickets/baden-wuerttemberg-ticket)); somente serviços regionais elegíveis, não atravessar a fronteira em trem presumindo validade.
- Tram D: [CTS Single](https://www.cts-strasbourg.eu/en/buy/our-tickets/occasional-tickets/single-ticket/) EUR 1,90 por pessoa por 1h em canal elegível (App/recarga); quatro títulos EUR 7,60. [CTS 24H Trio](https://www.cts-strasbourg.eu/en/buy/our-tickets/occasional-tickets/24h-trio/) EUR 10,20 para 1–3 pessoas, inclusive Kehl no D, por 24h desde a primeira validação; EUR 0,20 adicional no primeiro bilhete físico sem contato.
- Soma nominal publicada: EUR 44,60/casal ida e volta com quatro títulos CTS unitários no canal elegível, ou EUR 47,20/casal com Trio (EUR 47,40 se encargo inicial aplicável). A segunda opção oferece mobilidade urbana adicional. Não são tarifas integrais por sentido nem cotação comercial vinculante. Não dividir por dois para preencher lacunas, não marcar como candidato de produto único, não extrapolar vigência até outubro–dezembro/2027. Revalidar preços, canais, elegibilidade, serviços e transferências, inclusive execução da volta; não há proteção de conexão verificada. Sem alteração estruturada, orçamento, ranking ou cobertura escalar. Pesquisa por fontes públicas sem navegador interativo.


### FIN18 — Suíça: qualificação dos componentes Basel–Interlaken/Lauterbrunnen (22/12/2026)

- A [SBB](https://network.sbb.ch/en/line/IC61) documenta IC61 em ambos os sentidos Basel SBB–Bern–Interlaken Ost, e [Jungfrau](https://www.jungfrau.ch/en-gb/arriving/) documenta Berner Oberland-Bahn de Interlaken Ost a Lauterbrunnen. A [tabela T600 de 01/06/2026](https://www.allianceswisspass.ch/de/?download=21132&section=Downloads) lista BOB código 035 como participante T654 GA (p.10), mas não BOB-spb código 140; WAB/LW consta separadamente (p.38). Revalidar perímetro GA e serviço antes de usar a partir de outubro/2027.
- [Saver Day Pass SBB](https://www.sbb.ch/en/offers/saver-day-pass) já catalogado: a partir de CHF 52/adulto sem Half Fare, segunda classe, CHF 104/casal por dia se ambos obtiverem a menor faixa, compra 1 dia–6 meses antes, quota e disponibilidade variáveis, validade até 05h do dia posterior. Não cobre automaticamente o trecho francês, não estender a Jungfraujoch, não considerar aquisição simultânea confirmada.
- Para nove bases com evidência bilateral TER até Basel SBB no catálogo (ofertas independentes de 09/01/2027), soma aritmética dos valores observados do casal, excluindo o passe suíço: Rouffach EUR 60,80; Belfort EUR 76,40; Sélestat EUR 86,80; Benfeld EUR 100,80; Barr EUR 101,60; Brumath EUR 134,40; Haguenau EUR 144,00; Saverne EUR 150,80; Thionville EUR 237,60. É possível analisar separadamente o custo adicional Swiss Saver Day Pass desde CHF 104 para Interlaken/Lauterbrunnen, se itinerário, cobertura e dois lugares na menor faixa forem confirmados. Não somar EUR e CHF, não tratar como faixa garantida, não inferir compatibilidade dos horários da amostra com ida/volta no mesmo dia. Nenhuma nova tarifa integral nem aumento da cobertura: composição de bilhetes separados fica fora do consumidor escalar e do plano oficial.
- [T601 tabela oficial](https://www.allianceswisspass.ch/de/index.php?download=16350&section=downloads#page=34) publica faixas de preço por quilômetro tarifário, mas [T603 localizado](https://www.allianceswisspass.ch/anwendungen/Downloads?download=2700&section=downloads#page=5) é de 01/06/2020 e prevê suplementos de distância; sem matriz atual aplicável a Basel–Interlaken não derivar preço de distâncias físicas. [OJP Fare](https://api-manager.opentransportdata.swiss/portal/catalogue-products/tedp_ojpfare-1) oferece 20 mil chamadas/dia e 50/min com token solicitado mediante login; [metadados](https://data.opentransportdata.swiss/en/dataset/ojpfare) informam ambiente beta de integração, não produção. Sem token ou resposta efetiva, não admitir preço de exemplo. As buscas SNCF Connect/Lyria não retornaram nova tarifa datada integral para os destinos suíços prioritários.
- Correção de testes do lote Cars Fluo: shard 3 do HEAD 1cc7a12 falhou em duas expectativas de quantidade de produtos (21 vs. 22). Atualizado o inventário esperado, acrescidos asserts de preço de grupo EUR 15, valor do casal e apresentação no painel, mantendo a comparação de cobertura outbound com e sem produtos. Benchmark e visual comparison desse HEAD aprovados; suite principal ainda não aprovada. 
