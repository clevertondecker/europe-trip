# DOC02D3 — Inventário inicial de pesquisa e qualidade

Baseline funcional `5818ed983dd8d7fb3925cd09322e7cd9ab8f2173`, 2037 blobs, 553 Markdown, árvore não truncada. PR #496. [Plano Q1–Q5](../prompts/DOC02D3_RESEARCH_EVIDENCE_QUALITY_KNOWLEDGE.md), 20 critérios iniciais. Nenhuma coleta nova, modificação funcional ou exclusão. Concorrentes #495, #493, #367, #365, #287; não tratar pesquisa aberta como integrada.

## Inventário dirigido inicial

| Domínio | Fontes localizadas | Tratamento |
|---|---|---|
| Seleção e método | CITY_RESEARCH_SOURCE_REGISTRY, DATA24, DATA50A, DATA41B, BASE04A/E | Catálogo de fontes e políticas de pesquisa, não observações automaticamente válidas |
| Proveniência e validação | evidence_validation.py, data13_evidence_validation.py, rail_evidence_unified_model.py, DATA61A, tools/data61a_replay_artifacts.py, tools/validate_research_data.py | Rastrear contratos específicos e replay, sem reabrir extratos privados |
| Comercial e vida urbana | FIN15B, DATA26A, DATA47C/E, DATA48A, BASE04C, DQ20/21, housing_short_stay_research_model.py, data26a_housing_evidence_model.py | FIN governa valores; amostra, identidade, data, ocupação, termos, fontes e incerteza |
| Cobertura e suficiência | DATA47D, DATA51A/C, DATA64, BASE04E, data47d_decision_sufficiency_model.py, tools/data64_sufficiency.py, UX132/133, REC05/11 | Escopo e denominador, lacunas, materialidade e limites do consumidor |
| Review e reprodução | DATA61A, DATA64, BASE04E, FIN15B, validators e CI | Preservar manifests, hashes, relatórios; separar review, schema, replay e aceite comercial |

## Primeiras verificações

| Fonte | Blob SHA | Trecho / achado |
|---|---|---|
| docs/CITY_RESEARCH_SOURCE_REGISTRY.md | 867527a3dc4ccff32224d6293567b9a583a1c178 | 3–17, 50–84: catálogo permanente de descoberta, hierarquia e licenças; leitura integral pendente |
| evidence_validation.py | d6f06d9f8c8fff8b7dbeec2e557051d5aa1e0c63 | 5–23: helper HTTPS/data ISO, não verificação de conteúdo |
| data13_evidence_validation.py | 1ee023fd295e8c277962b1e7febb57884eb11b76 | 53–77, 111–190: classe fonte, URL direcional, parser e manifesto de mínimos; regras específicas DATA13, não universalizar |
| tools/validate_research_data.py | a346099cfafc3bb8faf90acbe40f9502de299897 | 17–97: identidades/aliases, duplicação, duração e baseline exata de contagens; sem confirmar operação/qualidade comercial |
| data47d_decision_sufficiency_model.py | 3ba37cb298773285ba0a517e6e88270ea54052b1 | 43–190: projeção da baseline DATA46B, tarefas e bloqueios localizados; leitura de política e testes pendente |
| docs/prompts/DATA47D_DECISION_SUFFICIENCY.md | 8f3f446b082c1bd01c161f9a9b34384a4916ffd1 | 53–67: B+C aprovado, baseline por cidade e relevância decisória; aprofundamento não altera ranking, evidência ou TripPlan |
| docs/audits/DATA61A_EVIDENCE_INTEGRITY.md | 0d39dab7f76cd895b4569580d11073bb7f81f213 | 5–9: hashes e replay offline de extrato, backup privado externo, licença não implícita; não confirma operação |
| tools/data64_sufficiency.py | 6352b59524462ccde3ed2dd275426259a9eb551e | 15–19, 40–181: símbolos de assinatura, proveniência, janela, limiares e auditoria localizados; sem alegar execução atual |
| docs/audits/DATA64_SUFFICIENCY.md | 6a68f5db2bde7d7c5b1acc87c9c3acb173439da9 | 21–75: recorte histórico, intervalos condicionais, cesta comum por par, seis hipóteses ainda não admitidas, encerramento amplo condicional, reprodução imutável |
| docs/audits/BASE04E_FINAL_ACCEPTANCE.md | ebf229b622fa90d7501adcffa4083b17e7ab65e4 | 3–27: snapshot histórico de 177 direções novas, 39×68 e núcleo 39×30; paridade 34 tradicionais; 13→99/150 no núcleo das cinco, 99/340 no integral; todas insuficientes integralmente; sem adoção/exclusão; 51 lacunas de triagem não são impedimento permanente; meta não quota. Relatório registra gates ainda pendentes na época, não confundir com status atual do PR integrado |
| docs/audits/FIN15B_TECHNICAL_REVIEW_AND_SUFFICIENCY.md | e7b55a34a50ed86c8ec2b9a1cdd6da02258fe0c3 | 26–39: exemplos de identidade cruzada, escopos comerciais incompatíveis e ausência de robustez; parecer histórico favorável à técnica, não aceite comercial integral; preservar as condições e não extrapolar conclusão |

## Distinções já sustentadas

- DATA64: referências utilizáveis nos dois sentidos e limiar comum não comprovam bate-volta mesmo dia. Sensibilidade é extremo matemático com tempos existentes fixos, não previsão; cesta comum tem denominador por dupla. Reabrir pesquisa se lacuna de destino desejado ou condição obrigatória material alterar comparação; não exigir preencher 100% sem justificativa.
- BASE04E: objetivo de pares avaliáveis não é quota de admissão. Uma lacuna, amostra bilateral sem par compatível ou falta de calendário não equivale à inexistência de serviço. O relatório final de aceite é histórico, algumas etapas estavam pendentes no momento da redação. Não confundir categoria no núcleo com catálogo integral ou base oficial.
- FIN15B: uma unidade anunciada em dois canais não é duas propriedades; várias unidades de um operador não provam independência comercial. Faixa com n=1 ou bloqueios relevantes não é faixa robusta. Não repetir consultas idênticas indefinidamente nem reduzir orçamento por preço contextual. Verificar fases posteriores e FIN16 aberto antes de afirmar estado atual.
- DATA61A: replay de extratos e hashes exige arquivos exatos, sem reconstrução do feed integral; backup privado não é autorização de publicação.
- Validadores estruturais não substituem evidência original e review formal; não mudar contagem esperada para passar pipeline sem reconciliar diferença.

Próximo: ler produtores e testes de Q1–Q5, conferir contratos de admissão BASE04E e replays, identidade comercial e critérios de amostra, cobertura UX132/133 e REC05/11, congelar PRE. Nenhum teste executado nesta rodada; nenhum artefato privado, consulta externa ou CI nova avaliada. Gate A ainda em investigação.

