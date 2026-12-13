# FIN12B — Visibilidade do impacto financeiro das decisões do roteiro

## Contexto e objetivo

Atue como Staff Software Engineer especialista em Python, Streamlit, UX de planejamento financeiro, visualização e arquitetura pragmática. Proposta baseada na main `04391fdf01b6d5970e13c86c75add193642f5b04` após FIN11 e UX142. Dependência funcional: FIN12A #465 (consistência financeira entre roteiro, despesas e cotações). Este PR contém somente a proposta para revisão. Iniciar implementação depois da aprovação e integração da FIN12A; sincronizar com main e verificar UX143 #464 antes de alterar interfaces.

Objetivo: ao adicionar, remover ou reorganizar destinos, experiências, datas e grupos, o usuário deve entender quais despesas mudaram, quais permanecem necessárias, quais ainda não têm preço e por que a recomendação mudou ou permaneceu igual. Mostrar dados reais do produtor existente, não inventar economia nem criar uma segunda previsão. Preservar a edição centralizada de roteiro, a agenda compacta, os fluxos de confirmação e a linguagem de produto.

## A — Mapear superfícies e estabelecer baseline

- Inspecionar os editores canônicos e fluxos de confirmação existentes (planning_session.py, ux_planning_journey_ui.py, ux45_outing_contract.py, UX48, ITA05 e seus componentes) e as telas financeiras (financial_dashboard_model/UI, route_budget_ui, stage_expense_distribution_ui, financial_quotes_ui, financial_quote_handoff, app.py, duração). Confirmar nomes e caminhos reais no HEAD após FIN12A, sem supor API ou componente inexistente.
- Registrar em docs/audits/FIN12B_ITINERARY_FINANCIAL_IMPACT.md os fluxos atuais e exemplos públicos executados, usando a matriz e resultados reais da FIN12A como baseline. Não usar o roteiro privado nem repetir a rodada de pesquisa FIN11. Manter a mesma cesta, datas e FX para comparações controladas.
- Identificar um único ponto de apresentação reutilizável para deltas e cobertura. Consumir snapshots/projeções canônicos de antes/depois fornecidos pela FIN12A; se faltar contrato essencial, corrigir pontualmente com teste e documentar, não calcular valores monetários na UI nem criar novo motor.

## B — Impacto junto à edição do roteiro

- Apresentar uma prévia de impacto perto da ação de confirmar alteração do roteiro quando o fluxo existente permitir candidato válido sem mutação. Ao confirmar, mostrar o delta efetivamente observado no estado atualizado. Não persistir preview, não alterar roteiro/hipótese sem confirmação, não abrir outro editor concorrente. Preservar cancelamento, desfazer/remover e as chaves de sessão atuais.
- Cobrir adição/remoção de destino ou experiência, organização em grupo, alteração de estratégia/ordem, noites, base temporária, data e duração, tanto na Itália quanto na temporada europeia. Wishlist/interesses não constituem despesa. Não criar preview financeiro quando o candidato é inválido; mostrar bloqueio ou pendência, não um total fictício.
- Exibir, de forma compacta, subtotal considerado antes/depois, diferença conhecida em R$, e efeito na recomendação antes da caução quando disponível; destacar despesas novas, removidas ou reavaliadas e mudanças de cobertura. Se não houver comparação válida, dizer por quê. Não apresentar soma de diferenças individuais como delta do grupo quando o percurso mudou: comparar as projeções inteiras no mesmo escopo e explicar alterações dos trechos e noites.
- Para alteração editorial sem impacto, dizer "Nenhuma mudança nas despesas conhecidas" e distinguir de ausência de evidência. Se destino novo ainda não tem preço, indicar "A pesquisar" e a pendência criada, não R$0 ou economia. Se custo já coberto (bilhete, rota ou hotel compartilhado), mostrar a razão. Se acesso gratuito/não aplicável, deixar explícito. Não apresentar diferença de estimativas parciais com coberturas distintas como economia garantida.
- Agrupamentos: detalhar custos compartilhados vs específicos dos destinos, usando group_details/destination_details e breakdown reconciliados. Exemplo Alpes: remover Wengen pode alterar trechos internos, mas manter hotel e deslocamentos internacionais; remover todo o grupo elimina suas ocorrências se não utilizadas por outros passeios; não presumir que toda a hospedagem pode ser descontada da base. Exemplo Itália: adicionar Capri ou Pompeia pode gerar bilhetes e transporte; adicionar Ravello sem preço produz pendência. Exemplos são critérios, não preços codificados.

