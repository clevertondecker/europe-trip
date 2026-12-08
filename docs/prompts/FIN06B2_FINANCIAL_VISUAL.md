# FIN06B2 — Consolidação visual da experiência financeira

## Prompt aprovado

Atuar como Staff Software Engineer Python/Streamlit com foco exclusivo em UX/UI.
Base: FIN06B1 mergeado (94ba64f). A captura real mostrou cartões de altura excessiva,
valores soltos e repetição das mesmas categorias em três seções.

- Hierarquia: subtotal em destaque, contexto compacto, despesas/reserva/caução logo
  abaixo; ações de revisão na própria distribuição.
- Uma linha por grupo canônico; valor, estado, contexto curto, barra, percentual
  quando permitido, ação nativa. Preservar valores exatos e estados incompletos.
  Não mostrar zero para desconhecido, nem percentual em composição não proporcional.
  Ajustes negativos permanecem identificados e não são receitas.
- Manter chaves e callbacks FIN06B1 para adoção, revisão e remoção. Não criar
  controle HTML interativo nem acoplar layout a persistência.
- Prioridades: no máximo três em destaque, ordem original do modelo, orientação
  para as ações na lista. Demais prioridades, etapas, condições e memória de
  cálculo acessíveis em detalhes. Não esconder aviso de duração italiana.
- Sem modificar fórmulas, fontes, motor, schemas, persistência, projeções,
  regras de adoção ou navegação. Sem dados privados reais.
- Testes AppTest: ordem de elementos, grupo único, estados, valores em centavos,
  deduções, reserva/caução e CTAs existentes. Preservar os testes de regressão.
  Validar CI. Revisar visual em desktop e viewport estreito em navegador real
  quando disponível; não afirmar validação visual sem executá-la.

Decisão de implementação: distribuição e revisão unificadas, não dois blocos
visíveis; prioridade curta indica a ação junto à rubrica. Detalhe completo
mantido em expansores. Usar native Streamlit columns/buttons e HTML escapado
somente para conteúdo visual de leitura. Nenhuma mudança nos modelos.