## Incremento 2 — admissão, escopo comercial e cobertura

Baseline funcional 5818ed983dd8d7fb3925cd09322e7cd9ab8f2173. Inspeção dirigida de produtores e asserções, não execução dos testes. Não aplicar regras específicas de um lote a todos os feeds.

| Fonte | Blob SHA | Trechos e natureza |
|---|---|---|
| docs/POLITICA_CONECTIVIDADE_HABITUAL.md | 9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389 | 1–26 integral: autoridade vigente; distingue nominal, operação e futuro |
| docs/CITY_RESEARCH_SOURCE_REGISTRY.md | 867527a3dc4ccff32224d6293567b9a583a1c178 | 1–84: A/B/C editoriais, fontes locais, identidade/unidade/geografia/período/coleta/licença; escopo 30/12 finalistas e 56–60 noites histórico, não universo atual |
| tools/transitous_quality.py | f2d0faefbebd435756f72edb632efc8a0c2a45d7 | 25–85: diagnósticos de consulta, velocidade/distância, duplicidade, coordenada, duração, alternativa dominada; admission=False |
| tools/base04e_admission_triage.py | 89c5f097e5118d86852d75a1c68199e37c84cf08 | 53–143: escopo fechado, direções/datas, calendário e classificação antes de admissão |
| tools/base04e_week_registry.py | 7642dc199dbd9b7eea15b77c65b78cfef9cd3fdf | 63–76, 128–235: escolha por direção, preserva chave existente, identidade/relógios/calendário/transfers, pin/hash e payload |
| tools/base04e_week_service_review.py | 8afab766e430081d5a263bc97d9996eec9b43019 | 61–148: identidade entre feeds, regra de dwell, trajetos e conexões |
| tools/data61a_replay_artifacts.py | 2548350a1d34d2e0b7baf65ba65a27bc7a0bb959 | 45–57, 79–117, 121–141: funções localizadas de replay, calendário, hash e fonte; ler integralmente antes de fixar gate |
| data47d_decision_sufficiency_model.py | 3ba37cb298773285ba0a517e6e88270ea54052b1 | 43–190: baseline, B+C, contagem e lotes, bloqueios e limites |
| data26a_housing_evidence_model.py | b8da95abc05f7603aaedaac6e2054decddb08add | 335–383, 533–619: fonte mensal, duração, utilidades, ocupação e admissões preliminares específicas |
| housing_short_stay_research_model.py | a17c5f7e5db22c10dc1e3cbc3c7794d179253dd4 | 43–163: cotação estrutural, snapshot e verificação independente; recorte legado 56–60 noites, não generalizar |
| housing_finance_model.py | 523289d19a0abec53601fcac9744d34c2e9b2e80 | 20–143, 662–765: listing_key, agrupamento, preço por mês/30 noites, referência central |
| data24_coverage_model.py | 9563a17d1d6021ffc7acd01621663f7bd0a5ffda | 12–69: universo público dirigido, paridade matriz e contagens |
| ux132_research_coverage_model.py | 6ef88973e766e3f1f18c64d85be2a15eb47e5c32 | 13–136: estado integral, retorno e baseline; leitura integral pendente |
| rec11_evidence_model.py | 215d042dd2d573e22e6248ebe7e3308eae89aced | 193–258: auditoria de seleção REC10 e propósitos, níveis distintos |
| ux133a_coverage_model.py | 91f75ded0108088f13a9fa8fe7db1eb23206849d | funções 13–149 localizadas; testes de escopo lidos, detalhar produtores |
| rec05_priority_research_model.py | 94a4beb2450d19e18a42e4f79f13058054d2ea57 | funções 66–222 localizadas; leitura semântica pendente |

### Regras verificadas nesta rodada

**Q1/Q2.** Catálogo A institucional/primário, B mercado/secundário e C contexto editorial não equivale ao nível REC11 A–D, nem garante comparabilidade, licença ou atualização. Registrar fonte local adequada a cada indicador (municipal, operador, internet, turismo, coworking), identidade e granularidade, referência temporal, coleta e condições. Append/versão, não substituir passado por novo. Política habitual prevalece sobre vetos antigos: obra pontual fora da viagem não invalida isoladamente conexão nominal sustentada; calendário estrutural e data de operação exigem tratamento distinto; ausência de amostra não prova ausência de serviço. Transitous quality apenas sinaliza flags e plausibilidade (review_required/plausible_unconfirmed/inconclusive); mesmo sem flags não confirma identidade ou serviço, admission=False. Não admitir por velocidade plausível nem resultado sem erro. BASE04E triage exige identidade, data/sentido, calendário, escopo completo e não promoção; união de datas observadas não é frequência, diferentes replays não são votos independentes. Classificações: já avaliado, fora do novo replay (não necessariamente nunca pesquisado), par aguardando admissão, bidirecional sem par, direcional, calendário coberto sem amostra limitada, calendário descoberto não coberto. Não inferir par entre amostras de fontes/dias distintos. Registry semanal escolhe candidato por direção e não sobrescreve chaves antigas, compara fontes fixadas e hashes, valida origem/terminal e relógios, trip/service/route, calendário, permissão e conexões. Para **esse lote**, direto exige exact_arrival; dwell_clock de até 480s somente como reconciliação em composição, conexão de 20–120 min e máximo dos pisos por feed; não impor esses números como regra global. Admitted_count=0 no registro pré-admissão; integração posterior é outro gate. DATA61A replay não é feed integral nem prova operação.

**Q3.** Modelo mensal verifica município/país, unidade inteira mobiliada/cozinha/banheiro, ocupação, mínimo/máximo e estado documental. Utilidades individuais True/False/None derivam escopo; anúncio indexado não pode alegar reconferência, recheck deve ter data, redirecionamento e duração desconhecida exigem ressalva. Admissões preliminares de alguns canais não relaxam gate qualified. O contrato legado housing_short_stay_research_model de 56–60 noites após casamento exige casal; separar completude estrutural, snapshot fornecido compatível e verificador independente injetado; não confundir teste com recheck real. Falta de taxa não vira zero; despesas e caução separadas. Não tomar recorte legado como janela atual FIN15B/FIN16. housing_finance_model listing_key reconhece IDs de plataformas e fallback host/path/query, known_property_key mais restrito; agrupar observações de mesma propriedade sem fundir escopos de preço, alias interplataforma e operador exigem evidência editorial. planning_housing_groups considera apenas mensalidade qualificada aplicável, individual_rechecked, ao menos 1 quarto, EUR, sem termos especiais/surcharge/outro encargo, internet incluída e utilidades conhecidas. Agrupa por base, plataforma, quartos, unidade (month/30_nights) e utilidades. Meses corridos arredondados para cima são hipótese conservadora, não contrato do locador. Mediana retém contribuidores centrais e componentes associados, n<5 limited, n>=5 documentary_sample **não prova mercado robusto**; confirmed_total_eur=None/adoptable=False. Referência transparente favorece todas utilidades, um quarto e amostra like-for-like; tarifa sazonal única pode prevalecer se não houver grupo completo n>=3. Empate de adequação retorna None, não escolher mais barato. FIN é autoridade da projeção; distinguir método específico FIN08 de qualificação de FIN15B (ainda investigar).

