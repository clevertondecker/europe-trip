# UX137C — Comparação e escolha da cidade-base

## Fase 3 — objetivo e problema do usuário
Entender ganhos, perdas e lacunas para 2–5 bases, com logística e custo comparáveis, sem criar outro ranking ou motor.
## Escopo, dependências e não objetivos
PR #417; C01–C08. Gate anterior aprovado: predecessores necessários integrados ou dispensados com evidência e aprovação; eventual reordenação autorizada. Base temporária QA02B enquanto não integrado; sincronizar/retarget main antes de executar. Arquivos de partida: rec03a_suggestions_ui.py, rec03b_handoff_ui.py, rec12c_grouped_outings_ui.py, ux87_inline_base_comparison_ui.py, ux113_comparison_panorama_ui.py, rec08_economic_comparison_ui.py, city_decision_ui.py, benchmark UX135 e renderizadores UX136. Não ampliar escopo, alterar regra de negócio ou abrir PR extra; outras fases têm seus próprios gates.
## Gate de necessidade e protocolo comum
Ler [QA02B — roadmap, gates, QA e protocolo](../qa/QA02B_VISUAL_AUDIT.md). Não iniciar implementação sem revalidar IDs, confirmar causa/sobreposição, apresentar escopo residual e obter aprovação. Implementar, reduzir, converter em regressão ou dispensar; respeitar gate anterior e autorização de merge/avanço. Usar registro do módulo em `docs/qa/implementation/UX137C.md` para resultados/evidências, não duplicar auditoria. Critérios abaixo são para problemas residuais ou regressão; não obrigam redesign. Comparar jornada/interações/contexto antes/depois, não apenas scroll/altura.

## Subetapas de implementação (somente após gate de necessidade)
1. Confrontar DATA51C3, REC12B/C, REC12D1 #364 e D3 #366 (merged), REC08/09, DATA47E, UX136/136A/136BC/136D/136E, FIN06C2 e REC12D4 #367 (aberto). Por dimensão, identificar autoridade, superfície já entregue, dificuldade da jornada e sobreposição. Se #367/C já resolvidos, recomendar reduzir, dispensar ou converter em regressão; não fechar #367 nem exigir #365/#367 como dependência automática.
2. Sem novo redesign: escopo confirmado, seleção 2–5, comparação das diferenças relevantes de logística, moradia, custos, rotina e lacunas, escolha/confirmar base e encaminhar a Planejar; preservar produtores canônicos, métricas/unidades/denominadores/ressalvas.
3. Melhorar somente residuais comprovados de legibilidade, seleção, contexto e decisão. Não criar ranking/score/indicador/cálculo sem necessidade e aprovação separada. Não inferir economia ou cobertura 2027.
4. Preservar degradação parcial e adoção oficial explícita. Validar perfil/revisão/cancelar/adotar, paridade REC12B, DATA51C3/DATA47E, REC08, FIN06C2 e benchmark pertinente. Se tudo resolvido, apresentar regressões e proposta de dispensa.

## Critérios específicos e rastreabilidade
| ID (achado no QA02B) | Comportamento esperado / critério de aceite | Teste/regressão |
|---|---|---|
| C01 | Escopo confirmado resumido uma vez e editável; seleção 2–5 e CTA juntos; confirmar escopo não altera TripPlan. | D/M compare/catalog/suggestions; AppTest confirmar/editar/back. |
| C02 | Qualificação, elegibilidade e cobertura distinguíveis; imperdíveis e lacunas por cidade; metodologia acessível; classificação REC12B igual. | D/M catálogo/sugestões; paridade cesta pública e 34 bases se relevante. |
| C03 | 2/3/5 bases com métricas e unidades/denominadores comuns, par selecionável no contexto, logística/moradia/custos/rotina/lacunas identificáveis; nenhuma duplicação REC12D4 ou UX136. | D/M/U resumo 2/3/5; troca par, benchmark e paridade REC12B. |
| C04 | 390px sem overflow global; bases e destinos acessíveis, ida/retorno, local/pernoite, divergência, imperdíveis e ausência preservados. | D/M/U logística; testes direcionais e REC12D1/D3, denominadores. |
| C05 | Subtotal parcial mostra rubricas e escopo incluído/excluído junto do valor; moradia/faixa/amostra e passeios conhecidos/pendentes distintos; não inferir economia nem somar incompatíveis. | D/M/U custos; paridade REC08/DATA47E/FIN06C2, moeda/casal e direção. |
| C06 | Internet/turno/coworking legíveis, não confirmado explícito; fontes e dados de rotina preservados. | D/M rotina; casos conhecido/ausente e tabela acessível. |
| C07 | Prévia financeira indisponível não bloqueia logística/rotina; alerta útil e ausência não vira zero. Se já satisfeito, apenas regressão. | D comparison-partial e erro injetado; snapshot TripPlan. |
| C08 | CTA de revisão oficial legível, contexto preservado; cancelar mantém plano, só confirmação muda base. | D/M summary e baseline perfil/revisão; AppTest cancelar/adotar e snapshot. |
## Condição de encerramento — Gate Fase 3
Usuário distingue vantagens, desvantagens e pendências de 2–5 bases, com paridade de cálculos/classificação e adoção oficial só mediante confirmação explícita; decisão registrada sobre sobreposição com #367.
Registrar resultados/evidências por ID, testes, justificativa dos não implementados, riscos e decisão de gate conforme QA02B. Escopo reduzido/dispensado exige aprovação explícita; não avançar nem mergear automaticamente.

## Contrato executivo residual aprovado após UX137B
Atue como Staff Software Engineer e especialista em UX/UI. Main c848866 ou posterior, PR #417. Implementar somente C01 (escopo confirmado recolhível e seleção acessível), C04 (conter matriz de esforço, rolagem local focável e indicativa, 390px sem overflow global) e C06 (rotina legível em cards, mesmos campos, fontes e ressalvas). C02/C03/C05/C07/C08 regressão e preservação; não criar ranking, cálculo, outro motor ou alterar TripPlan. REC12D4 sobreposto: recomendar dispensa, manter #367 aberto até decisão do usuário. Testar quantidade/ordem de cidades, campos, missing vs zero, isolamento de falha econômica, comparabilidade, seleção/revisão e navegação. QA01, convencional e global verdes; C04 tem gate explícito. Evidências reais antes/depois e limitações; sem ampliar escopo e sem merge automático.
