# ITA05A — Navegação e jornada italiana integrada à wishlist

## Contexto e regras comuns

Atue como Staff Software Engineer (Python/Streamlit), especialista em UX de planejamento de viagens e arquitetura pragmática. Este é um aplicativo pessoal, não uma agência, motor comercial de reservas ou plataforma de otimização de transportes. Referência da auditoria: main `885eb0a`. Antes de implementar, atualizar a branch com main, reler os contratos reais e as decisões dos PRs predecessores; não assumir que o código permanecerá igual.

Lua de mel: viagem turística itinerante de 10–15 dias, duas pessoas, Roma e Costa Amalfitana como referências de partida, sem base costeira fixa obrigatória, sem trabalho remoto. A temporada europeia é distinta: moradia temporária e trabalho durante a semana. Priorizar sequência de visitas, descanso, deslocamentos, bagagens e noites de hospedagem; custo de hospedagem apenas em faixas básicas ou valores manuais; sem pesquisa de coworking/internet, contratos de aluguel ou busca de hotéis individuais. Não impor trocas de hotel: oferecer alternativas quando a economia de deslocamento justificar o esforço.

Preservar ITA01–04, UX502 (wishlist única), TripPlan (autoridade), calendário existente, continuidade privada e orçamento oficial. Não inventar preços, disponibilidade, reservas, horários ou tempos de deslocamento para 2027. Separar fatos documentados, estimativas editoriais, premissas manuais e desconhecidos. Nunca converter seleção da wishlist ou geração de sugestão em visita confirmada, data ou despesa oficial. Adoção explícita e revisão dos impactos. Reaproveitar código antes de criar módulos, schemas, dependências ou abstrações. Não criar segundo planejador/calendário, lista persistida paralela ou motor financeiro. Manter contexto da Itália fora de REC03/REC08, cobertura e ranking de bases europeias. O PR inicial é apenas documentação e deve ficar draft; não implementar ou mergear sem autorização. A implementação futura deve incluir revisão rigorosa, testes adequados, CI e evidências visuais quando houver alteração de interface.

## Dependências e limite da entrega

Pode ser implementado primeiro; sem dependência de B–E. Não confundir o CTA de propostas existentes com geração personalizada ainda inexistente.

## Problema observado

O usuário selecionou destinos em Descobrir/Minha lista, incluiu quatro visitas italianas e chegou a Organizar sem saber onde encontrar a proposta de lua de mel. Em `ux121_overview_ui.py` o botão de proposta italiana aparece somente quando não há destinos incluídos/pendentes. `ux64_navigation_model.py` não oferece uma atividade italiana pública. `ux_planning_journey_ui.py` e organizador exibem texto sobre passeios franceses no contexto italiano. A proposta em `italy_honeymoon_ui.py` tem seleção opcional separada da wishlist e fica em ferramenta de apoio.

## Implementação proposta

1. Auditar navegação pública e aliases de `ux64_navigation_model.py`, `ux64_navigation_ui.py`, `ux_navigation.py`, `ita04_stage_navigation.py`, `app.py`. Propor acesso direto Planejar → Lua de mel na Itália, preservando Visão geral, Meus destinos e Organizar; decidir após protótipo se o seletor de etapa é suficiente ou se a atividade precisa ser explícita. Não adicionar nova área lateral nem duplicar o editor. Links antigos e handoffs devem continuar alcançando o destino correto.
2. Na visão geral, manter ação de configurar/revisar a lua de mel acessível independentemente de quantidade de visitas pendentes. Em Minha lista (Itália), Meus destinos e Organizar, oferecer ação contextual para montar/revisar proposta. O caminho de volta preserva etapa, filtros e escolhas; remover textos e métricas exclusivamente francesas da etapa italiana, sem retirar controles legítimos da temporada europeia.
3. Página italiana: cabeçalho com dias/noites, destinos desejados, incluídos, pendências e estado da proposta; próximos passos visíveis. Configuração essencial: duração dentro de 10–15 dias, ritmo tranquilo/equilibrado/intenso, preferência por poucas trocas/flexível/itinerante, restrições explícitas (chegada/saída, compromissos e hospedagens já definidas, se fornecidas). Não presumir reservas nem exigir que o usuário escolha antecipadamente uma cidade-base. Nesta fase, se os estilos antigos ainda requerem base/noites, mostrar isso como edição da proposta existente, não como requisito de futuro gerador. Reutilizar rascunhos ITA01; configurações novas apenas em sessão até decisão do C. Sem widget que finja influenciar cálculo ainda não implementado.
4. Ler wishlist global pela API UX502 e filtrar por etapa/identidade de catálogo, não país; separar imperdíveis, interessados, talvez, descartados; mostrar visitas já incluídas e conflitos sem alterar documentos. Oferecer ação explícita para importar escolhas como insumo de proposta, sem duplicar persistência. Não incluir descartados automaticamente. Se existir proposta/edição manual, preservar até revisão explícita. Manter as três propostas editoriais atuais claramente identificadas como modelos, não como otimização.
5. Preparar hierarquia visual e fluxo de estados vazio → escolhas → configurar → consultar proposta → revisar → organizar/salvar. Usar componentes/padrões de cards existentes, labels curtos, ação primária evidente, detalhes de fontes em expansores. Não substituir todo o layout Streamlit nem criar assistente passo a passo rígido.

## Critérios de aceite

- AppTest real (usar tests/nav_helpers.py): entrada pela visão geral com 4 visitas italianas e nenhuma proposta, pela wishlist mista, pelo organizador e retorno; nenhum caminho exige ferramentas escondidas; acesso continua visível com proposta adotada, zero ou muitos desejos.
- Filtros das etapas, prioridades e dados privados preservados após navegação; nenhum write automático; aliases e fluxo europeu existentes sem regressão.
- Testar estado sem wishlist, desejos italianos descartados, proposta antiga, escolha de ritmo e duração inválida, falta de dados; mensagens contextualizadas.
- Capturas desktop e viewport estreito (dados fictícios), antes/depois; testar ordem de ações, foco, contraste, legibilidade e quebra de linha. Se navegador indisponível, declarar e não chamar AppTest de inspeção visual.
- Revisão UX: o usuário consegue encontrar as sugestões após incluir destinos? Se não, ajustar antes de passar ao B. Não afirmar que A gera um roteiro personalizado.

## Execução

Antes de começar, apresentar diagnóstico do código atual e plano de alterações/testes. Implementar somente após aprovação deste prompt. Ao final, review independente, correções, evidências e atualização do checklist; não fazer merge automático.
