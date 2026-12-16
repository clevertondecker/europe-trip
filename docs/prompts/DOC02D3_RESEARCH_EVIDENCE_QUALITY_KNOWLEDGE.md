# DOC02D3 — Pesquisa, proveniência, qualidade e suficiência dos dados

## Objetivo e limites

Última consolidação temática DOC02, após DOC02D2 #494. Baseline integrada `5818ed983dd8d7fb3925cd09322e7cd9ab8f2173`: 2037 blobs, 553 Markdown, árvore não truncada. Atue como Staff Engineer responsável pela qualidade de dados e pesquisa verificável; transformar especificações e decisões dispersas em orientação seletiva, sem reescrever evidências históricas, criar dados, repetir coleta externa, alterar comportamento ou certificar atualidade de observações. Código/testes integrados, evidência original e decisões aprovadas prevalecem; divergências são registradas, não corrigidas funcionalmente neste PR.

Preservar [política de conectividade habitual](../POLITICA_CONECTIVIDADE_HABITUAL.md), [catálogo de fontes](../CITY_RESEARCH_SOURCE_REGISTRY.md), [LOG](../LOGISTICS_CONTRACT.md), [FIN](../FINANCIAL_CONTRACT.md), [PLANNING](../PLANNING_CONTRACT.md), [ARCH](../ARCHITECTURE_CONTRACT.md), [UX](../UX_CONTRACT.md), sem duplicar contratos de domínio. Reutilizar DOC01/DOC02A; manter ledgers, manifests, hashes, URLs, extratos, condições, resultados negativos e QA histórico. Não republicar extratos de terceiros sem direitos; nenhum plano privado, credencial, dado pessoal, operação autenticada, API paga, TinyFish ou pesquisa de preços/rotas nova. Não modificar nenhum código, dado, teste, CSS, workflow ou configuração; não excluir documentos.

Concorrentes iniciais: #495 UX156, #493 FIN16, #367 REC12D4, #365 REC12D2, #287 UX134. A pesquisa ainda aberta não é resultado integrado. Revalidar sobreposição literal/semântica antes de cada gate e merge.

## Protocolo

1. Inventariar por domínio, rastrear natureza/autoridade: catálogo de descoberta, observação, evidência qualificada, referência editorial, hipótese, evidência de bloqueio e auditoria. Ler fontes originais seletivamente, verificar produtores/testes e consumidores, preservar limites históricos.
2. Congelar cinco tarefas Q1–Q5 e 20 critérios refinados por código/testes; PRE com caminhos, blobs, intervalos, bytes UTF-8 e seleção repetida por tarefa. Docs fixos de domínio, código e testes idênticos no POST; explicar leituras suplementares e avaliação dirigida se não independente. Não alegar economia real de tokens/latência.
3. Candidato único de orientação se demonstrar ganho. Reutilizar contratos existentes; link a política obrigatória, fontes/ledgers e pontos de entrada; não criar uma segunda taxonomia de evidência ou motor de recomendação.
4. Após paridade, roteamento curto no AGENTS e índice, árvore comparada com main, links verificados, revisão formal por severidade e CI final completa. Nenhuma exclusão antes da DOC02E e autorização individual.

## Q1 — Planejar pesquisa e selecionar fontes
1. Hierarquia, adequação da fonte ao dado, fonte primária/secundária/lead, data, período, lugar, unidade e limites; não confundir catálogo de fontes com dados verificados.
2. Escopo comparável e identidade canônica cidade/destino/estação/propriedade/serviço; população/denominador, fase e objetivo; todas candidatas preservadas, não escolher universo a posteriori.
3. Pesquisa em lotes, priorizar lacunas materiais, fontes oficiais/Transitous/GTFS para logística quando pertinente, não confundir query sem resultado com inexistência de serviço; registrar alternativa e bloqueio sem inventar.
4. Licença, termos, privacidade, custos e reprodutibilidade; preservar original/identificador/URL/data/hash quando disponível, sem publicar segredos ou extratos indevidamente.

## Q2 — Admitir, reproduzir e reconciliar evidência
1. Contrato de proveniência e campos obrigatórios por tipo; validação estrutural vs semântica, orientação/tempo/calendário/identidade conforme LOG; ausência distinta de zero e observação de hipótese.
2. Admissão de composições e amostras: relógios, calendário, permissões, conexões, feed/revisão, origem/terminal; replay de extrato não prova operação real, política habitual continua obrigatória.
3. Idempotência/deduplicação, fontes e hashes, registro de rejeição/correção, conservar estado anterior e medir mudanças; não substituir evidência melhor por observação parcial nem reconstruir dados sem origem.
4. Validadores e gates: testes de schema/contrato, baselines, diferenças de catálogo, provenance e replay offline; distinguir resultado do CI de revisão de conteúdo e evidência manual.

