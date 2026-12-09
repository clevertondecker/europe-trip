# UX137B — Exploração e descoberta

## Fase 2 — objetivo e problema do usuário
Encontrar destinos e atrações, selecionar e priorizar interesses e entender como entram na comparação, sem perder etapa nem filtros.
## Escopo, dependências e não objetivos
PR #416; B01–B08. Gate anterior aprovado: predecessores necessários integrados ou dispensados com evidência e aprovação; eventual reordenação autorizada. Base temporária QA02B enquanto não integrado; sincronizar/retarget main antes de executar. Arquivos de partida: ux501_destination_discovery_ui.py, wishlist existente, ux132_coverage_page.py, map_presentation_ui.py, app.py e handoff existente. Não ampliar escopo, alterar regra de negócio ou abrir PR extra; outras fases têm seus próprios gates.
## Gate de necessidade e protocolo comum
Ler [QA02B — roadmap, gates, QA e protocolo](../qa/QA02B_VISUAL_AUDIT.md). Não iniciar implementação sem revalidar IDs, confirmar causa/sobreposição, apresentar escopo residual e obter aprovação. Implementar, reduzir, converter em regressão ou dispensar; respeitar gate anterior e autorização de merge/avanço. Usar registro do módulo em `docs/qa/implementation/UX137B.md` para resultados/evidências, não duplicar auditoria. Critérios abaixo são para problemas residuais ou regressão; não obrigam redesign. Comparar jornada/interações/contexto antes/depois, não apenas scroll/altura.

## Subetapas de implementação (somente após gate de necessidade)
1. Revalidar B01–B08 após A. Se jornada descoberta→comparação já satisfatória, limitar a problemas comprovados.
2. Descobrir: título/etapa → busca → filtros essenciais → resultados → seleção → Minha lista. Reusar cards, corrigir proporção/alinhamento/CTA; uma coluna no mobile quando necessário, resultado único sem tamanho desproporcional; filtros extras sob demanda, não eliminar paginação ou estado.
3. Minha lista como gestão compacta: nome, etapa, prioridade, estado, editar/remover, encaminhamento explícito à comparação. Evitar repetir descrição turística; preservar filtros/seleção/paginação/importação/exportação/retorno.
4. Cobertura e Mapa somente falhas comprovadas; manter dados, denominadores, fontes, semântica; interação acessível e fallback honesto. Não criar outro catálogo/mapa.
5. Validar percurso com seleção/priorização, escopo confirmado e retorno; medir ações encontráveis e contexto.

## Critérios específicos e rastreabilidade
| ID (achado no QA02B) | Comportamento esperado / critério de aceite | Teste/regressão |
|---|---|---|
| B01 | 390px: uma coluna de destino, nome e CTA integrais; 0/1/2/12 resultados sem card vazio ou corte; estados de interesse preservados. | M/discover e Italy; D/filtered; add/restore/expander. |
| B02 | Busca e etapa junto dos resultados, primeiro card/CTA visível em D 900px quando fixture permitir; filtros acessíveis, quantidade/página corretas. | D/M discover/Italy, busca, paginação, alternar etapa. |
| B03 | Card único/órfão não ocupa largura desproporcional; limpar filtro mantém etapa; atrações e créditos acessíveis. | D filtered/details/no-results e Italy; 0/1/2/12. |
| B04 | Etapa/prioridade, contagens e estados mantidos; transição para comparação mostra o escopo real e não confirma plano. | D/M wishlist/empty, add/remove/priorizar, comparar/back, import/export. |
| B05 | Recorte/domínio e resultado juntos; mesmos denominadores, fontes, filtros e semântica de cobertura. | D coverage base/transporte/atração/pendências; comparar read model. |
| B06 | M: todas colunas relevantes acessíveis via detalhe ou scroll local indicado; sem overflow global; U legível; mesmos números. | M/U coverage, toque/teclado, paridade do recorte. |
| B07 | Legenda, filtro e seleção acessíveis sem hover; fallback honesto, fonte e categorias mantidas, sem inferir rota. | D/M/U map, seleção/filtros; tiles reais autorizado. |
| B08 | Vazio tem ação ajustar/limpar perto da mensagem; voltar do detalhe preserva busca/etapa; fontes acessíveis. | D discover-details/no-results, wishlist-empty; estado antes/depois. |
## Condição de encerramento — Gate Fase 2
Jornada descoberta → seleção → priorização → comparação intuitiva, funcional e com estado preservado; mobile legível e nenhuma mutação implícita de plano.
Registrar resultados/evidências por ID, testes, justificativa dos não implementados, riscos e decisão de gate conforme QA02B. Escopo reduzido/dispensado exige aprovação explícita; não avançar nem mergear automaticamente.

## Contrato executivo aprovado após UX137A (09/12/2026)
Atue como Staff Software Engineer e especialista em UX/UI e Streamlit. Execute no PR #416, main 399a449 ou posterior. Reaproveite o grid e detector QA-B1 de A; B01 somente regressão. Entregáveis: B04 lista de gestão compacta, com controles nativos e estados existentes; B02 busca primeiro e filtros/paginação compactos; B03 linhas incompletas sem imagem/cartão desproporcional em desktop; B08 limpar filtros somente na etapa ativa e manter snapshot oposto, paginação, interesses e plano. Evite novo componente de domínio, novo catálogo ou estado duplicado. Preserve fotos/créditos na descoberta e todas as ações de planejamento, comparação, backup e importação. B05–B07 sem alterações produtivas, salvo falha concreta confirmada. Critérios: mesmas contagens/ordem/prioridades; busca→seleção→prioridade→comparação com escopo explícito, sem mutação oficial; voltar restaura filtros; 0/1/2/12 resultados, mobile legível, desktop/ultrawide sem regressão; QA01, testes convencionais e global QA verdes. Compare fixtures/viewport equivalentes e documente limitações. Não iniciar C nem mergear sem autorização posterior.
