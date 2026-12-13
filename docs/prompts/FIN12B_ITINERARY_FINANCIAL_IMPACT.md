# FIN12B — Visibilidade do impacto financeiro das decisões do roteiro

## Objetivo e dependência — revisão integrada 13/12/2026

Atue como Staff Software Engineer especialista em Python, Streamlit, UX de planejamento financeiro e arquitetura pragmática. Base da proposta: main 04391fd; revisão do mantenedor sobre 42db325 e dbec354. Estratégia aprovada conceitualmente. Iniciar somente após a integração e validação dos contratos necessários da FIN12A #465 (proposta revisada 7e72901), atualizar branch com main e respeitar UX139–143. Esta revisão é apenas documental.

Objetivo: ao adicionar, remover ou reorganizar destinos, experiências, datas ou grupos, entender quanto muda nas despesas conhecidas, o que permanece necessário, o que está a pesquisar e qual o efeito na recomendação. Não construir uma plataforma financeira, reproduzir o dashboard em cada destino ou adicionar etapas obrigatórias.

## Coordenação com UX146 (#469) — limite explícito de responsabilidades

Revisão de escopo após FIN12A mergeada (`acd6cc2`) e UX145 (#468, main `2c6d241`). A UX146 possui proposta documental concorrente de consulta compacta de passeios e cotações. Não executar dois redesigns da mesma interface.

- **FIN12B** é proprietária do impacto de uma ação sobre o roteiro: preparação do candidato, revisão antes/depois, confirmação, cancelamento, tratamento de prévia obsoleta e feedback confirmado. Integrar aos editores existentes de inclusão/remoção/experiência, data, duração/base, ITA05 e UX48 conforme caminhos realmente suportados. Não criar editor ou navegação paralelos.
- **UX146** é proprietária da organização visual da consulta de passeios em Despesas/Simulações, lista e detalhe de cotações privadas/públicas, seleção contextual de referências, estados visuais de adoção, fontes, condições e redução de texto. FIN12B não implementa esses redesigns nem modifica seus arquivos de apresentação por conveniência.
- No roteiro, usar a consulta existente “Logística e custos” ou o editor em foco para mostrar valor considerado, cobertura e pendência principal quando houver relatório canônico disponível. Não montar novo catálogo financeiro por destino, não exibir preço em todas as linhas por padrão, não executar projeção por item, não ratear custo compartilhado. Mostrar custo no nível comprovado; se a consulta contextual não puder reutilizar a evidência corretamente, encaminhar ao fluxo financeiro existente.
- Para FIN12B, cotações são insumos da prévia e consequências de uma alteração (mantida, invalidada, não considerada). A organização visual e ações de pesquisa/adoção continuam sob UX146 e FIN12A. Não recriar a lista de cotações nem alterar sua persistência.
- Preservar UX144/145. Preferir integração funcional e testes da FIN12B em `itinerary_flow_ui.py`, `ux_planning_journey_ui.py`, editores de calendário/grupos/ITA05 e contrato transitório existente; evitar mudanças concorrentes em `route_budget_ui.py`, `financial_quotes_ui.py`, `quote_research_ui.py` e componentes de moradia. Caso uma conexão seja indispensável, coordenar com UX146 e limitar a alteração à interface compartilhada real, sem duplicação.
- Ordem recomendada: UX146 estabiliza a consulta financeira; FIN12B pode adiantar integração funcional e testes em arquivos distintos. Sincronizar com main antes de implementar e novamente após merge da UX146, se ocorrer durante o trabalho. Review visual final sobre a combinação de ambas quando disponível; não declarar UX146 dependência técnica obrigatória do contrato de prévia. Não fazer merge automático nem alterar o #469 por este documento.

### Incrementos internos

1. **B1 — Integração funcional:** mapear mutações reais, reutilizar preparação/confirmar da FIN12A, revisar apenas o candidato válido por ação material, apresentar delta conhecido separado de recomendação/provisão, tratar incompatibilidade, cancelamento e escopo.
2. **B2 — Impacto compacto:** inserir junto à confirmação existente antes/depois, variação conhecida, principal pendência e custos compartilhados mantidos quando relevantes. Detalhes somente sob demanda, incluindo provisão, reserva, recomendação e caução quando afetadas. Alterações editoriais sem consequência financeira não ganham confirmação adicional. Consulta de custo contextual no roteiro sem duplicar UX146.
3. **B3 — Validação integrada:** replays e regressões, AppTest de confirmação e cancelamento, comparação com Despesas/Cotações/Simulações/duração, QA visual e benchmark no HEAD final; preservar os critérios originais, com regressão dos fluxos UX146 quando integrada. Um único PR FIN12B, sem criar novos PRs internos.

## A — Consumir o contrato transitório da FIN12A

Mapear editores existentes e confirmação (planning_session.py, ux_planning_journey_ui.py, ux45_outing_contract.py, UX48, ITA05) e superfícies financeiras (financial_dashboard_model/UI, route_budget_ui, stage_expense_distribution_ui, financial_quotes_ui, financial_quote_handoff, app.py, duração). Confirmar caminhos e APIs no HEAD após FIN12A, não pressupor novos modelos. Usar fixtures sintéticas e replays reais de FIN11A/C e FIN12A; documentar baseline, decisões, alternativas descartadas, limitações e resultados em docs/audits/FIN12B_ITINERARY_FINANCIAL_IMPACT.md.

Reutilizar contrato A2.4 da FIN12A, sem reconstruir reconciliação em UI: estado anterior canônico, candidato válido produzido pelo domínio, grupos reconciliados pela mesma regra usada em planning_session._commit(), decisões compatíveis (incluindo invalidações materiais previstas), projeção anterior e candidata usando mesmas evidências/FX/contexto, resultado efetivamente confirmado e identidade/revisão dos insumos para prevenir prévia obsoleta. Se o estado mudou, descartar a prévia antiga e revalidar no fluxo existente; não aplicar valor obsoleto. Candidato inválido não produz total fictício. Cancelamento e leitura não escrevem estado. Se persistência/confirmação falhar, não anunciar resultado confirmado. Não criar histórico persistente, motor genérico de impacto ou segundo cálculo.

## B — Impacto junto à decisão

Apresentar visão compacta no ponto de revisão/confirmar alteração já existente. Prévia somente para candidato válido efetivamente em revisão, sem mutação; após confirmar, mostrar resultado observado. Preservar editores, rascunhos, cancelamento, desfazer/remover, chaves de sessão e navegação. Não criar segunda confirmação nem editor concorrente.

Cobrir Itália e temporada europeia: adição/remoção de destino ou experiência, alteração de data/duração/base/noites, composição/estratégia/ordem de grupo e base temporária. Wishlist não constitui despesa. Valor antes/depois e delta de despesas conhecidas em reais, cobertura/pendências novas ou resolvidas, custos compartilhados mantidos/reavaliados e efeito na recomendação antes da caução quando disponível. Se comparação inválida/incompleta, explicar. Não forçar delta monetário para demonstrar reatividade. Diferenciar ausência de alteração material, serviço coberto, gratuidade documentada, não aplicável e preço desconhecido (A pesquisar, nunca zero implícito).

Agrupamentos: comparar as projeções completas com group_details/destination_details/breakdown reconciliados. Não somar deltas individuais como delta de topologia nem subtrair simplesmente tudo que tem nome do destino removido. Exemplo hipotético (não valores de implementação):

| Remover Wengen mantendo base temporária Interlaken | Antes (BRL) | Depois (BRL) |
|---|---:|---:|
| Transporte internacional | 1800 | 1800 |
| Hotel | 2982 | 2982 |
| Transporte regional | 676 | 420 |
| Ingressos | 400 | 250 |
| Total considerado | 5858 | 5452 |

Redução conhecida 406, não o custo integral da viagem; hotel e transporte internacional permanecem. Se remover todo grupo, verificar ocorrências que deixam de ser necessárias, não descontar moradia principal. Roma/Capri/Pompeia/Ravello: explicar custo, acesso já contemplado ou pendência por experiência, sem inferir nova diária ou transporte opcional. Usar somente resultados canônicos reais.

## C — Semântica financeira e rastreabilidade

Manter identidade visual UX139–145 e a agenda compacta. Respeitar a responsabilidade visual da UX146 (#469). Não refazer as telas financeiras nem criar dashboard paralelo.

Distinguir alteração das despesas conhecidas, provisões, margens/reserva, recomendação antes da caução, caução reembolsável, caixa com caução conhecida quando disponível e novas pendências. Aplicar política aprovada em FIN12A; se nenhuma alteração aprovada, manter FIN09D. Cesta vazia pode preservar verba genérica futura, não despesa selecionada. Cesta parcial: residual não é preço por destino e zero não prova cobertura. Exemplo conhecido -600, provisão +600, recomendação inalterada: explicar que parte da verba volta à provisão; não dizer "você economizou R$600". Não comparar totais parciais de coberturas diferentes como equivalentes.

Cotações: no impacto da alteração, indicar somente a incidência que muda e a decisão mantida, incompatível ou a revisar, usando os estados/identidades necessários do domínio FIN12A. A listagem geral e a apresentação de todos os estados pertencem à UX146. Exibir unidade/moeda/data/fonte/condições materiais e indicar incidência efetiva. Remover item não apaga pesquisa nem mantém sua incidência; reintrodução não restaura escolha invalidada sem confirmação. Não confundir pesquisa/cotação com despesa, pagamento ou contratação. Preservar referências legadas, sem inventar vínculos. Não ampliar editor universal, trechos compartilhados ou persistência além do que FIN12A efetivamente suportar; explicitar limitações.

Simulações e duração: comparar mesma cesta, base, janela, FX, decisões e cobertura; usar relatório canônico e memória de moradia corrigida em A2 (aluguel, taxas, utilidades, conciliação, bruto/líquido, caução e origem). Distinguir alternativa simulada do roteiro salvo, preservar rascunhos e confirmação; não inventar faixas. Preços indicativos FIN11A (SBB janeiro) não garantem outubro.

## D — Desempenho e simplicidade

Não executar projeção completa para cada checkbox, atração, destino, movimento intermediário ou rerun sem mudança material. Reutilizar relatório atual e calcular somente alternativa efetivamente em revisão no ponto existente; invalidar apenas escopo necessário, sem novos caches complexos, processamento assíncrono ou infraestrutura. Medir impacto no benchmark existente. Se prévia não for viável em determinado fluxo, mostrar resultado confirmado ou limitação, sem cálculo paralelo; registrar decisão.

Informação essencial em uma passada de olho, ações perto do item, alinhamento ultrawide, quebra no celular, acessibilidade, detalhes opcionais. Português simples sem IDs técnicos na leitura principal. Não criar cartões excessivos, controles decorativos, confirmação duplicada nem outra etapa obrigatória. Tratar falha de projeção e comparação obsoleta sem perder rascunho; desconhecido não vira zero. Sanitizar texto e fontes, sem logs/screenshots privados.

## E — Aceite e regressão

- Prévia/cancelamento/confirmação: mesmas regras de reconciliação e grupos, candidato inválido, revisão obsoleta, alteração de evidência, adoções válidas/incompatíveis, ausência de efeitos colaterais; conferir igualdade do delta prévio e confirmado quando entradas não mudam.
- Reutilizar matriz FIN12A: adição/remoção paga/gratuita/desconhecida/compartilhada, Itália, grupo, noites/data/estratégia/ordem/base/duração; destino/experiência removida e reintroduzida, cotação vinculada editada/excluída, legado e isolamento. Mostrar custo compartilhado mantido e trechos reavaliados, sem inventar economia.
- Deltas de conhecido, provisão, margens, recomendação e caução reconciliados com amount_brl e ledger, centavos e desconhecidos. Cesta vazia, residual zero, recomendação sem mudança, cobertura diferente e caução desconhecida. Paridade Orçamento/Despesas, Cotações, Simulações e duração.
- Reutilizar testes existentes e acrescentar apenas cenários relevantes (domínio, AppTest e QA visual pertinente). Conferir telas desktop/ultrawide/mobile, estados vazios, detalhes expandidos e desempenho; CI integral, benchmark e QA no HEAD final; review formal e auditoria com resultados efetivamente observados. Não congelar bugs nem alterar valores por modificação visual sem causa.

## Restrições e encerramento

Nenhum novo ledger, motor financeiro/genérico de impacto, catálogo, histórico persistente, editor universal, otimizador, score, pesquisa ampla, refactoring/redesign geral ou abstração sem caso concreto. Eliminar apenas duplicações introduzidas; preservar amount_brl, produtores, contratos, escolhas manuais, adoções, persistência compatível. FIN10C, REC12D e UX134 independentes. A3 da FIN12A tem escopo mínimo; não antecipar ampliação se houver necessidade de proposta separada. FIN12 encerra quando usuário entende custo de adicionar/remover, despesas compartilhadas que permanecem, pendências, referências consideradas e por que recomendação mudou ou não, a partir do produtor existente. Não mergear automaticamente.
