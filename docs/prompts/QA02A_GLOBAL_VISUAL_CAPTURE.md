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

## Quinta etapa — cenário Itália de 15 dias
Execução 48151435034: 42/43 cenários aprovados, Explorar 22/22, Orçamento 6/6, Planejar 14/15; QA01 e testes convencionais aprovados. O manifesto de Planejar registra Locator.focus timeout no slider identificado por nome acessível; a imagem de falha mostra a timeline de 10 dias já renderizada. Localizar o stSlider pelo rótulo visível, usar o thumb real com teclas direcionais, conferir aria-valuenow após cada incremento e exigir que a sugestão gerada tenha os dias 01–15 em ordem. Sem mudanças produtivas ou injeção de duração no estado. Validar novamente por CI.

## Sexta etapa — oráculo de duração baseado no conteúdo
Execução 48154187076: 42/43 aprovados. O manifesto do cenário italy-fifteen registra TypeError ao converter atributo ARIA ausente para int. Remover a dependência desses atributos numéricos e usar a legenda real "N dias · N-1 noites · chegada e saída dependem dos voos." como oráculo de cada interação por teclado, limitado ao intervalo produtivo de 10–15 dias. Preservar a geração pela ação real e a asserção dos 15 dias da timeline. Acrescentar traceback ao manifesto de falhas para localizar erros futuros. Nenhuma alteração na aplicação produtiva. Nova CI ainda necessária.

## Sétima etapa — matriz de resoluções em tema claro
Execução desktop 48156503813, HEAD 8e7d666: 43/43 aprovados, 156 screenshots válidos (78 Explorar, 55 Planejar, 23 Orçamento), QA01 e testes convencionais aprovados. Artefatos 16213601073, 16214640774, 16214200701.
Adicionar à CI do PR 23 cenários mobile prioritários (todas as onze atividades públicas, quatro abas comparativas, estados da Itália, calendário e simulação) e 14 ultrawide (telas de decisão e densidade). Total previsto: 80 combinações cenário/resolução, distribuídas em nove jobs. Desktop permanece completo. Execução manual mantém a seleção de todas as telas e notebook sob demanda. Tema escuro adiado; QA01 permanece intacto.
O manifesto diferencia seleção prioritária e completa e o validador recompõe a matriz declarada. No mobile fechar a sidebar via controle real antes de interagir com o conteúdo e verificar que não encobre o viewport. Não alterar CSS produtivo para facilitar screenshots. Validar por CI; a matriz representa uma decisão de escopo, não uma auditoria visual concluída.

## Review pré-merge — confiabilidade e cobertura
HEAD f4ad457, execução 48158873357: 80/80 combinações, 328 screenshots válidos. Inspeção do artefato Planejar desktop (16214548714) confirma que "Viagens agrupadas" representa 0 viagens e não permite avaliar cards com pernoites. Preservar cenário vazio e adicionar cenário com grupo sintético de duas visitas, data elegível e um pernoite, via modelos canônicos e sem gravação externa (desktop e mobile). Novo total previsto: 82 combinações.
P1: relatório aceitava SHA de formato válido sem comparar com o checkout esperado e somente verificava primeiro/último tile, sem impedir lacunas entre capturas. Validar identidade SHA/perfil/área contra a CI, metadados de cada cenário, continuidade e decodificação PNG; adicionar testes negativos.
Limitações remanescentes: recursos externos bloqueados, falta de sessão autenticada e dados sincronizados; não interpretar avisos do ambiente como defeitos produtivos. Ainda não foram auditadas individualmente todas as imagens. A avaliação estética definitiva e a seleção inteligente de execução ficam para QA02B. Validar a nova CI antes de merge.

## Integração FIN06C2 — estabilidade do oráculo de timeline
Run 48188171107 em 9896e96: apenas italy-fifteen falhou. Artefato 16228829931: screenshot confirma slider 15 dias / 14 noites; traceback registra divergência na sequência após contagem de 15 headings. A sequência observada não foi registrada, portanto rerender transitório é hipótese, não causa comprovada. Trocar leitura síncrona por asserção Playwright reavaliável da lista ordenada completa, mais resumo da própria timeline de 15 dias/14 noites e nova verificação após settled. Falhar com textos esperados/observados caso a ordem realmente diverja. Não relaxar contagem, ordem, interação ou alterar código produtivo. Nova CI necessária.
