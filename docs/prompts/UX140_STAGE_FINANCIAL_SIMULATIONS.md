# UX140 — Simulações financeiras organizadas por etapa

Status: proposta aprovada conceitualmente, implementação incremental em andamento; sem merge automático.
Base auditada: main `f1d48e8`. UX139 já integrada.

## 1. Problema e objetivo

Ao clicar em “Revisar custos italianos” na visão financeira, FIN06B1 encaminha o usuário para Simulações, seleciona a aba genérica “Personalizar gastos” e expande o editor italiano, que fica depois de alimentação, câmbio, reserva, moradia e transporte. Alimentação e moradia dessa aba são da temporada europeia, mas os rótulos não deixam isso claro. O problema comprovado é de navegação e apresentação, não de duplicidade contábil.

Organizar um único simulador em três contextos visuais: **Lua de mel na Itália**, **Temporada europeia** e **Geral / viagem completa**. Preservar a centralização da UX139. O usuário deve encontrar imediatamente a rubrica escolhida na visão financeira, sem percorrer controles de outra etapa.

## 2. Arquitetura e reutilização

- `app.py`: substituir a composição genérica Principal/Personalizar gastos por três superfícies explícitas, reaproveitando os containers e renderers existentes. Criar placeholders por etapa antes de avaliar os controles para preservar a ordem de dependências (duração/cidade/cenário, câmbio, consumo/moradia, Itália, conciliação aérea, resultado). A ordem visual não deve mudar a ordem de cálculo. Extrair apenas helpers de apresentação se necessário.
- `financial_review_handoff.py`: reutilizar REQUEST, FOCUS, ENTRY, apply_review(), review_focus(), enter_simulations(), confirm_reset() e cancel_review(). Mapear o foco da categoria para a etapa correta; não criar um novo protocolo de handoff ou uma segunda fonte de verdade para o rascunho.
- `italy_budget_ui.py`: reaproveitar render_italy_budget_hypothesis(), render_alternative_italy_budget() e needs_exploratory_italy(). Cobrir tanto o roteiro italiano adotado quanto a distribuição exploratória (inclusive 15 dias); não esconder o editor quando faltam evidências ou configuração compatível.
- `financial_dashboard_model.py` / `financial_comparison_model.py`: reutilizar dashboard_projection(), by_key e compare_route_estimates() para apresentar subtotais, pendências e comparação. Não executar uma nova projeção financeira para cada etapa.
- `financial_dashboard_ui.py`: manter ações e contratos existentes. Melhorar rótulos de escopo quando necessário, sem alterar elegibilidade, recuperação de proposta ou destino de “Consultar imóveis” (Cotações).
- Preservar o ledger FIN04A, as hipóteses adotadas, o motor grounded/historical, o fluxo de cotação, os vínculos da ITA03 e a invalidação da conciliação aérea. Não introduzir três simuladores, três estados financeiros, novos catálogos ou novas fórmulas.

## 3. Composição proposta

| Etapa | Conteúdo |
|---|---|
| Lua de mel na Itália | Duração italiana; distribuição alternativa quando necessária; hospedagem por local; alimentação e bebidas; transporte local, trens/ferries e ingressos; provisões e margem de segurança italiana; editor FIN03B/ITA03 e adoção explícita existente. |
| Temporada europeia | Cidade-base, duração e janela de moradia; aluguel, taxas, utilidades e caução; alimentação e supermercado, perfil de consumo; transporte urbano, passeios europeus e ajustes correspondentes. |
| Geral / viagem completa | Passagens e bagagens, ajustes aéreos, câmbio global, reserva de emergência, meta opcional, modo fundamentado/histórico, premissas históricas de partida e demais despesas compartilhadas ou não alocadas. |

O campo de duração total pode ser exibido como contexto derivado; não duplicar controles de duração. Atribuições de traslado entre Itália e Passagens devem continuar explícitas e mutuamente exclusivas. Despesas históricas de instalação/seguro/outras sem decomposição comprovada ficam no Geral, sem redistribuição inventada. A caução fica fora do subtotal de despesas. A margem italiana, quando presente na composição canônica, não é outra reserva de emergência; mostrar sua natureza e valor sem torná-la editável por uma nova regra nesta UX.

Usar títulos claros e rótulos como “Alimentação — temporada europeia” e “Hospedagem — lua de mel”. Agrupar os controles italianos já existentes, evitando reescrever o editor ou criar múltiplos inputs para a mesma hipótese. Preferir navegação por abas nativas montadas, com seleção contextual e estável; se a versão do Streamlit exigir alternativa, preservar a montagem/rehidratação dos widgets e provar continuidade antes de escolher outra implementação. Não usar JS para forçar cliques, CSS para alterar ordem de leitura ou duplicar widgets.

## 4. Navegação e estado

