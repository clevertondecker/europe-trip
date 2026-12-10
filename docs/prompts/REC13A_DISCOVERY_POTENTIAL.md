# REC13A — descoberta de cidades-base por potencial e lacunas

Atue como Staff Software Engineer e especialista em Python, Streamlit, UX/UI e evidências. Base: main fb62231c87e8060e7ee23f4a87e9348945cd7dc8, DATA52 mergeado.

## Objetivo
Não ocultar uma cidade favorável pela ausência de pesquisa de um destino, mesmo imperdível. Separar compatibilidade observada, cobertura utilizável e maturidade da investigação. Usar exatamente os destinos e prioridades confirmados.

## Impacto e arquitetura
- REC10/REC12B, REC02/REC07, DATA46B/DATA47D, DATA51A/C1/C2A e benchmark compartilham a qualificação estrita. Preservar seus contratos, baselines, filas e fingerprints; não alterar a autoridade da evidência.
- Criar projeção pura REC13A, somente para descoberta REC03A, reutilizando o resultado canônico. Sem nova matriz, novas fontes ou tempos estimados.
- REC03B/REC04: manter seleção explícita, limite de cinco, handoff e adoção. REC08/REC09/FIN, roteiro, agrupamentos REC12C, projeções direcionais e Minha comparação não sofrem promoção de evidência nem mudança de estado. Não alterar plano oficial, favoritos ou persistência.

## Regras
- Recomendada para investigar: REC10 recommended e cobertura completa.
- Forte candidata: >=80% de cobertura utilizável simples, proximidade observada favorável, sem sinal desfavorável, com lacunas. A cobertura ponderada continua visível, mas não é veto de descoberta.
- Promissora: >=50% simples e sinal favorável sem predominância desfavorável.
- Alternativa para investigar: >=80% simples sem desvantagem robusta, ou >=50% e teto teórico suficiente para atingir o limiar de proximidade. Não afirmar alta compatibilidade.
- Baixa compatibilidade observada: maioria estrita do escopo inteiro com tempos conhecidos >180 min.
- Demais: potencial indeterminado, acessíveis no catálogo.
- Preservar proximidade gradual REC12B, limites de confiança e distinção entre local, disputado, parcial e inconclusivo. Usar teto matemático DATA46B, nunca imputar tempos. Imperdíveis pendentes aparecem primeiro nas lacunas; não são veto de descoberta. Ordenar por proximidade de escopo comum e cobertura, sem ranking geral.
- UI: contadores por grupo, filtro de grupo, paginação de quatro, alertas e lacunas visíveis, estado e seleção preservados. Não alterar Minha comparação.
- CLI: comparação antes/depois no cenário público REC12, Paris obrigatório opcional. Não alegar que reproduz a seleção privada. Testar 14/15 com imperdível pendente, fronteiras 50/80%, amostra pequena, desvantagem robusta, disputas, local, ausência de mutação, catálogo e navegação. CI, benchmark e Visual QA sem relaxar gates. Não coletar dados novos ou mergear automaticamente.

## Ajustes do review
Separar completude de candidata forte do limite otimista para REC10 recommended (cobertura simples/ponderada, imperdíveis, proximidade e maioria longa). Resumo apenas de ida, um par cidade/destino; não reativa DATA47D. Filtros não alteram CHOICE. Cartões exibem até duas lacunas e expansão para todas. CLI local: `python -m tools.audit_rec13a_discovery --scope-json /caminho/local.json` com lista de objetos destination_id/priority (IDs europeus exatos, prioridades must_visit/interested/maybe/planned_only); não versionar dados privados.

QA visual candidato desktop/mobile separado do comparativo, com capturas do resumo, filtro Vianden, candidata Saint-Louis e seleção explícita. Não relaxar paridade existente. A fixture é pública com Vianden imperdível, não reproduz dados privados.