## C — Clareza em Despesas, Cotações e Simulações

- Manter a identidade visual UX141/142 (resumo da alternativa e do roteiro atual, distribuição, alinhamento, tipografia, detalhes recolhíveis, editores existentes). Não criar dashboard paralelo, cartões excessivos ou novas etapas obrigatórias. Respeitar UX143 #464 e não refazer simplificação de hotéis/hipóteses italianas.
- Exibir na visão financeira a composição do delta: despesas conhecidas, provisões/hipóteses para pendências, margens/reserva, recomendação antes da caução, caução reembolsável e caixa com caução conhecida quando possível. Exemplo ilustrativo: remover R$600 de despesa conhecida enquanto provisão residual aumenta R$600 deixa recomendação inalterada; mostrar ambos e a explicação. Não alterar política de provisões na UI; seguir FIN12A/FIN09D, não sugerir cobertura integral com residual zero.
- Cotações: identificar item/ocorrência vinculado, aplicabilidade, origem e unidade, moeda, data, estado (referência contextual, considerada automaticamente, adotada explicitamente, inativa/incompatível, a revisar). Mostrar quais referências não incidem quando o destino saiu; manter acesso à pesquisa sem aplicá-la nem apagá-la. Evitar seleção automática de ofertas; encaminhamento continua exigindo confirmação. Não ampliar escopo de editor ou persistência da FIN12A.
- Simulações: mesma base, janela, cesta, FX, cobertura, decisões e ledger devem produzir o mesmo resumo; diferenciar alternativa e roteiro salvo, inclusive valor bruto/líquido de moradia, taxas, utilidades, crédito e caução. Mostrar o que a comparação não permite concluir. Preservar rascunhos, navegação e confirmações; não introduzir uma memória de cálculo concorrente.
- Se a alteração impactar comparação de duração ou outra tela, reutilizar o estado/projeção existente; não duplicar lógica de orçamento. Mostrar origem e limites de preços indicativos (FIN11A SBB janeiro, não garantia para outubro), sem inventar faixas ou preços.

## D — UX e desempenho

- Informação essencial em uma passada de olho, detalhes opcionais; ações próximas ao item editado, alinhamento em telas ultrawide, quebra natural no celular e acessibilidade. Mensagens concisas em português, sem IDs técnicos na leitura principal; fontes/condições acessíveis.
- Não adicionar controles decorativos, confirmar duas vezes a mesma ação sem necessidade, fazer requisições novas ou executar várias projeções por item. Reutilizar snapshots de antes/depois, limitar cálculo ao candidato efetivo, preservar caches válidos e invalidar apenas escopo necessário; não manter preço obsoleto. Medir com benchmark existente quando aplicável.
- Tratar falha de projeção, dados incompletos e divergência de revisão sem apagar roteiro ou mostrar zero; estado neutro e orientação acionável. Sanitizar texto/fonte; não expor dados privados em logs, testes, screenshots ou repositório.

## E — Aceite e regressão

- Reproduzir matriz da FIN12A e conferir que o delta exibido coincide com os resultados canônicos, incluindo centavos, negativos, zero, desconhecido, alterações de cobertura e escopo comparável. Verificar custo compartilhado que permanece e trecho novo/removido.
- Testar inclusão/remoção de destino/experiência paga, gratuita, sem preço e coberta; Itália e França; edição de grupo, alteração de data/base/duração; prévia/cancelamento/confirmação; navegação entre roteiro, despesas, cotações, simulações e duração. Garantir que abrir tela/preview não altere o estado do roteiro ou uma adoção. Uma referência privada permanece pesquisável após remoção do item e não aparece como custo considerado.
- Testar provisão residual que absorve a diferença, cesta vazia, caução desconhecida, recomendação vs caixa, comparação não equivalente. Não comunicar economia garantida de despesas ainda pendentes.
- Preservar replays FIN11A/FIN11C e resultados FIN12A; nenhum delta de produção por modificação visual sem justificativa. Verificar screenshots desktop/ultrawide/mobile, estados sem dado e detalhes expandidos, AppTest e QA visual pertinente, CI integral e benchmark no HEAD final. Registrar resultados observados em auditoria e review formal. Não mergear sem autorização.

## Limites

FIN12B é dependente da FIN12A e não substitui a correção de domínio. Não criar novo motor, ledger, catálogo, esquema de persistência, score, otimizador, pesquisa massiva, redesign geral ou acesso ao roteiro privado. Não antecipar FIN10C, REC12D ou UX134. Implementação apenas após aprovação do mantenedor e integração da FIN12A.
