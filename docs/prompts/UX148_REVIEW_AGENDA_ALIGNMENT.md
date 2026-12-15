# UX148 — Corrigir a composição visual da agenda de revisão

## 1. Contexto e objetivo
A UX147 (#472, squash b660f26) foi integrada após testes verdes, mas a captura real do mantenedor de 14/12/2026 mostra que a agenda de “Revisar e salvar meu rascunho” ainda não atende ao objetivo de leitura rápida. Corrigir a experiência da lista inteira, não apenas os componentes isolados. A agenda deve continuar compacta, legível e funcional, com data/estado, destino, experiências e ações claramente hierarquizados. Não reabrir o módulo financeiro.

### Diagnóstico inicial (captura real + código atual)
- Os controles Definir/Ajustar dia e Detalhes deslocam-se horizontalmente conforme o comprimento do destino. Em `ux_planning_journey_ui.py::_workspace_cards`, o nome está em container width="content" dentro de um bloco horizontal seguido pelos controles nativos; isso explica a geometria variável, mas confirmar no DOM.
- Divisórias visualmente extensas e experiências muito próximas delas; agrupamentos Roma, Costa Amalfitana e Alpes suíços têm pouco destaque. O CSS já tenta limitar a agenda a 980px; medir a largura efetiva do wrapper e a cascata antes de alterar o limite. Não presumir que a regra esteja sendo aplicada.
- Há coexistência de regras UX139 e UX147 para o grid, espaçamento, alinhamento e tema. Investigar estilos computados e consolidar somente conflitos comprovados.
- O QA anterior mediu alinhamento vertical, foco, contraste e reflow, mas não exigiu alinhamento horizontal consistente entre diversas linhas, espaçamento ao redor das experiências e hierarquia do conjunto. Verde não equivale a aceite visual.

## 2. Solução proposta (hipótese a validar)
Manter widgets nativos e chaves, preferindo um grid ou estrutura nativa equivalente com colunas estáveis para data, conteúdo e ações. Em desktop, nome e experiências à esquerda na mesma coluna, ações agrupadas e alinhadas em colunas consistentes à direita dentro da largura útil de leitura. Não colocar controles imediatamente após um nome de largura variável. Os controles devem manter tamanho suficiente e não dominar o destino. Data flexível é estado legítimo, não erro; diferenciar visualmente de data definida sem depender de cor. Dar hierarquia a títulos de período com peso e espaçamento controlado ou faixa discreta, sem transformar destinos em cartões altos. Divisórias sutis restritas à largura efetiva da lista, com respiro antes/depois. Avaliar alinhamento do início da lista, título, busca e paginação; não redesenhar toda a página. Preservar integralmente nomes e experiências, inclusive strings longas.

Esboço conceitual (não captura nem obrigação de implementação literal):

    Lua de mel na Itália
    15 dias · 7 incluídos · 7 organizados
    [Revisar proposta italiana]

    Durante Roma
    Flexível   Roma                         [Definir dia] [Detalhes]
               Coliseu · Vaticano · Centro histórico ...
    ───────────────────────────────────────────────────────────────
    Durante a Costa Amalfitana
    17 set     Amalfi                       [Ajustar dia] [Detalhes]
               Centro histórico e Duomo
    18 set     Minori                       [Ajustar dia] [Detalhes]
               Centro e orla · Confeitaria ...
    Flexível   Maiori                       [Definir dia] [Detalhes]
               Praia · Sentiero dei Limoni ...

No mobile, refluência natural com data e destino legíveis e ações próximas em linha própria se necessário, sem clipping, overflow, truncamento ou perda de acesso. Não impor a mesma grade desktop ao celular. Evitar offsets fixos, seletor por posição frágil, manipulação do DOM, componentes frontend novos e uso de HTML interativo em substituição a widgets nativos. Se o grid sugerido for inferior em uso real, documentar alternativa melhor e evidência.

## 3. Limites e contratos
- Preservar review_agenda(), agrupamentos, datas, ordem, nomes, atrações, busca >8, paginação, foco de edição além do limite, chaves, callbacks, estados de salvamento e navegação. Não introduzir mutações por consulta.
- Preservar Definir dia/Ajustar dia/Organizar, Detalhes, Editar passeio, Cancelar edição, Foto e fonte, Logística e custos e handoff FIN12B; não duplicar ações nem widgets. Preservar revisão italiana, temporada europeia e plano flexível.
- Nenhuma alteração em cálculos, dados, produtores, ledger, custos, elegibilidade, persistência, autenticação, segurança, roteiro ou telas de Simulações/Cotações. CSS escopado à agenda; não alterar sidebar ou outras áreas para corrigir esta tela. Coordenar com PRs paralelos.
- Não usar dados privados ou a captura autenticada do mantenedor nos artefatos públicos/CI. Reconstruir estrutura semelhante usando fixture sintética, sem dados pessoais.

## 4. Protocolo de execução e aceite
1. Antes de modificar produto, reproduzir a composição problemática em Chromium na main pós-UX147. Reutilizar fixture review-agenda e ampliar com dados sintéticos quando necessário, incluindo Roma com experiências longas, Costa Amalfitana com pelo menos seis linhas com datas definidas/flexíveis, e temporada europeia com agrupamentos, mais de oito destinos, busca e paginação. Capturar DOM e imagens com o mesmo conjunto antes/depois; registrar a SHA, viewport, tema e fixture.
2. Medir geometria da lista e dos wrappers efetivos: x/y/width/height de nomes, datas, dois controles, experiências, títulos de grupo e divisórias. Medir dispersão do x inicial de cada controle entre linhas de diferentes nomes; medir alinhamento vertical dos elementos de uma linha, distância experiências/divisória, separação de grupos e altura total de um conjunto equivalente. Registrar e justificar as metas. Como gate desktop quando a grade está em uma linha: mesma coordenada x de cada coluna de ações em linhas equivalentes (tolerância até 4px), sem sobreposição ou clipping. Verificar a largura efetiva da divisória e da agenda em ultrawide, não só a propriedade CSS declarada. Evitar aumentar a altura substancialmente para obter alinhamento; relatar delta real, sem meta artificial de compactação.
3. Validar desktop 1440, ultrawide 3440, mobile 360 e 390, largura intermediária 768 e tema escuro. Verificar foco visível, leitura/contraste e controles acessíveis; reflow a 720 CSS px como proxy separado de zoom real. Não alegar teste de leitor de tela ou zoom nativo se não executado. A limitação preexistente de retenção de foco das tabs financeiras não faz parte deste PR.
4. Capturas antes/depois de um conjunto completo de destinos, não apenas recortes de uma linha: ambas as etapas, nomes de tamanho variado, experiências longas, grupos, detalhes e editor aberto, vazio, busca, paginação. Inspecionar visualmente as capturas reais, inclusive composição, hierarquia, respiro e alinhamento em conjunto; disponibilizar evidência sanitizada no PR. Se a fixture divergir materialmente da captura que motivou o PR, explicar e complementar. Não aprovar só por pipeline verde.
5. Testes unitários/AppTest de regressão (mesmos destinos, datas, atrações, ordem, ações e chaves), QA real de edição/cancelamento, busca/paginação, abertura de detalhes e handoff contextual, roteiro flexível e salvamento sem mutação extra. Reusar testes existentes; não relaxar gates UX139/147 para conseguir aprovação. Garantir disparo dos cenários relevantes no workflow do PR, inclusive dark, mobile e ultrawide; executar CI funcional e visual, inspecionar resultados e corrigir falhas reais.
6. Review formal do diff inteiro, relatar ganhos comprovados e limitações. Antes do aceite, comparar a agenda completa com a captura motivadora e o esboço, sem exigir aparência pixel-perfect. Se a solução ainda não atingir a hierarquia desejada, corrigir e repetir o ciclo. Manter draft até evidências completas. Não realizar merge automático; apresentar capturas e aguardar aceite explícito do mantenedor.

## 5. Ordem de trabalho
Diagnóstico e baseline → ajuste incremental do layout/CSS → gates geométricos e testes de comportamento → inspeção visual completa → correções → review formal → aceite do mantenedor. As sugestões são hipóteses: questionar a proposta com base em evidência e preferir a solução mais simples que resolva a tarefa real.
