# ITA05D — UX visual do roteiro diário, comparação e adoção

## Contexto e regras comuns

Atue como Staff Software Engineer (Python/Streamlit), especialista em UX de planejamento de viagens e arquitetura pragmática. Este é um aplicativo pessoal, não uma agência, motor comercial de reservas ou plataforma de otimização de transportes. Referência da auditoria: main `885eb0a`. Antes de implementar, atualizar a branch com main, reler os contratos reais e as decisões dos PRs predecessores; não assumir que o código permanecerá igual.

Lua de mel: viagem turística itinerante de 10–15 dias, duas pessoas, Roma e Costa Amalfitana como referências de partida, sem base costeira fixa obrigatória, sem trabalho remoto. A temporada europeia é distinta: moradia temporária e trabalho durante a semana. Priorizar sequência de visitas, descanso, deslocamentos, bagagens e noites de hospedagem; custo de hospedagem apenas em faixas básicas ou valores manuais; sem pesquisa de coworking/internet, contratos de aluguel ou busca de hotéis individuais. Não impor trocas de hotel: oferecer alternativas quando a economia de deslocamento justificar o esforço.

Preservar ITA01–04, UX502 (wishlist única), TripPlan (autoridade), calendário existente, continuidade privada e orçamento oficial. Não inventar preços, disponibilidade, reservas, horários ou tempos de deslocamento para 2027. Separar fatos documentados, estimativas editoriais, premissas manuais e desconhecidos. Nunca converter seleção da wishlist ou geração de sugestão em visita confirmada, data ou despesa oficial. Adoção explícita e revisão dos impactos. Reaproveitar código antes de criar módulos, schemas, dependências ou abstrações. Não criar segundo planejador/calendário, lista persistida paralela ou motor financeiro. Manter contexto da Itália fora de REC03/REC08, cobertura e ranking de bases europeias. O PR inicial é apenas documentação e deve ficar draft; não implementar ou mergear sem autorização. A implementação futura deve incluir revisão rigorosa, testes adequados, CI e evidências visuais quando houver alteração de interface.

## Dependências e limite da entrega

Protótipo visual e timeline de leitura podem ser preparados sobre proposta legada após A; integração de alternativas/edição/adoção depende do contrato C. Não criar esquema independente para a UI.

## Prioridade UX (solicitação explícita do usuário)

A interface atual de Organizar tem cards excessivamente altos, fotos verticais, espaço vazio, texto espalhado e ação individual por visita. A revisão da proposta em `italy_honeymoon_ui.py` é uma lista de captions de dias; ela não mostra claramente onde dormimos, onde visitamos, o que é transferência, ou como editar/adotar. O objetivo é uma experiência de roteiro de viagem, não um formulário técnico.

## Projeto visual desejado

Desktop: resumo compacto no topo com 10 dias/9 noites, hospedagens, destinos imperdíveis atendidos, esforço e pendências; CTA de revisar/adotar visível. Alternativas em até três cards alinhados com mini-faixa de noites por hospedagem, trocas, visitas atendidas, tempo de deslocamento conhecido (identificar parcial), esforço, descanso, faixa básica de custo ou desconhecido. Se seleção ainda não confirmada, dizer "Sugestão — não adotada". Comparação lado a lado no desktop, empilhada em largura estreita; não depender de cores para estados; alternativas ausentes não geram cards vazios.

Timeline diária agrupada por estadia (exemplo meramente ilustrativo, derivar de dados reais):
- ROMA — 4 noites · dias 1–4; dia 1 chegada e descanso, dia 2 Roma antiga, dia 3 Vaticano, dia 4 centro histórico.
- DIA 5 — troca de hospedagem Roma → Salerno → Maiori, tempo conhecido/parcial, malas/check-in e pendências.
- MAIORI — 5 noites · dias 5–9; dia 6 Maiori/Minori, dia 7 Amalfi/Ravello, dia 8 Positano, dia 9 descanso/alternativa condicionada; dia 10 saída. Dia de transferência aparece uma vez, nunca contado em duas estadias.

