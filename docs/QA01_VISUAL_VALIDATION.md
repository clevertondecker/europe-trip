# QA01 — Validação visual antes do merge

O objetivo é permitir revisão visual sem publicar na main. Workflow independente de Validate Streamlit app e UX135C. Não modifica requisitos de produção, TripPlan, autenticação, GCS ou dados.

## Uso

1. Abra o workflow **Visual QA — comparison** do PR.
2. Em Artifacts, baixe **visual-report**, extraia o ZIP e abra index.html.
3. Compare os screenshots baseline/candidate lado a lado por seção e viewport. Clique nas imagens para abrir no tamanho original.
4. Revise legibilidade, hierarquia, densidade, contraste e alinhamento, além dos testes existentes. Pipeline verde não é aprovação estética. Registre o aceite visual antes de mergear PRs de UX.

A baseline é o SHA base do PR; o candidato é seu HEAD, não o merge sintético. Em execução manual, ambos usam o SHA selecionado (smoke test). Ambos rodam a mesma fixture e mesmas dependências instaladas do candidato; mudanças de dependência exigem comparação adicional se relevantes. A fixture usa o renderer de comparação real com dados versionados, confirma o escopo pelo botão real e prepara apenas a seleção efêmera de cidades. Não executa app.py, login, navegação global ou persistência. Não equivale a homologação integral. O CSS global é carregado do checkout, e o sidebar sintético reproduz a largura disponível, sem reproduzir a navegação privada. Tema claro usa configuração do checkout; escuro é configuração explícita de teste, inclusive eventuais limitações do CSS produtivo. O caso parcial injeta falha determinística apenas na prévia financeira em memória, preservando logística e amostras de moradia. O navegador confere os valores visíveis por cidade contra as projeções canônicas antes e depois de navegar entre Logística e Resumo.

Onze cenários por versão: 2/3/5 bases em desktop 1440×900 com sidebar expandido e mobile 390×844 recolhido, 2 bases em tema escuro, cenário parcial desktop 2 bases desktop com sidebar recolhido e dois cenários ferroviários (Strasbourg × Mulhouse, Wengen e Interlaken em desktop/mobile). Capturas reais em tiles sobrepostos por seção, sem modificar CSS/altura do viewport para a fotografia. Relatório inclui dimensões dos cards e seções, versões e SHA. Não há score ou diff de pixels automático. Falhas de renderização, navegação, seleção, valores, integridade dos PNGs ou SHA reprovam a execução; overflow/alinhamento mobile novo do candidato é reprovação, problema comum é registrado para avaliação. Os contratos estáveis são data-base e data-field por cidade, chaves Streamlit dos controles e, para futuros renderers, data-qa-section (cards, tradeoffs, pending, actions); os títulos existentes são fallback para baseline. Mantenha esses contratos ou adapte explicitamente o harness para as duas versões. O runner é ubuntu-24.04, e mudanças em assets, CSS e dados versionados também disparam a validação. A evidência de falhas é publicada quando disponível. Retenção 14 dias.

## Escopo de segurança

Runner hospedado sem credenciais de produção, checkout sem credenciais persistidas, permissões somente leitura, sem pull_request_target, sem alteração de estado oficial. Browser bloqueia recursos HTTP externos, exceto CSS/fontes do Google Fonts utilizados pelo CSS real. Fontes efetivamente carregadas são registradas; divergência entre versões reprova. Se as fontes não carregarem em ambas, o fallback de sistema é uma limitação visual, não uma comprovação de fidelidade tipográfica. Não inclui dump de sessão. A fixture não é uma rota ou feature de produção.

## Local

Instale requirements.txt e playwright==1.56.0 em ambiente de desenvolvimento, depois execute python -m playwright install chromium. A partir da raiz:

```bash
python tools/visual_qa/capture.py --repo . --output visual-report/candidate
```

Para comparar dois checkouts, execute o mesmo capture.py do candidato com --repo apontando para a baseline e --output visual-report/baseline; depois python tools/visual_qa/report.py visual-report.

## Aceite inicial

QA01 somente está operacional após workflow real produzir os onze cenários completos de cada checkout e o relatório abrir corretamente. Nenhum ganho visual da UX136E é reivindicado por este PR.


## UX136E — contraste e enquadramento
A captura mede a área realmente visível abaixo do cabeçalho fixo e registra a posição inicial de cada seção. O relatório também registra contraste calculado do texto nos cards, síntese, pendências, títulos e controles de ação. Limiares AA: 4,5:1 para texto normal e 3:1 para texto grande. O baseline pode exibir falhas existentes; o candidato não pode apresentar falhas nos elementos medidos. A auditoria trabalha com cores sólidas computadas e não equivale a certificação WCAG completa (gradientes, imagens, pseudo-elementos e outros estados não são cobertos). A inspeção visual permanece necessária.
