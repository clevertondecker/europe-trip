# QA02A — Captura visual global
Objetivo: ampliar QA01 para executar app.py real, preservar os 22 cenários existentes e produzir evidências para QA02B. Sem mudança estética, financeira, logística, de dados oficiais ou de navegação produtiva.

## Primeira etapa (em implementação)
- Inventário das 11 atividades públicas e quatro subabas de comparação.
- Sessão sintética com wishlist e seleção inicial Strasbourg/Mulhouse após confirmação pelo botão real.
- Workflow independente, namespace de rede Linux apenas loopback, permissões somente leitura e ambiente Python sem credenciais.
- Capturas de viewport integral em tiles; relatório HTML, manifesto e diagnóstico das cores computadas.
- Referência cromática desejada: **Cobertura dos dados**, tom azul claro, em vez de fundo bege. Registrar superfícies, textos, bordas, controles, tokens CSS e diferenças por página/tema. Não alterar a paleta no QA02A.

## Próximas etapas no mesmo PR
1. Validar primeiro workflow real e corrigir a navegação/identificação de conteúdo.
2. Fixtures de roteiro preenchido, vazio, parcial, Itália 10/15 dias, temporada europeia e estados financeiros.
3. Cobrir fluxos secundários: perfis, filtros, mapa, diagnósticos/pendências, itinerário, Itália (timeline, experiências, hospedagem), organizador por visitas/calendários/grupos, despesas, cotações, simulações e guias.
4. Capturar desktop e mobile das telas prioritárias, ultrawide 3440x1440, notebook e tema escuro representativos; matriz explícita de cobertura.
5. Reusar e ampliar QA01 contraste, enquadramento, overflow e cobertura; validar conteúdo real por tela, não apenas aba selecionada. Baseline/candidate controlados quando aplicável.
6. Relatório consolidado, limites e testes de segurança e integridade; baixar ZIP e abrir imagens reais antes de concluir.
7. Revisão rigorosa, CI verde, sem merge até aceite.

## Limitações iniciais
Bloqueio de recursos externos (mapas, fontes e fotografias externas indisponíveis): registrar como limitação, não como defeito da interface. Avaliar cache de recursos públicos controlados posteriormente, sem liberar rede da aplicação. Primeiro cenário tem wishlist, não visitas oficiais preenchidas. Não reivindicar auditoria completa ou cobertura de todas as subabas até comprovação. QA02B fará avaliação estética, backlog priorizado e seleção de execução por arquivos.

## Segunda etapa — ampliação
- Fixtures preenchida/vazia/parcial via new_plan, upsert_choice, set_interest; quatro visitas sintéticas com atrações reais do catálogo e períodos opcionais, sem cotações ou horários inventados. Falha parcial injetada apenas na prévia financeira.
- Cenários adicionais para Itália (descoberta, roteiro, hospedagem, custos), cobertura de pendências, organizador europeu (visitas, calendário semanal/completo, grupos), cotações privadas e personalização financeira.
- Auditoria de contraste reutiliza o algoritmo QA01 com escopo global opcional; achados preexistentes são diagnóstico, não gate estético.
- Evidência incremental por cenário; asserções mais fortes de conteúdo em cada subaba da comparação.
- Ainda falta confirmar todas as rotas, os estados específicos, a matriz de resoluções, os assets externos e a revisão visual por meio da CI. Nenhuma alegação de captura bem-sucedida antes do artefato.

## Terceira etapa — foco em utilidade e densidade, desktop claro
Tema escuro adiado no QA02A, mantendo QA01 intacto. Não reduzir a auditoria à paleta: registrar indicadores descritivos de densidade, ações primárias acima da dobra, hierarquia, quantidade de controles/abas/expanders, tabelas, gráficos, texto repetido e largura útil. Não usar contagens como score automático; QA02B inspecionará os screenshots e os fluxos.
Ampliar comparação 3/5, catálogo/sugestões, descoberta filtrada/vazia/detalhada, cobertura transporte/atrações, pesquisa/decisões, geração de roteiro Itália e 15 dias, simulação alternativa. Separar execução por área para reduzir tempo e preservar artefatos independentes. Provar a captura antes de declarar cobertura. Continuam pendentes recursos visuais externos e perfis/distribuição de visitas/detalhes financeiros não exercitados.

## Quarta etapa — correção da primeira coleta desktop
A execução 48148327903 produziu 116 imagens (100 válidas, 16 de falha), 27/43 cenários aprovados. Testes convencionais e QA01 aprovados. Os manifestos mostram 15 timeouts no seletor de sidebar recolhida: o probe síncrono is_visible() era prematuro durante a montagem. Esperar a montagem e usar espera explícita do botão nativo em desktop; em mobile distinguir controle de expansão visível. Corrigir os títulos específicos dos calendários e viagens agrupadas conforme os renderers reais, sem afrouxar as asserções de conteúdo. Reexecutar a matriz desktop completa, preservar os relatórios anteriores como evidência histórica e não declarar correção validada até a nova CI.