## Q3 — Pesquisa comercial, turismo e vida cotidiana
1. Moradia: unidades físicas e operadores distintos, preço datado vs mensal/total/diária, ocupação/duração/tipo de contrato, encargos/caução/serviços, acesso e critérios de trabalho remoto; FIN é autoridade. Não extrapolar observação incompatível.
2. Qualificação e robustez: separar leads, contextual, candidato/central, cotação e hipóteses; janela e escopo comercial, duplicidade, independência, sensibilidade/leave-one-out quando justificável; não certificar faixa robusta por contagem bruta ou menor preço.
3. Alimentação, atrações, entradas, transporte local, vida urbana/coworking/aeroportos: escopo e cobertura por componente, observação vs cesta/consumo, custos desconhecidos, acesso/condições não comprovados; não generalizar localização ou oferta.
4. Encerrar rodada com qualidade explícita, amostra suficiente ou insuficiente por objetivo, limites e estratégia alternativa; não repetir indefinidamente consultas idênticas, não transformar entrega técnica em aceite comercial.

## Q4 — Cobertura, lacunas e suficiência decisória
1. Distinguir inventário documental, cobertura por requisito/componente/par/ocorrência, qualidade, recomendação e viabilidade; mesma cesta e denominador; diagnosticar sem preencher lacunas por inferência.
2. DATA47D B+C e leads/filas: baseline, exploração focal, elegibilidade de aprofundamento, bloqueios REC08, decisões de cenário e confirmação futura; distinguir ausência do produtor/entrada vazia/incompatibilidade; não excluir cidades por lacuna.
3. DATA64 e BASE04E: comparar universos/limiares e sensibilidades, suficiência condicional, parada da coleta ampla e reabertura focal quando material; Paris/ida e retorno/visita nominal não viram garantia. Resultados históricos não são estado atual.
4. Consumidores de UX132/133 e REC05/11: cobertura não é nota de qualidade, escopo efetivo e estado de pesquisa, requisitos e ressalvas visíveis; PLANNING/LOG governam recomendação, nenhuma promoção de candidato/TripPlan automática.

## Q5 — Review de pesquisa e governança de evidências
1. Baseline fixa, universo e denominador, auditoria de diffs, entradas/saídas/rejeições por lote e deltas por componente; preservar casos indeterminados e evidência histórica.
2. Reproduzir por manifest/hash, scripts e versões de fonte; distinguir arquivos públicos, backup privado e artefatos expiráveis; recuperação possível não significa redistribuição autorizada.
3. Review formal de evidência por severidade, checar amostras e casos extremos, corrigir e revalidar CI completa; não declarar cobertura/qualidade por pipeline verde, não mudar critérios para passar.
4. Documentar suficiência e lacunas residuais, decisões do mantenedor, próximos passos e exceções; revalidar datas/condições reais em 2027; nenhuma exclusão automática ou migração de evidência. DOC02E/F têm gates separados.

## Fontes iniciais localizadas
- CITY_RESEARCH_SOURCE_REGISTRY, DATA13/24/26/47/50/51/52/54/55/57/61/63/64, BASE04A–E, FIN15B, REC11/REC12, DQ20/21/30/31, UX132/133 e política habitual.
- evidence_validation.py, data13_evidence_validation.py, data47d_decision_sufficiency_model.py, data24_coverage_model.py, rail_evidence_unified_model.py, rec05_priority_research_model.py, rec11_evidence_model.py, data26a_housing_evidence_model.py, housing_short_stay_research_model.py, base04b_candidate_evidence_model.py, ux132*/ux133a_coverage_model.py. Confirmar árvore e produtores reais.
- tools/validate_research_data.py, tools/data64_sufficiency.py, tools/audit_transitous_quality.py, tools/data61a_replay_artifacts.py, tools/base04e_week_coverage.py, tools/candidate_coverage_audit.py; manifests/fixtures e testes pertinentes. Não inferir operação atual de scripts históricos.
- DATA61A_EVIDENCE_INTEGRITY, DATA64_SUFFICIENCY, BASE04E_FINAL_ACCEPTANCE, FIN15B_TECHNICAL_REVIEW_AND_SUFFICIENCY: documentos de decisão/limites, não dataset atual.

## Gates
A. Inventário e gabarito dirigido fechado, PRE reproduzível antes do candidato.
B. 20 critérios rastreados, links válidos, POST comparável e ressalvas; se ganho não demonstrado, ajustar estratégia.
C. Roteamento AGENTS/índice após paridade; comparar árvore completa com main, zero mudança funcional/exclusão, concorrência.
D. Review formal, correções, CI do HEAD com checks, quatro shards e validate, aceite explícito para promoção/merge. Draft até aceite. Não promover pesquisa nova nem apagar históricos.