**Q4.** DATA47D projeção read-only de DATA46B: gate formal all(minimum_screening.ready_for_deeper_comparison) permanece; exploração por cidade B (baseline completa), C (preferência explícita/sinal logístico positivo para custos, limite coletivo para rotas, obrigatórias sempre investigáveis). P1 must_visit, P2 baseline e P3 demais rotas elegíveis; custo P1 moradia/intercity, P2 demais. Agrupar investigação stay por cidade (itens e requisitos separados), rota por destino/ação (resolver conflito, completar, descobrir, revisar). Ordenar baseline antes de aprofundamento puro. Gap count ≠ esforço; data_input_blocked e scenario_only_blocked disjuntos, dependências podem sobrepor; razões produtor não configurado vs input vazio, componente/cidade sem registros, cesta incompatível ou registro não refletido. Confirmações futuras de reserva/work-ready ficam separadas. Não converter limite coletivo em impacto marginal nem exploração em seleção. DATA24 universo público todos candidate_ids × IDs discovery, dirigido, sem wishlist; categorias historical/reference_only/local/no_time, timed=(historical+reference_only), denominador exclui local, fraction=None se vazio (zero se elegível sem tempo), desconhecida falha contrato. UX132 distingue usable_rail, usable_integral, inconclusive, gap, local; disputa impede ferrovia utilizável, opção integral admissível pode existir, direções independentes, não deduzir retorno. REC11 audita seleção efetiva REC10, não novo veto: D ausente/inválido/pendente, local distinto, C referência indicativa ou composição, B amostra oficial datada multimodal ou direta sem independência exata, A somente amostra direta com fonte independente e exact_dated_service; relação shared_operator_feed não é independente. A/B rail permite propósito rail_service_sample, A/B/C/local indicative_planning; não confirma operação/retorno. Não misturar com A/B/C editorial de fontes.

### Asserções examinadas

| Teste | Blob SHA | Intervalo / garantia testada |
|---|---|---|
| tests/test_base04e_admission_triage.py | 8225a923ae9480e49c0f5abc8854a9a9a9e29129 | 6–21: não inferir pares entre fontes, calendário/escopo, triagem não altera REC10 |
| tests/test_base04e_week_registry.py | 75c09c82f9a38b7965927d34b9f1d4e27a6f9bf6 | 10–23: seleção sem sobrescrever, relógio, digest estável |
| tests/test_data61a_integrity.py | 45e0fe5694c97de2418cd6679ea28ad96bf3c748 | 10–42: preservação nominal com operação/2027/retorno falsos, rejeição de composição inválida, 32 hashes históricos |
| tests/test_data47d_decision_sufficiency.py | df44d19969fde6c41697223b3c1c7e1c6e653a28 | 47–116: B+C, lotes, contagens/bloqueios, leads rastreáveis e não mutação |
| tests/test_fin15b_housing_method.py | b8c91eda918cc17e9b841057d5aca6dc857ca326 | 16–84: preço original, contexto datado exato, não adoção, tarifa indicativa não substitui editorial |
| tests/test_housing_short_stay_research_model.py | 3be284f744751686145c2b6b84dc43ee5d13fe57 | 24–67: escopo histórico, preço/caução, ausência, snapshot vs verificador |
| tests/test_data24_coverage.py | be721a4e23a2482f6c38990220b03fe6cdafe531 | 14–75: denominador/None, universo dirigido, paridade e independência wishlist |
| tests/test_rec11b_evidence_levels.py | b81ad5c1a82d85cbd15253d1c7b4314a18bad366 | 15–111: inventário histórico, mesma amostra/estação, fonte compartilhada vs independente, ônibus B não rail sample |
| tests/test_ux133a_coverage.py | 87cc8d0a745366027a41d0da318af238d94e0cb7 | 27–68: seleção None vs [], recorte direcional, ausência de população, mensal vs histórico |

**Próximo incremento:** Q3 complementar FIN15B método/identidades de fontes datadas, alimentação/atrações/vida urbana e seus testes; Q4 recortes UX132/133, REC05 e DATA64 assinatura/janelas; Q5 replay, CI e manifests. Refinar gabarito antes de medir PRE. Nenhuma suíte executada, nenhum extrato privado aberto, nenhuma consulta externa e nenhuma alegação de validação atual dos dados. 

## Incremento 3 — suficiência comercial, turismo, recortes e reprodução

