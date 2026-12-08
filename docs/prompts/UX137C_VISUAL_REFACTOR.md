# UX137C — Comparação e escolha da cidade-base
## Escopo
C01–C08. `rec03a_suggestions_ui.py`, `rec03b_handoff_ui.py`, `rec08_economic_comparison_ui.py`, `city_decision_ui.py`, app.py:637–682 e renderizadores UX135/136 a localizar. Perfil individual/revisão oficial precisam de baseline focada antes de editar.
## Implementação
- Fluxo explícito escopo confirmado → sugestões/catálogo → minha comparação; reduzir repetição de chips e contexto, mostrar seleção 2/5 e CTA perto de resultado. Preservar pesquisa separada de wishlist/TripPlan.
- Cards de catálogo/sugestões priorizam proximidade, imperdíveis, lacunas e disponibilidade oficial; detalhes e metodologia acessíveis, sem transformar cobertura em ranking.
- Resumo de 2/3/5 bases: métricas alinhadas por cidade e dimensão, pairwise acessível sem rolagem longa; logística em destaque e custo comparável com moradia separada; não inventar pontuação/vencedor global.
- Logística: resolver overflow 497 vs 390; mostrar ida/retorno e diferenças, grupos, destinos locais e pernoites, referências não equivalentes e ausência. Tabela local responsiva ou cards com comparação legível; manter critérios de soma e denominadores.
- Custos: subtotal equivalente, moradia/faixa/amostras, categorias excluídas, passeios pesquisados/pendentes próximos do valor; agrupar controles avançados e fontes. Sem somar rubricas incompatíveis ou declarar economia real com subtotal parcial.
- Rotina: comparação de internet, coworking, horário e condições, mostrar lacunas sem confirmação fictícia. Estado parcial preserva outras dimensões. Próximo passo e revisão oficial claros, não trocar base automaticamente.
## Aceite específico
- D/compare, catálogo, sugestões, resumo 2/3/5, logística, custos, rotina, parcial; M/resumo, five, logística, custos, rotina; U/five/logística/custos. Sem overflow global no mobile, ambas as bases acessíveis. CTA oficial legível. Mesmos números e evidências QA01, custos/retornos/locais e pendências preservados.
- Testar confirmar/editar escopo, seleção 2–5, remover/adicionar, troca de par, handoff perfil, revisão/cancelamento/adoção explícita, erro parcial. Não modificar motores de ranking, fontes ou dados.
## Contrato comum
Atue como Staff Software Engineer e UX/UI especializado em Streamlit e jornada de planejamento. Leia `docs/qa/QA02B_VISUAL_AUDIT.md` e o baseline de evidências. Comece na main atualizada após QA02A/QA02B e UX137A (exceto A). Compare alterações recentes; não sobreponha trabalhos. Antes de editar, verifique renderizadores e state keys reais, selecione casos e obtenha evidência antes; arquivos citados são pontos de partida, não lista exaustiva. Implemente mudanças pequenas e reutilizáveis, preserve APIs, IDs/keys e callbacks quando possível; não duplique modelos/read models. Sem CSS para esconder conteúdo/forçar aprovação, sem valores inventados, sem mudanças nas regras de negócio, sem alterar o plano sem confirmação.
## Validação comum
- Testes unitários e AppTest/integração existentes; regressão de navegação, estado, confirmação, fontes e cálculos pertinentes.
- Capturas antes/depois com mesmos fixtures, viewport e versões de dados; desktop 1440×900, mobile 390×844, ultrawide 3440×1440 nos casos prioritários, notebook 1280×800 em tela densa se relevante. Inspecionar imagens reais, não só CI. Verificar ação/título visíveis, texto/valores sem cortes, ausência de overflow global; scroll local de tabela explícito permitido.
- Registrar arquivos e decisões, baseline/novo SHA, indicadores antes/depois e evidências por achado. Métricas são diagnóstico, não objetivo cego. Não remover explicações essenciais nem aumentar risco de interpretação. QA01 e testes convencionais verdes. Corrigir P1/P2 introduzidos antes de merge. Sem merge automático sem revisão.
