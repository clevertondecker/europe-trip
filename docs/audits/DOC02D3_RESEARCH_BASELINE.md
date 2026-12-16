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