| Fonte | Blob SHA | Trecho / natureza |
|---|---|---|
| docs/audits/FIN15B_METHOD_REVIEW.md | 5a81ffdb1e0c4c4442dcb69c656a05d4b6efad67 | 41–55: proposta de método por alternativa inteira, equivalência, FX e Itália; não assumir todas as propostas implementadas |
| docs/audits/FIN15B_B4_CONSOLIDATED_WINDOW_SENSITIVITY.md | 6c0b645a131d5c0e03cb7c3f4865d01ee040e9b8 | 3–32 e 60–74: 25 janelas francesas, LOO/Δ, categorias italianas e insuficiência comercial |
| docs/audits/FIN15B_B4_INTERIM_SUFFICIENCY.md | dbac6b128504166cf3eb7ed0b17b40f882a5f4e9 | 49–69: referências consumidas por bloco, aliases, vigência e gate histórico |
| docs/audits/FIN11A_TOURISM_EVIDENCE.md | 61fb9ffc92f0e365b180948cf67e0b44517fe525 | 39–57: exemplos contextuais, não dupla incidência, tarifa vs horário e ingresso opcional |
| docs/audits/FIN11B_MAJOR_EXPENSE_EVIDENCE.md | d920730262cf3977fc761f8259ed18a7babc7078 | 71–74, 90–93: displays incompatíveis/aritmética divergente, zero sem seleção, tarifa desde e escopo |
| data8_attraction_evidence_model.py | 6186cf02e0a5cf846036f42a7b677309bf3a02de | 64–147: identidade canônica, estados de ingresso e componentes independentes |
| tourism_visit_evidence_model.py | d7168c942d10d96d7c3d156dbc1f93b661ba24be | 81–148: horários, regras e exceções, janela nominal sem verificação de data |
| dq21_living_model.py | 3db3443c3d180bf233f0ddb78c8dff693b9c6a7c | 18–103: fonte meteorológica/estação, simulação com fuso, não confirmação de coworking/acessos |
| ux132c2_living_coverage_model.py | 23edb69ab18a285abb351bdce0dde84a392d0325 | 24–90: cobertura complementar catálogo todo, recorte D-004 preservado, deduplicação de coworking por conteúdo |
| ux132c1_attraction_coverage_model.py | f876e983e2eb5bbed9f1b1b1a7a26323bcdcc7cc | 13–75 e 82–125: indicadores/denominadores e filtros localizados |
| ux133a_coverage_model.py | 91f75ded0108088f13a9fa8fe7db1eb23206849d | 13–111, 115–250: escopos, referência de janela exata e pendências |
| rec05_priority_research_model.py | 94a4beb2450d19e18a42e4f79f13058054d2ea57 | 66–202: prioridades, tarefa por evidência/direção, limite de apresentação, sem decisão |
| tools/data64_sufficiency.py | 6352b59524462ccde3ed2dd275426259a9eb551e | 40–267: assinatura, provenance selecionada, janela e intervalos condicionais |
| data52_research_manifest.py | 62e3fac47886ac8ec8352180b702b7abb6ac514b | 9–70: ledger retrospectivo de tentativas/pares, pin de capturas, contagem e limite |
| tools/data61a_replay_artifacts.py | 2548350a1d34d2e0b7baf65ba65a27bc7a0bb959 | 117–162: replay por arquivo, hash, feed e captura, sem rede |
| .github/workflows/data64-sufficiency.yml | ea95e7a8aa7c558c1940efaf3c0137e6933df371 | 18–44: checkout imutável, comparação e assinatura esperada, artefato |
| .github/workflows/validate.yml | 53f1e6017e2a8f7b7504dc6409eca91e260ef0d8 | 19–86: checks, validação de pesquisa, quatro shards, recibos e aggregate |

### Refinamento Q3 — mercado e componentes

FIN15B distingue referências mensais de planejamento, displays datados de preço contextual e cotações integrais verificadas. Método proposto (METHOD_REVIEW) não é automaticamente contrato vigente: consultar FIN F2/F3/F5 e produtores para efeito monetário. Comparar **alternativa inteira**, não somar mínimos de componentes de imóveis diferentes, nem encargo/serviço de outro canal; mediana e seus componentes com proveniência e FX explícito; não misturar grupos incompatíveis nem desempatar pelo preço sem adequação. Em Itália, bloco contínuo por propriedade/unidade, mesma cobertura, categoria/conforto/café/tributos, não somar alternativas de cidades e categorias. Descontos, prorratas, tarifas adjacentes e ocupação precisam de termos documentados; não inferir a partir de campo ausente. Critérios comerciais históricos variam por rodada: consolidado B4 tem 25 janelas (5×5), teto EUR1400/30 noites apenas comparativo; LOO = maior variação absoluta relativa da mediana retirando uma identidade, Δ entre lotes na mesma janela; estabilidade local não é representatividade; amostra seletiva e LOO impossível quando n=1. No snapshot rodada 26, 21 identidades França sem cotação integral; Itália 21 identidades separadas por categoria, banheiro anunciado não prova conforto. Sélestat com instabilidade exemplifica que aumentar n pode mudar mediana substancialmente; não universalizar percentuais 10/15% como gates de todos os produtos. Não confundir n de registros, unidades, operadores ou fontes independentes. Parecer técnico parcial e gate comercial insuficiente são fatos históricos; conferir encerramento e integração posteriores antes de afirmar estado atual. Nenhuma nova consulta necessária nesta consolidação.

FIN11A/B: páginas de rota sem valor não provam tarifa; ingresso geral, torre/audioguia opcional e exterior têm incidência diferente; referência de deslocamento agrupado não duplica trecho da mesma ocorrência. Display de checkout com datas erradas ou aritmética incoerente deve permanecer rejeitado/contextual, não corrigir ou interpolar. Zero sem seleção não é preço zero; falta de resultado não prova inexistência; passagem exige mesmo trecho, data, ocupação, família tarifária/bagagem e acesso. Amostras de supermercado preservam unidade, marca/data/âmbito geográfico; exemplos de itens não são cesta semanal, nem refeição unitária é padrão de consumo. DIN/FIN F3 governa hipóteses de consumo; não criar cesta de mercado pelo preço de quatro itens. DATA8 estados unknown, free_general_entry (zero explícito com fonte), published_price (EUR/CHF positivo e unidade), external_no_ticket (null numérico e escopo exterior público documentado). Identidade atração/destino canônica; candidato não reconciliado não entra como atração canônica. Horário publicado geral ≠ abertura data específica; evaluate_visit_window usa instantes timezone-aware, duração positiva, sazonalidade e exceções; historical_window_compatible mantém verified_for_date=False. DQ21: estação e período climático ≠ endereço/ previsão, mudança de fuso por data ≠ coworking aberto no fim do expediente; fontes de rede ≠ acesso a pé a serviços. Distinguir disponibilidade de Internet, velocidade e dois postos comprovados. UX132C2 preserva o recorte auditado D-004 separado de catálogo de moradia/alimentação/coworking atual; aprovação de escopo não significa cobertura, cidade não auditada não ganha linha vazia inventada. Coworking só deduplica conteúdo equivalente com mesma data, fonte, preço/modalidade/horário/limites; nome de provedor sozinho não basta.

### Refinamento Q4/Q5 — recortes e reprodução

UX133A select_ids(None)=universo, []=vazio, IDs inválidos não criam registros; scope_rail mantém índice completo de retornos/recovered_returns para selecionar sentido exato mesmo fora do recorte exibido. Contagem recomputada por população escolhida, não recortar percentual global; fare_in_scope trata sentido explicitamente. quote_window_summary documentado soma grupos de datas idênticas, complete usa max por grupo; não somar grupos incompatíveis para inventar três cotações completas. living_summary separa bases com mensal documentada/qualificada/comparável (três mesmo escopo), mercado, dining, cotação exata e >=3 documentação completa, não independência comercial/decisão final. D-004 histórico não substituído por estado corrente; atrações usam denominadores por indicador. REC05 fila pública/read-only exige escopo/contrato e capacidades, prioridades da cesta, não inferir must_visit pelo catálogo; limite só apresentação e total_count do escopo inteiro. Exportação manual significa not_performed, não coleta; P1/P2/P3 do DATA47D são outra política. REC05 bloqueios por evidência concreta de must_visit, não veto geral da cidade.