- Revisar custos italianos → Lua de mel selecionada, editor relevante aberto e destacado; quando o fluxo atual exige revisar/definir proposta, manter esse destino e a recuperação existentes.
- Personalizar consumo → Temporada europeia selecionada, alimentação aberta.
- Revisar estimativa aérea → Geral selecionado, passagens abertas.
- Acesso direto às simulações → seleção inicial neutra (Geral) ou última etapa válida na mesma sessão, sem sobrescrever um handoff explícito.
- Consultar imóveis continua em Cotações; retorno com referência encaminhada seleciona Temporada europeia/moradia.
- Preservar conflitos de rascunho: confirmação antes de substituir alternativa existente; cancelar mantém valores e foco coerente. Não limpar rascunhos ao trocar abas. Reset, navegação para Cotações e retorno, modo oficial e adoções seguem os contratos atuais.
- Testar o caso UX139 de reexecução do Streamlit: o editor escolhido permanece acessível e a edição não muda de etapa inesperadamente. Reutilizar os mecanismos de estado existentes; não manter dois estados financeiros paralelos.
- Modo consulta permanece somente leitura, com resultado oficial primeiro.

## 5. Subtotais e integridade

Mostrar subtotal parcial atual/alternativo da etapa selecionada, quando disponível, e comparação consolidada da viagem em área comum. Derivar dos grupos do mesmo dashboard reconciliado: Itália = italy; temporada = housing, food, transport, outings; geral = flight, other, reserve. Conciliação deve ser exibida separadamente como ajuste contábil, nunca despesa; a soma das etapas e dos ajustes deve reconciliar exatamente com o subtotal canônico, sem adicionar a caução nem contar reserva duas vezes. Usar Decimal/money_delta e agrupamento existente, não reclassificar por texto do rótulo.

Não inferir preço zero para valores ausentes ou apresentar uma etapa como completa quando houver lacunas. Manter cobertura parcial, origem, status, escopo, avisos e indisponibilidade; não inventar deltas quando compare_route_estimates() não certifica comparabilidade. Não transformar a referência histórica em custo pesquisado. Preservar valores atuais e alternativos no cenário equivalente antes/depois da refatoração.

## 6. Critérios de aceite e regressão

1. AppTest real: ações do dashboard para Itália, alimentação e passagens selecionam a etapa e o editor correto; referência de Cotações volta à moradia. Incluir proposta italiana compatível e alternativa de 15 dias.
2. Editar alimentação italiana altera a prévia italiana e, após consentimento válido, apenas as rubricas permitidas pela hipótese; editar consumo europeu não modifica o custo italiano. Ajustes compartilhados (ex.: câmbio) mantêm o comportamento financeiro atual. Verificar o ledger, não apenas textos.
3. Preservar TripPlan, desejos, grupos, adoções, rascunhos e consentimento explícito; trocar abas, reexecutar, navegar e retornar, resetar e alternar consulta/edição. Respeitar invalidações legítimas de escopo.
4. Subtotais de etapa + conciliação = subtotal canônico, inclusive valores parciais, deduções, provisões, reservas e caução. Reusar os casos FIN03B, FIN05C, FIN06B1, FIN07A, FIN09 e UX127 existentes; não enfraquecer asserções financeiras.
5. Playwright em desktop 1440×900, mobile 390×844 e ultrawide 3440×1440: clicar de fato nos botões do dashboard, verificar etapa ativa, expandir e alterar inputs italianos e europeus, conferir valores persistidos e geometria depois do rerun. Sem overflow, colunas vazias, controles de outra etapa em destaque ou perda da centralização UX139. Adaptar os cenários existentes de simulação; manter os oráculos de mudança de duração, navegação, reset, comparação e valores.
6. Inspecionar capturas reais antes/depois, com editores italiano e europeu expandidos. Pipeline Validate e QA visual global/comparações aprovadas no HEAD final; registrar limitações de auth/Drive/GCS se não exercitados.

## 7. Fora de escopo

Novos cálculos de alimentação, hospedagem, transportes, viagens agrupadas, fontes, pesquisas de preços, margens, rateios de despesas, alterações de persistência ou novas entidades de domínio. FIN09/FIN10 e futuras mudanças financeiras continuam independentes. Se a auditoria descobrir incoerência contábil preexistente, registrar como achado separado em vez de corrigir silenciosamente na UX140.

Implementar em um único PR após aprovação da proposta: composição/navegação → subtotais derivados → testes → review → correções → gate de CI e revisão visual. Não mergear este draft de proposta sozinho.


## 8. Revisão complementar aprovada

Usar abas nativas com estado (Streamlit >=1.66), todas montadas, com uma chave visual e a última seleção válida da sessão. Somente apply_review() e apply_reference_request() bem-sucedidos selecionam uma etapa; FOCUS/ACTIVE persistentes não comandam seleção em reruns. Cancelamento e reset geral não forçam mudança de etapa. Preservações individuais ficam junto aos editores; seleção da base de adoções continua em controles avançados. Geral prioriza passagens, câmbio, reserva e meta. Reserva e caução aparecem separadas das despesas; nenhum delta novo é calculado. Validar handoffs, navegação, ledger e capturas reais no HEAD final.
