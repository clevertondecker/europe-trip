# UX149 — Hierarquia visual e identidade compartilhada de Planejar

**Estado:** proposta para aprovação, sem implementação funcional ou visual neste commit.
**Referência inicial:** main `8e89cbe074d196bb4ca2d4f7619ca1b5b30fc1dc`, após UX147/UX148 (#472/#474). Revalidar o HEAD antes de implementar.

## 1. Objetivo e problema observado

Atue como Staff Software Engineer com experiência em Streamlit, UX de produtos de planejamento e arquitetura pragmática.

A captura de Planejar → Meus destinos mostra uma agenda funcional e alinhada, mas com fundo quase uniforme, títulos de etapa pouco distintos, agrupamentos regionais discretos, datas em texto simples, confirmação de salvamento ampla e ações repetidas. A tela parece administrativa; falta separação entre página, etapa, região, linha e ação. UX148 resolveu alinhamento e responsividade; não desfazer esse ganho. A revisão estática das demais abas mostrou componentes heterogêneos, não uma inspeção visual completa: confirmar cada hipótese no navegador antes de alterar.

Objetivo: **mais contraste, hierarquia e acabamento, sem mais elementos, textos, indicadores ou botões.** Uma experiência de agenda de viagem, não um dashboard novo. Aplicar a identidade às três abas públicas de Planejar e aos modos de Organizar, respeitando a finalidade de cada um. Não redesenhar Explorar ou Orçamento neste PR.

## 2. Referência visual acordada

Paleta de referência para tema claro (ajustável somente para acessibilidade/consistência após inspeção; registrar desvios):

| Papel | Cor |
|---|---|
| Fundo geral levemente cinza-azulado | #F0F3F5 |
| Superfície de conteúdo | #FFFFFF |
| Cabeçalho principal de etapa / seleção ativa | #173D4D |
| Texto sobre cabeçalho escuro | #FFFFFF / #D5E4EA |
| Agrupamento regional | #E4ECEF |
| Bloco de data | #EAF0F3 |
| Borda de superfície | #D5DFE3 |
| Divisórias de linha | #E4E9ED |
| Texto secundário | #59717E |
| Ações secundárias | #416C80 |
| Sucesso real / estado positivo | verde discreto, não decorativo |

Usar bordas suaves e cantos arredondados (~8–12px como referência), espaçamento consistente, áreas brancas delimitadas no fundo cinza-azulado, títulos de etapa em faixa azul-petróleo, região em faixa clara, destinos como linhas compactas com divisórias. Datas em blocos de calendário (dia destacado, mês menor; Flexível explícito). Descrições secundárias com fonte menor e contraste legível. Sem sombra pesada, gradientes ornamentais, card para cada destino simples, mapas, fotografias novas, badges decorativos, novos indicadores ou textos redundantes. Fotos existentes da visão geral podem ser mantidas se não elevarem excessivamente a página. Bandeiras/ícones dos esboços são opcionais e funcionais, nunca indispensáveis à identificação.

Não reproduzir literalmente cores claras no tema escuro: definir equivalentes de superfície, texto, borda, seleção, hover, focus e estado; garantir contraste e não interferir nas demais áreas.

## 3. Navegação e contexto compartilhados

Preservar as três abas públicas **Visão geral | Meus destinos | Organizar** e rotas/aliases atuais. Tornar a aba ativa imediatamente distinguível (fundo azul-petróleo e texto claro ou variante equivalente acessível), separar a faixa de navegação do conteúdo; manter controles nativos e estados reais. Contexto compacto da viagem em superfície delimitada: duração, base, mês/período quando disponíveis, acesso às configurações existentes. Não criar segundo menu, nem duplicar configuração/edição oficial, nem mudar navegação histórica. No modo Organizar, separar visualmente seletor de etapa e seletor de modo; Calendário mantém Semanal/Completo; Viagens agrupadas somente quando a etapa permite. Evitar repetir o contexto em cada bloco.

## 4. Visão geral — prioridade média

Preservar o conteúdo e ações atuais de `ux121_overview_ui.py`: cabeçalho, salvamento real, próxima ação contextual, barra proporcional da duração, indicadores existentes, etapas, orçamento, pendências e compromissos. Agrupar os indicadores atuais em uma superfície branca compacta; duração/base/destinos ganham hierarquia, sem criar contagens paralelas. Diferenciar as duas etapas com cartões simétricos, cabeçalho azul-petróleo, corpo branco, duração, região/hospedagens propostas ou base oficial, indicadores e ações existentes. Em viewport estreito, empilhar. Manter fotos existentes e créditos se úteis e compactos. Orçamento e compromissos em superfícies separadas, sem inflar o cartão vazio; manter valor, cobertura, margem, avisos e pendências canônicos. Não inventar compromissos nem interpretar data planejada como reserva. Não esconder ações de inclusão, organização, consulta e revisão da proposta.

Esboço (valores exemplificam a captura, não são constantes):
```
Nossa viagem                     [estado real de salvamento]
┌ Duração 65 dias | Destinos 18 | Base Colmar ┐
│ 15 dias Itália ▰▰ | ▰▰▰▰▰▰▰ 50 dias Europa │
└───────────────────────────────────────────┘
┌ LUA DE MEL NA ITÁLIA ─┐ ┌ TEMPORADA EUROPEIA ─┐
│ 15 dias              │ │ 50 dias             │
│ Roma / Costa ...     │ │ Base: Colmar        │
│ 7 destinos          │ │ 11 destinos         │
│ Ações existentes    │ │ Ações existentes    │
└─────────────────────┘ └─────────────────────┘
[Pendências e próxima ação conforme projeção]
[Orçamento: valores e avisos existentes]
[Próximos compromissos: dados reais]
```

## 5. Meus destinos — prioridade alta, referência principal aprovada

- Título compacto (Meu roteiro / revisão do rascunho), contexto de duração/base/destinos, indicador discreto de salvamento junto ao cabeçalho. Distinguir salvo no servidor, local, pendente, erro e outros estados existentes; manter a ação explícita de salvar se necessária e a informação de não reserva. Nunca mostrar confirmação otimista.
- Cada etapa em superfície branca delimitada, cabeçalho azul-petróleo com nome e duração/contagem. Permitir recolher/expandir quando isso não ocultar edição ativa ou pendências; padrão coerente e estado preservado em rerun.
- Grupos Roma/Costa Amalfitana e os demais grupos reais com faixa azul acinzentada clara e nome legível. Não criar novos agrupamentos de negócio. Preservar a classificação e ordem da agenda canônica.
- Linha de destino: data destacada em pequeno bloco de calendário, nome em negrito, atrações em texto secundário (quebra natural; sem perder conteúdo), controle de detalhes compacto à direita, divisória sutil. Alvo de reduzir altura de linha em relação à tela original onde viável (~30% como referência, não altura fixa); respeitar os ajustes de alinhamento da UX148 e áreas de toque.
- Data como ação contextual descoberta facilmente (botão nativo estilizado / popover ou editor existente); data definida e flexível devem continuar editáveis. Se a interação pelo próprio bloco comprometer acessibilidade/estabilidade do Streamlit, manter ação explícita compacta e justificar. Não usar HTML estático com aparência clicável nem duplicar controles. Detalhes, foto/fonte, logística, custos e edição/remoção continuam disponíveis conforme hoje.
- Remover 'Exibindo 7 de 7 destinos' quando todos já estão visíveis e a legenda não ajuda; manter contagem/feedback de busca, paginação e filtros quando pertinentes. Preservar listas extensas, estados vazios, destinos sem datas, períodos individuais, detalhes, inclusão em lote, catálogo e retorno de edição. Mover ação de adicionar para local contextual sem criar duplicata nem modificar origem canônica.
- Aplicar padrão também à inclusão de destinos e detalhes expandidos, sem transformar listas em cards gigantes.

Esboço principal:
```
Meu roteiro                            ✓ Rascunho salvo (se real)
┌ 65 dias          18 destinos          Colmar ┐
└─────────────────────────────────────────────┘
┌ LUA DE MEL NA ITÁLIA                    ▾ ┐  faixa #173D4D
│ 15 dias · 7 destinos                      │
│ Programação           Revisar proposta    │
│ ▒ Roma                                    │  faixa #E4ECEF
│ [Flexível]  Roma                       ▾ │
│             Coliseu · Vaticano · ...      │
│ ▒ Costa Amalfitana                        │
│ [17 SET]    Amalfi                     ▾ │
│             Centro histórico e Duomo      │
│ ─────────────────────────────────────────│
│ [18 SET]    Minori                     ▾ │
│             Centro, orla e confeitaria    │
│ ...                                       │
│ [Flexível]  Maiori                     ▾ │
│             Praia · Sentiero dei Limoni   │
│ + Adicionar destino                       │
└───────────────────────────────────────────┘
┌ TEMPORADA EUROPEIA                      ▸ ┐
│ 50 dias · 11 destinos · Base: Colmar       │
└───────────────────────────────────────────┘
```
Contagens/nomes/datas são ilustração do estado conhecido, nunca hardcode; manter todas as atrações originais (inclusive as omitidas por reticências no desenho).

## 6. Organizar → Visitas — prioridade alta

Manter propósito de editar períodos/datas, não duplicar a consulta da aba Meus destinos. Reutilizar componentes de etapa, região, data e linha onde o modelo atual permitir. Seletor de etapa e modo destacados; resumo da etapa compacto; superfície branca com cabeçalho azul-petróleo. Agrupar visualmente conforme dados reais (região/período/datas flexíveis quando pertinente), nome do destino e data planejada, ação de edição contextual explícita e editor nativo. Não inventar datas, não inferir reserva e não alterar prioridade ou ordem canônica. Preservar seleção de atrações, períodos, múltiplas datas, disponibilidade, avisos, cancelamento, remoção e salvamento, inclusive handoffs e foco de edição.

```
Organizar viagem
[Itália (ativa)] [Temporada europeia]
[Visitas (ativa)] [Calendário]
┌ PROGRAMAÇÃO DA ITÁLIA · 15 dias · 7 destinos ┐
│ ▒ Costa Amalfitana                          │
│ [17 SET] Amalfi                    Editar   │
│ [18 SET] Minori                    Editar   │
│ ...                                         │
│ ▒ Datas flexíveis                           │
│ Maiori                             Definir  │
└─────────────────────────────────────────────┘
```

## 7. Organizar → Calendário — prioridade alta

Inspecionar os modos semanal e completo, preservar ambos, respectivos dados, navegação, sugestões, revisão/aplicação, alertas e controles de mover/retirar datas. Não criar um segundo calendário nem trocar seu modelo. Diferenciar dias/estados com cores suaves e rótulos/legenda: passeio planejado #D7E9E6; deslocamento #DEE8F1; sem programação #F3F5F7; trabalho remoto #F3E6CE; descanso e conflitos com tratamento semântico próprio e explícito conforme dados existentes. Adaptar ao tema escuro. Não marcar livre, descanso, deslocamento, reserva, trabalho ou indisponibilidade sem respaldo do modelo; preservar conflitos, checkout/retorno e regras atuais. Destacar cabeçalho de período, navegação e seleção, grade com células delimitadas, nomes legíveis. Não renderizar calendário mensal fictício se o modo real for semanal/completo; adaptar o conceito de células ao layout real, sem alterar dias ou datas. Em telas estreitas, manter leitura sem corte nem rolagem horizontal inesperada; alternativa responsiva coerente com a visão existente.

```
[Etapa]  [Calendário]  [Semanal | Completo]
Setembro de 2027                         ‹ ›
┌ SEG | TER | QUA | QUI | SEX | SÁB | DOM ┐
│ células com dia + estado textual        │
│ passeio: nome; trabalho: rótulo etc.    │
└─────────────────────────────────────────┘
Legenda curta · ações/revisão existentes
```

## 8. Organizar → Viagens agrupadas — prioridade média-alta

Preservar `ux48_weekend_groups_ui.py` e as operações atuais. Separar 'Minhas viagens', 'Passeios ainda não organizados' e 'Fins de semana da temporada' em superfícies brancas com hierarquia. Cabeçalho principal forte, cards de viagem agrupada (aqui justificados) com nome, destinos, período, estratégia/pernoite quando existentes, detalhes recolhíveis e ação contextual de criar/editar/remover. Lista de fins de semana compacta, data destacada e estado real (livre, ocupado, descanso, indisponível etc.) em texto, com cor semântica. Manter justificativas de indisponibilidade, avisos, validações e efeitos financeiros. Não criar agrupamentos nem pernoites fictícios. Exemplo conceitual: [Minhas viagens] → [nome, destinos, data, estratégia, detalhes] → [Criar viagem]; [Passeios pendentes]; [Fins de semana] → [data | estado | ação]. O exemplo anterior de Alpes suíços/Bélgica era apenas ilustrativo.

## 9. Arquitetura e proteção de comportamento

- Reutilizar `ux_shared_ui_presentation.py` e tokens/estilos em `assets/styles.css`; evoluir helpers de apresentação pequenos e testáveis (cabeçalho de etapa/região, superfície, data, linha, estado), sem framework ou design system paralelo. Inspecionar versão Streamlit do projeto; preferir widgets nativos, containers com chaves estáveis e CSS escopado à área Planejar. HTML somente para apresentação segura com escape de dados dinâmicos. Evitar seletores frágeis, JS customizado e cascata de !important; se inevitável, documentar e testar. Não sobrescrever CSS global de Explorar/Orçamento/sidebar fora do escopo.
- Arquivos a avaliar: `app.py`, `ux64_navigation_ui.py`, `planning_context_ui.py`, `ux121_overview_ui.py`, `ux_planning_journey_ui.py`, `ux_planning_journey_presentation.py`, `itinerary_flow_ui.py`, `smart_calendar_ui.py`, `ux48_weekend_groups_ui.py`, `ux_shared_ui_presentation.py`, `assets/styles.css`. Lista indicativa, limitar mudanças ao necessário.
- Preservar TripPlan, sessão, chaves/callbacks de widgets, navegação, IDs, projeções, filtros, busca, paginação, ações, drafts, salvamento real e persistência. Não mudar schemas, datasets, logística, regras de negócio, custos, cotações, ledger, cálculos financeiros ou significado dos estados. Alterações puramente visuais não escrevem no plano. Manter semântica de incluído/organizado/reservado, oficial/simulação e custos parciais. Não interferir em FIN14 (#471) ou outros PRs em andamento.
- Acessibilidade: contraste WCAG AA para texto e elementos interativos conforme aplicável, estado ativo perceptível sem cor isolada, navegação por teclado, foco visível, nomes acessíveis, áreas de toque apropriadas (alvo 44px em mobile), sem corte/overlap em nomes longos. Não sacrificar legibilidade pela compactação.

## 10. Execução e critérios de aceite

1. Capturar antes em navegador real todas as abas/modos (Visão geral, Meus destinos incluindo inclusão/detalhes, Organizar Visitas em ambas etapas, Calendário Semanal/Completo, Viagens agrupadas, contexto/configurações). Registrar viewport/tema/estado e problemas reais. Avaliar CSS e componentes atuais; ajustar proposta caso uma hipótese não se confirme.
2. Implementar tokens/componentes compartilhados e Meus destinos primeiro, comparando com o esboço aprovado. Evoluir as demais superfícies incrementalmente, preservando suas funcionalidades. Reutilizar o que já existe; não duplicar.
3. Capturar depois com os mesmos estados e viewports (desktop amplo, notebook, estreito/mobile; claro/escuro). Usar cenário representativo e também vazio, parcial, salvo, pendente/erro, datas flexíveis, lista longa, edição aberta, grupos e conflitos. Não expor dados privados em artefatos. Anexar evidências antes/depois ou links de artefatos acessíveis e explicar diferenças.
4. Inspecionar as imagens efetivamente, não apenas gerá-las. Confirmar separação de fundo/superfície/etapa/região/linha, seleção inequívoca, boa densidade, ações acessíveis, zero sobreposição/corte, sem regressão da UX148 e sem rolagem excessiva. Confirmar que as telas continuam compactas e que as informações não ganharam redundância. Comparar Explorar e Orçamento como smoke visual de não regressão.
5. Executar testes existentes de navegação, planejamento, agenda, calendário, grupos, CSS, salvamento e paridade financeira; acrescentar testes de apresentação, estados e responsividade/interações no navegador quando pertinentes. Verificar edição e persistência real, abertura/recolhimento, foco, alternância de etapa/modo, inclusão e retorno, impacto financeiro inalterado para mesmo plano. Executar CI completa e review formal final do HEAD; corrigir problemas encontrados antes de propor merge. CI verde sozinha não basta.
6. PR permanece draft até aprovação da proposta. Não iniciar implementação neste commit de especificação.

### Autonomia crítica da IA implementadora

Os esboços são referência de aceite visual, não pixel-perfect obrigatório a qualquer custo. Investigue o comportamento real, questione hipóteses e sugestões, compare alternativas nativas do Streamlit, proponha solução melhor se a reprodução literal gerar regressão, mais complexidade, excesso visual ou acessibilidade ruim. Não executar cegamente. Documente o que foi confirmado, o que mudou, por quê e qual evidência sustenta a decisão. Se uma mudança relevante alterar o escopo, comportamento ou objetivo aprovado, submeta para revisão antes de adotá-la. Não confunda preferência estética com necessidade funcional.

**Resultado esperado:** uma área Planejar coesa, com mais contraste e hierarquia, mantendo a simplicidade dos PRs anteriores. O usuário deve conseguir consultar e reorganizar o roteiro com menos esforço visual, sem perder nenhuma função existente.