DATA64 assinatura ordenada de estado/minutos por par, exclui local de elegíveis, falha em duplicata e identidade local conflitante. live_provenance exige paridade da projeção e usa selected_duration real; não aceitar referência anexada que só coincide em URL e duração. Janela nominal requer amostras selecionadas qualificadas, mesma data de fim de semana, labels de estações exatamente invertidos (não prova identidade física), partida ida 06–12h, retorno 15–22h, chegada até 24h, >=240 min entre chegada/partida; precisão de segundos sem arredondar para cima; operação false. Janela editorial ≠ <=120 min/sentido; intervalos optimistic_if_missing_directions_qualify condicionais aos tempos conhecidos fixos; cesta comum interseção bilateral, não ranking. Workflow DATA64 compara checkout atual à referência imutável e hash esperado **para auditoria histórica específica**; evolução legítima requer reconciliação e novo baseline, não atualizar hash para passar. DATA52 manifesto retrospectivo: tenta estratégia única por par, ID único, admitted coincide com admissions, conta pares distintos e limitações de contagem; candidato/rejeitado/admitido com fonte/razão. Quatro capturas diretas retidas são candidatos selecionados, não células brutas de calendário/permissão; exceção pinada e estrita, não reconstruir célula inexistente nem universalizar. DATA61A replay verifica ZIP e hash do feed, calendário/IDs/relógios/permissões e arquivos multimodais; backup privado 32 ZIPs preservado pelo mantenedor, não foi aberto. CI padrão compila/valida snapshot/reachability/4 shards e recibos, não executa todos os replays externos nem prova conteúdo verdadeiro. Evidência histórica, arquivo original, manifesto e artefato expiráveis têm funções distintas; preservar reprodução sem divulgar conteúdo restrito. Para PR de pesquisa novo, comparar mesmo denominador, registrar tentativas, rejeições, fontes e delta por componente, revisar semântica e limites além de CI.

### Asserções complementares examinadas

| Teste | Blob SHA | Evidência |
|---|---|---|
| tests/test_data64_sufficiency.py | 3b2a7d2978c4c9154fe8e55a7ad1114c341efbb6 | 26–98: limiar, disputa, duplicata, amostras mesmas datas, segundo exato, 14399s não vira 240min, igualdade URL/duração insuficiente |
| tests/test_rec05_priority_research.py | bf644f4daec4c16ac39d60c85adc638c952a55b7 | 39–97: prioridades, não mutação, tarefas por escopo, export not_performed |
| tests/test_data8_attraction_evidence_model.py | cc987a503a3ab707bdb36180f8a74fb591ff197e | 25–97: IDs, desconhecido vs grátis, exterior, 2027 falso e candidato não reconciliado |
| tests/test_tourism_visit_evidence_model.py | 4266ea4343ca3c2b255951681bfbb105f2804fbd | 16–59: identidade, limites de horário e verified_for_date=False |
| tests/test_ux132c2_living_coverage.py | 10e60babf2cd5cf1a45d4ef4734e38b69d78bbc6 | 30–72: paridade histórico, recorte catálogo e dining separados |
| tests/test_fin06c1_cost_of_living.py | 836c4978a0ffc7103818377a807edef044e80914 | 9–86: exemplos de varejo e data, cesta não comprovada, passes hipotéticos, refeições com dias/escopo |

Gabarito Q1–Q5 refinado e congelado nos 20 critérios do prompt, com distinções acima. Próximo passo medir PRE por tarefa antes de escrever candidato (AGENTS/índice/fontes históricas substituíveis; política/catálogo e contratos FIN/LOG/PLANNING/ARCH fixos quando pertinentes; código e testes idênticos no POST). Os intervalos de investigação acima não são automaticamente o proxy de leitura; medir seleção explícita, repetida por tarefa, UTF-8 sem LF adicional. Avaliação dirigida, não independente. Nenhuma coleta, replay de arquivo privado, teste ou validação nova de mercado nesta rodada.

## PRE Q1 — planejamento e fontes

D = documentação substituível; F = documentação obrigatória/fixa (catálogo, política e contratos de domínio); C = código; T = testes. Seções inclusivas 1-based, UTF-8, sem LF adicional no recorte; integral conserva conteúdo retornado. Cada acesso repetido conta por tarefa. O conjunto é proxy dirigido de recuperação, não benchmark de tokens/latência.

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | 0a98260b69e3c14e63319d0ac37299d4d96b3e5c | integral | 4195 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | 99f9d2194cf97fd26f7bfa3ce177cad3baf246ce | 41–59 | 3390 |
| D | docs/prompts/DATA50A_UNBIASED_BASE_SCREENING.md | bd819a291840cbd69b67d36d55e24b0305512b13 | integral | 2985 |
| D | docs/prompts/DATA41B_TRANSITOUS_BATCH.md | af9ddf38f6cefec8bb6fbff00400f25a014c1fc3 | integral | 2928 |
| D | docs/prompts/BASE04A_CANDIDATE_LOGISTICS.md | 159a983968b722f9b98ffb782cfabb305b73beff | integral | 6772 |
| D | docs/prompts/DATA47D_DECISION_SUFFICIENCY.md | 8f3f446b082c1bd01c161f9a9b34384a4916ffd1 | 53–67 | 2315 |
| F | docs/CITY_RESEARCH_SOURCE_REGISTRY.md | 867527a3dc4ccff32224d6293567b9a583a1c178 | 1–84 | 10504 |
| F | docs/POLITICA_CONECTIVIDADE_HABITUAL.md | 9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389 | integral | 3289 |
| F | docs/LOGISTICS_CONTRACT.md | 7af5a839b6bd78973522d8cb3406057c75aa8ff8 | 28–39 | 4164 |
| C | tools/transitous_quality.py | f2d0faefbebd435756f72edb632efc8a0c2a45d7 | 25–85 | 3212 |
| C | data24_coverage_model.py | 9563a17d1d6021ffc7acd01621663f7bd0a5ffda | 31–69 | 2213 |
| C | data47d_decision_sufficiency_model.py | 3ba37cb298773285ba0a517e6e88270ea54052b1 | 43–109 | 3681 |
| T | tests/test_data24_coverage.py | be721a4e23a2482f6c38990220b03fe6cdafe531 | 38–75 | 2211 |
| T | tests/test_data47d_decision_sufficiency.py | df44d19969fde6c41697223b3c1c7e1c6e653a28 | 47–75 | 1775 |

Total Q1: D+F=40542; F=17957; C=9106; T=3986; total=53634; 14 seleções.