Cada linha/card compacto: número do dia e data somente quando confirmada, tipo de dia com ícone/label, título e destinos, atividades principais, local onde dorme, tempo de visita e deslocamento separados, esforço, estado (sugerido/manual/pendência). Ações "Editar dia"/"Organizar visita"/"Ver detalhes". Dentro de detalhes: atrações, ordem sugerida, transporte, riscos, custos documentados, fontes, justificativa de agrupamento. Não exibir dez blocos técnicos abertos. Fotos de destinos pequenas e opcionais, proporção consistente, reutilizar resolvedor/manifesto e atribuição; placeholder compacto se indisponível, sem ampliar altura. Não gerar imagens falsas nem mapa de linhas que sugiram rota comprovada.

## Implementação proposta

1. Auditar `ux_planning_journey_ui.py`, `ux_planning_journey_presentation.py`, `itinerary_flow_ui.py`, `ux61_destination_board_ui.py`, `ux47_destination_card_model.py`, `italy_honeymoon_ui.py`, estilos compartilhados e `smart_calendar_ui/model.py`. Reusar cabeçalhos, cards, editor, CTA, estado de navegação e fotos; criar somente adaptador de apresentação se necessário. Evitar CSS frágil dependente de classes internas Streamlit; preferir controles nativos, HTML estático seguro e acessível. Não mudar identidade visual do aplicativo inteiro.
2. Primeiro construir protótipo funcional read-only a partir de proposta legada existente; documentar layout em desktop e mobile. Separar visualmente estadia (noites) de visita (dia/período), distinguir dia sem visita, chegada, transferência e saída. Não exibir linguagem francesa para Itália. Validar layout com 10 e 15 dias, textos longos, sem fotos, dados incompletos e múltiplas hospedagens. Priorizar escaneabilidade e eliminar espaço vazio.
3. Consumir alternativas C sem recalcular lógica na UI. Seleção explícita, resumo do porquê e cobertura; mudanças de preferências sinalizam sugestão desatualizada. Não usar posição da alternativa como ID. Navegação direta da wishlist e visão geral; manter filtros e rascunho por plano/conta.
4. Edição contextual: reaproveitar editor de atrações e datas, oferecer mover visita para outro dia, ajustar ordem quando suportado, dia livre e alterar estadia; não criar drag-and-drop/custom JS obrigatório. Controles discretos e reversíveis; validação de conflitos pelo motor canônico. Distinguir edição do rascunho sugerido de edição do roteiro oficial. Recalcular apenas insumos afetados e explicar conflitos (datas, noites, visita não viável), sem sobrescrever escolhas manuais. Quando a operação ainda não é suportada, oferecer encaminhamento existente e mensagem clara.
5. Review de adoção com comparação antes/depois: noites/hospedagens, visitas adicionadas/mantidas/fora da proposta, datas preservadas/conflitos, mudança de dias Itália/França, referência financeira. Confirmar separadamente exclusão ou substituição de escolhas manuais. Reutilizar preview, change_plan e continuidade; recusar fingerprint stale. Adoção não confirma reservas nem altera orçamento sem ação financeira independente. Permitir cancelar, revisar, salvar e recuperar sem perder estado; não persistir sugestões intermediárias em outra lista.

## Critérios de aceite e entrega visual

- Screenshots reais antes/depois em desktop (aprox. 1440 px) e viewport estreito (aprox. 390 px), com dados fictícios, sem e-mail/conta privada. Cenários: vazio, proposta 10 dias com 2 estadias, proposta 15 dias com 3–4 estadias, foto indisponível, dia com várias cidades, transferência, conflito de data, edição e confirmação. Se ambiente não permitir navegador, registrar bloqueio e deixar inspeção manual pendente.
- AppTest: entrada por três caminhos, alternar sugestões, editar e cancelar, mover visita suportada, rejeitar conflito, confirmar uma vez, reload/recuperação, revisão stale, preservação das escolhas e filtros. Testar estados de navegação/keys e não apenas texto; nenhum auto-save ao explorar.
- Medir número de ações necessárias da Minha lista até proposta e adoção, verificar que cabeçalho e CTA ficam claros, que cards/timeline evitam rolagem excessiva, que detalhes são progressivos e nenhuma mensagem francesa aparece na etapa Itália. Verificar contraste, teclado, links/fonte, ausência de cards vazios e overflow.
- Antes do merge futuro, revisão visual explícita do usuário. A entrega deve demonstrar ganho perceptível em usabilidade; não considerar apenas CI como evidência visual.

## Execução

Antes de começar, apresentar diagnóstico do código atual e plano de alterações/testes. Implementar somente após aprovação deste prompt. Ao final, review independente, correções, evidências e atualização do checklist; não fazer merge automático.