## PRE Q2 — admissão e proveniência

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | 0a98260b69e3c14e63319d0ac37299d4d96b3e5c | integral | 4195 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | 99f9d2194cf97fd26f7bfa3ce177cad3baf246ce | 41–59 | 3390 |
| D | docs/prompts/BASE04A_CANDIDATE_LOGISTICS.md | 159a983968b722f9b98ffb782cfabb305b73beff | integral | 6772 |
| D | docs/audits/DATA52_SOURCE_REVIEW_AND_RECONCILIATION.md | 07ac90437514a4cda57a47d02a4aec1426b2e760 | integral | 4585 |
| D | docs/audits/DATA52_FINAL_REVIEW_FIXES.md | 4276003ae487be9e0b4e5149a2b0eac22e3cdf5f | integral | 1609 |
| D | docs/audits/DATA61A_EVIDENCE_INTEGRITY.md | 0d39dab7f76cd895b4569580d11073bb7f81f213 | integral | 2539 |
| D | docs/audits/BASE04E_FINAL_ACCEPTANCE.md | ebf229b622fa90d7501adcffa4083b17e7ab65e4 | 17–27 | 2026 |
| F | docs/POLITICA_CONECTIVIDADE_HABITUAL.md | 9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389 | integral | 3289 |
| F | docs/LOGISTICS_CONTRACT.md | 7af5a839b6bd78973522d8cb3406057c75aa8ff8 | 28–39 | 4164 |
| C | data13_evidence_validation.py | 1ee023fd295e8c277962b1e7febb57884eb11b76 | 53–190 | 6329 |
| C | tools/base04e_admission_triage.py | 89c5f097e5118d86852d75a1c68199e37c84cf08 | 53–143 | 4895 |
| C | tools/base04e_week_registry.py | 7642dc199dbd9b7eea15b77c65b78cfef9cd3fdf | 128–235 | 6794 |
| C | tools/base04e_week_service_review.py | 8afab766e430081d5a263bc97d9996eec9b43019 | 61–148 | 3799 |
| C | data52_research_manifest.py | 62e3fac47886ac8ec8352180b702b7abb6ac514b | integral | 3552 |
| T | tests/test_base04e_admission_triage.py | 8225a923ae9480e49c0f5abc8854a9a9a9e29129 | integral | 1278 |
| T | tests/test_base04e_week_registry.py | 75c09c82f9a38b7965927d34b9f1d4e27a6f9bf6 | integral | 1069 |
| T | tests/test_data61a_integrity.py | 45e0fe5694c97de2418cd6679ea28ad96bf3c748 | 10–42 | 1772 |

Total Q2: D+F=32569; F=7453; C=25369; T=4119; total=62057; 17 seleções.

## PRE Q3 — qualidade comercial e vida cotidiana

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | 0a98260b69e3c14e63319d0ac37299d4d96b3e5c | integral | 4195 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | 99f9d2194cf97fd26f7bfa3ce177cad3baf246ce | 41–59 | 3390 |
| D | docs/prompts/FIN15B_HOUSING_COST_CONSOLIDATION.md | 38745033ef538c94555e18e24b4eee144ae7962a | integral | 14524 |
| D | docs/audits/FIN15B_METHOD_REVIEW.md | 5a81ffdb1e0c4c4442dcb69c656a05d4b6efad67 | 14–65 | 15088 |
| D | docs/audits/FIN15B_B4_CONSOLIDATED_WINDOW_SENSITIVITY.md | 6c0b645a131d5c0e03cb7c3f4865d01ee040e9b8 | integral | 10984 |
| D | docs/audits/FIN15B_TECHNICAL_REVIEW_AND_SUFFICIENCY.md | e7b55a34a50ed86c8ec2b9a1cdd6da02258fe0c3 | 26–39 | 6263 |
| D | docs/audits/FIN11A_TOURISM_EVIDENCE.md | 61fb9ffc92f0e365b180948cf67e0b44517fe525 | 39–57 | 3956 |
| D | docs/audits/FIN11B_MAJOR_EXPENSE_EVIDENCE.md | d920730262cf3977fc761f8259ed18a7babc7078 | 71–93 | 9438 |
| F | docs/FINANCIAL_CONTRACT.md | 25afbb892ddf9cf3f0fe91131ca5e92626c46a79 | 31–58 | 10657 |
| F | docs/FINANCIAL_CONTRACT.md | 25afbb892ddf9cf3f0fe91131ca5e92626c46a79 | 73–82 | 4340 |
| C | housing_finance_model.py | 523289d19a0abec53601fcac9744d34c2e9b2e80 | 662–765 | 5805 |
| C | data26a_housing_evidence_model.py | b8da95abc05f7603aaedaac6e2054decddb08add | 335–460 | 8090 |
| C | housing_short_stay_research_model.py | a17c5f7e5db22c10dc1e3cbc3c7794d179253dd4 | 43–163 | 6357 |
| C | data8_attraction_evidence_model.py | 6186cf02e0a5cf846036f42a7b677309bf3a02de | 64–147 | 4050 |
| C | tourism_visit_evidence_model.py | d7168c942d10d96d7c3d156dbc1f93b661ba24be | 81–148 | 3107 |
| C | ux132c2_living_coverage_model.py | 23edb69ab18a285abb351bdce0dde84a392d0325 | 24–90 | 3492 |
| T | tests/test_fin15b_housing_method.py | b8c91eda918cc17e9b841057d5aca6dc857ca326 | 16–84 | 4683 |
| T | tests/test_fin06c1_cost_of_living.py | 836c4978a0ffc7103818377a807edef044e80914 | 9–86 | 4674 |
| T | tests/test_data8_attraction_evidence_model.py | cc987a503a3ab707bdb36180f8a74fb591ff197e | 25–97 | 4039 |

Total Q3: D+F=82835; F=14997; C=30901; T=13396; total=127132; 19 seleções.

## PRE Q4 — cobertura e suficiência

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | 0a98260b69e3c14e63319d0ac37299d4d96b3e5c | integral | 4195 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | 99f9d2194cf97fd26f7bfa3ce177cad3baf246ce | 41–59 | 3390 |
| D | docs/prompts/DATA24_UNIFIED_RESEARCH_COVERAGE.md | 619478dbac8676b40c68db34416c487249559977 | integral | 3648 |
| D | docs/prompts/DATA47D_DECISION_SUFFICIENCY.md | 8f3f446b082c1bd01c161f9a9b34384a4916ffd1 | integral | 12987 |
| D | docs/audits/DATA64_SUFFICIENCY.md | 6a68f5db2bde7d7c5b1acc87c9c3acb173439da9 | integral | 10103 |
| D | docs/audits/BASE04E_FINAL_ACCEPTANCE.md | ebf229b622fa90d7501adcffa4083b17e7ab65e4 | integral | 4085 |
| F | docs/PLANNING_CONTRACT.md | b900b39dddef45e7239fa89744bc8a8e37bfc597 | 17–42 | 7775 |
| F | docs/LOGISTICS_CONTRACT.md | 7af5a839b6bd78973522d8cb3406057c75aa8ff8 | 40–51 | 3516 |
| C | data24_coverage_model.py | 9563a17d1d6021ffc7acd01621663f7bd0a5ffda | integral | 3489 |
| C | data47d_decision_sufficiency_model.py | 3ba37cb298773285ba0a517e6e88270ea54052b1 | 43–190 | 8501 |
| C | ux133a_coverage_model.py | 91f75ded0108088f13a9fa8fe7db1eb23206849d | 13–140 | 6947 |
| C | rec11_evidence_model.py | 215d042dd2d573e22e6248ebe7e3308eae89aced | 193–258 | 3775 |
| C | tools/data64_sufficiency.py | 6352b59524462ccde3ed2dd275426259a9eb551e | 147–267 | 7897 |
| T | tests/test_data47d_decision_sufficiency.py | df44d19969fde6c41697223b3c1c7e1c6e653a28 | 47–116 | 4442 |
| T | tests/test_data64_sufficiency.py | 3b2a7d2978c4c9154fe8e55a7ad1114c341efbb6 | 26–98 | 3794 |
| T | tests/test_ux133a_coverage.py | 87cc8d0a745366027a41d0da318af238d94e0cb7 | 27–68 | 2883 |
| T | tests/test_rec11b_evidence_levels.py | b81ad5c1a82d85cbd15253d1c7b4314a18bad366 | 51–111 | 3507 |

Total Q4: D+F=49699; F=11291; C=30609; T=14626; total=94934; 17 seleções.

## PRE Q5 — reprodução e review de dados

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | 0a98260b69e3c14e63319d0ac37299d4d96b3e5c | integral | 4195 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | 99f9d2194cf97fd26f7bfa3ce177cad3baf246ce | 92–116 | 3093 |
| D | docs/audits/DATA61A_EVIDENCE_INTEGRITY.md | 0d39dab7f76cd895b4569580d11073bb7f81f213 | integral | 2539 |
| D | docs/audits/DATA64_SUFFICIENCY.md | 6a68f5db2bde7d7c5b1acc87c9c3acb173439da9 | 68–75 | 2150 |
| D | docs/audits/BASE04E_FINAL_ACCEPTANCE.md | ebf229b622fa90d7501adcffa4083b17e7ab65e4 | integral | 4085 |
| D | docs/audits/FIN15B_TECHNICAL_REVIEW_AND_SUFFICIENCY.md | e7b55a34a50ed86c8ec2b9a1cdd6da02258fe0c3 | 35–40 | 2231 |
| F | docs/ARCHITECTURE_CONTRACT.md | 51ad5140080ab26e524e01666efcad50399a818f | 57–64 | 2408 |
| F | docs/POLITICA_CONECTIVIDADE_HABITUAL.md | 9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389 | integral | 3289 |
| C | tools/data61a_replay_artifacts.py | 2548350a1d34d2e0b7baf65ba65a27bc7a0bb959 | integral | 7521 |
| C | data52_research_manifest.py | 62e3fac47886ac8ec8352180b702b7abb6ac514b | integral | 3552 |
| C | tools/validate_research_data.py | a346099cfafc3bb8faf90acbe40f9502de299897 | 17–97 | 4535 |
| C | .github/workflows/data64-sufficiency.yml | ea95e7a8aa7c558c1940efaf3c0137e6933df371 | integral | 2005 |
| C | .github/workflows/validate.yml | 53f1e6017e2a8f7b7504dc6409eca91e260ef0d8 | integral | 2788 |
| T | tests/test_data61a_integrity.py | 45e0fe5694c97de2418cd6679ea28ad96bf3c748 | integral | 2419 |
| T | tests/test_data64_sufficiency.py | 3b2a7d2978c4c9154fe8e55a7ad1114c341efbb6 | 26–98 | 3794 |
| T | tests/test_base04e_week_registry.py | 75c09c82f9a38b7965927d34b9f1d4e27a6f9bf6 | integral | 1069 |

Total Q5: D+F=23990; F=5697; C=20401; T=7282; total=51673; 16 seleções.

## Gate A — PRE congelada

| Tarefa | D substituível | F fixa | C | T | Seleções | Total |
|---|---:|---:|---:|---:|---:|---:|
| Q1 | 22585 | 17957 | 9106 | 3986 | 14 | 53634 |
| Q2 | 25116 | 7453 | 25369 | 4119 | 17 | 62057 |
| Q3 | 67838 | 14997 | 30901 | 13396 | 19 | 127132 |
| Q4 | 38408 | 11291 | 30609 | 14626 | 17 | 94934 |
| Q5 | 18293 | 5697 | 20401 | 7282 | 16 | 51673 |
| Total | 172240 | 57395 | 116386 | 43409 | 83 | 389430 |

Documentação total PRE (D+F) = 229635 bytes; código/testes = 159795. 83 seleções congeladas antes do candidato. A medição de Q3 usa três arquivos de testes no proxy (exclui leitura suplementar de test_housing_short_stay_research_model.py para limitar lote); inspeção anterior permanece registrada. Todo F/C/T fica igual no POST. Para pesquisa dirigida, substituir D por AGENTS atualizado, mapa do candidato e seção Q correspondente, conservar fontes originais para evidência e histórico. A escolha dirigida favorece recuperação por tarefa; não mede tokens, custo ou tempo real nem garante equivalência de interpretação independente. Gabarito 20 critérios refinados nos incrementos anteriores; Gate A concluído, sem criação do candidato até este commit.

## Gate B — candidato revisado e paridade dirigida

[RESEARCH_CONTRACT.md](../RESEARCH_CONTRACT.md), blob 5aebfe61999805338d8a60b9d93cedb3cc7d41a8, 22650 bytes; candidato b7d2d84, refinamento 6959031. POST por tarefa: AGENTS projetado 4607 bytes + mapa 1–16 (1767 bytes) + seção correspondente + F fixo. C/T fixos 159795 bytes. Fontes originais preservadas; números de snapshots exigem consulta original, não reconstrução pelo resumo.

| Tarefa | Seção | Bytes seção | F | Docs PRE | Docs POST projetado |
|---|---|---:|---:|---:|---:|
| Q1 | 17–26 | 3550 | 17957 | 40542 | 27881 |
| Q2 | 27–36 | 4191 | 7453 | 32569 | 18018 |
| Q3 | 37–46 | 5463 | 14997 | 82835 | 26834 |
| Q4 | 47–56 | 4428 | 11291 | 49699 | 22093 |
| Q5 | 57–66 | 3246 | 5697 | 23990 | 15317 |
| Total | | | 57395 | 229635 | 110143 |

Docs −52.04%; contexto total 389430→269938 (−30.68%). 73 ocorrências de links (5 âncoras), todas resolvidas literalmente na árvore completa; não valida conteúdo de URLs externas. Proxy dirigido, não consumo real de tokens/latência.

| Critério congelado | Localização e paridade |
|---|---|
| Q1.1 | Adequação da fonte — A/B/C editorial, ID, indicador, período e licença |
| Q1.2 | Escopo — universo público vs cesta, BASE04A e Paris específico |
| Q1.3 | Coleta — lote, fonte, política, diagnósticos e não promoção |
| Q1.4 | Direitos e rastreabilidade — original, append, hash e privacidade |
| Q2.1 | Contrato específico — helper/schema vs observação, sentido e política |
| Q2.2 | Amostras e composições — pares explícitos, relógios, calendário e conexão |
| Q2.3 | Reconciliação — manifesto DATA52, identidade, não sobrescrita, exceção pinada |
| Q2.4 | Validação e níveis — REC11, propósitos, independência e CI |
| Q3.1 | Hospedagem e termos — mensal, data, ocupação, encargos e trabalho remoto |
| Q3.2 | Amostra e robustez — alias, agrupamento, mediana, sensibilidade, Itália |
| Q3.3 | Componentes — consumo, ingresso, acesso, clima e vida urbana |
| Q3.4 | Aceite — suficiência comercial distinta da técnica e limites |
| Q4.1 | Denominador e estado — DATA24, UX132/133, direção e escopo |
| Q4.2 | Fila e bloqueios — DATA47D B+C, REC05 e confirmações futuras |
| Q4.3 | Suficiência e sensibilidade — DATA64/BASE04E, reabertura focal |
| Q4.4 | Consumidores — limites e autoridade, REC11 sem novo veto |
| Q5.1 | Baseline e delta — universo, razões, rejeições e revisão |
| Q5.2 | Reprodução — ZIP/feed/hash, checkouts, arquivo privado/expirável |
| Q5.3 | Review formal — classificação, validação e CI sem garantia de verdade |
| Q5.4 | Encerramento — aceite, limites, confirmação 2027 e DOC02E/F |

20/20 critérios rastreados (avaliação dirigida, não independente). Sem autorização para exclusão ou nova coleta. Gate B favorável; roteamento e CI final ainda pendentes.

## Gate C e review formal dirigido — 16/12/2026

Roteamento AGENTS fc2c2c025f116cb87d5be4f42832f4121121565b (4607 bytes, conforme projeção), índice 59853add67baabcd44bcb3bbb4eafddf7e34c6db, contrato 5aebfe61999805338d8a60b9d93cedb3cc7d41a8 (22650 bytes). POST dirigido confirmado 110143 bytes docs (−52,04%) e 269938 total (−30,68%); 159795 bytes de código/testes e 57395 docs fixos invariantes. Cabeçalho de aceite, se autorizado, requer recontagem.

Árvores completas da baseline 5818ed983dd8d7fb3925cd09322e7cd9ab8f2173 e HEAD 081b2b9fdbbf66b90e2a5358d2994a9e646da742: 2037→2040 blobs; dois Markdown modificados (AGENTS/índice) e três adicionados (prompt, contrato, auditoria); zero remoções, zero mudanças não Markdown, árvores não truncadas. Main alinhada, behind=0; 73 links (5 âncoras) sem ausência literal. Sem sobreposição de caminhos com PRs abertos #495 UX156 (11 arquivos), #493 FIN16 (20), #367 REC12D4 (1), #365 REC12D2 (1), #287 UX134 (5). FIN16 segue pesquisa em andamento, pode alterar amostra/termos e não deve ser antecipada como comportamento integrado. Revalidar semanticamente se integrar antes deste PR.

### Parecer formal
Revisão dirigida dos 20 critérios e dos contratos de domínio referenciados. Releituras: DATA50A 1–16, BASE04A 1–22, DATA13 129–190, data26a_housing_evidence_model 439–533, housing_finance_model 72–143, DATA64 85–146, UX132 89–136 e REC11 127–192. Os seguintes achados documentais foram corrigidos em 695903192ab52bffb390f722ad875fb3b79be410 e recontados no Gate B. Não se trata de nova revisão de cada registro de mercado/GTFS.

| Severidade / situação | Achado | Correção |
|---|---|---|
| Média — corrigido | Restrição à combinação de fontes ampla demais: triagem não pode inferir pares de linhas isoladas, mas composição entre feeds pode ser admitida pelos contratos | Exigir par explícito na mesma data e distinguir composição validada de soma arbitrária |
| Média — corrigido | Qualificação mensal e aplicabilidade à duração estavam implícitas | Critério _qualified_monthly_offer e gate separado para duração/limites; máximo negociável não basta |
| Média — corrigido | Recorte de pesquisa BASE04A precisava preservar Paris, universo em pesquisa e exclusão da Itália do escopo francês | Regra localizada nesse lote, piloto e cache/limites, tentativa ≠ consulta ≠ admissão |
| Média — corrigido | Retorno não avaliado estava confundível com lacuna e inconclusivo | Matriz reversa exata, recuperação esparsa e not_assessed explícitos |
| Baixa — corrigido | REC11 nível A exigia descrição da igualdade de amostra/serviço e independência exata; D precisava explicitar discrepâncias | Precisão de estação/relógio/serviço/provedores e D sem seleção válida |
| Baixa — corrigido | Mediana FIN08 poderia ser confundida com central de despesa integral proposta no FIN15B | Identificar mediana de aluguel e componentes associados, manter escopo FIN vigente |
| Limitação residual — não bloqueante | Não houve nova coleta, verificação contemporânea de preço, reexecução de backup privado ou auditoria independente | Contrato preserva limites, F/C/T invariantes, históricos continuam fontes de números; FIN16 permanece separado |

Sem achado crítico/alto comprovado ou bloqueador documental conhecido. Paridade dirigida 20/20; não afirmar ausência de toda falha possível ou validade atual de todas as fontes. Parecer favorável condicionado à CI completa do HEAD final e ao aceite explícito do mantenedor antes de promoção/merge. Nenhuma exclusão autorizada; DOC02E deverá comprovar equivalência, dependências e recuperação antes de solicitar autorização.

## Aceite do mantenedor e Gate D — 16/12/2026

Autorização explícita de merge recebida. CI 49915347221 do HEAD revisado e313cc0135f8ec019a1d99794ee36b28ceb8a089 aprovada (checks, quatro shards, validate: 6/6). Contrato e índice promovidos; somente mudança de estado documental, sem alteração de regra. Novo cabeçalho acrescenta 76 bytes por tarefa; POST final documental 110523 bytes (−51.87%), total 270318 bytes (−30.59%). F/C/T e demais recortes invariantes. Contrato blob 56c24de37f95c29810c1112c286684e49e6a5fee, índice blob 7294f71febbb27b061494ea0cdba326fb85afd27. Revalidar CI do HEAD de encerramento e alinhamento com main antes do merge. Sem nova pesquisa, replay privado, exclusão ou autorização de limpeza DOC02E.
