# QA01 — Validação visual antes do merge

O objetivo é permitir revisão visual sem publicar na main. Workflow independente de Validate Streamlit app e UX135C. Não modifica requisitos de produção, TripPlan, autenticação, GCS ou dados.

## Uso

1. Abra o workflow **Visual QA — comparison** do PR.
2. Em Artifacts, baixe **visual-report**, extraia o ZIP e abra index.html.
3. Compare os screenshots baseline/candidate lado a lado por seção e viewport. Clique nas imagens para abrir no tamanho original.
4. Revise legibilidade, hierarquia, densidade, contraste e alinhamento, além dos testes existentes. Pipeline verde não é aprovação estética. Registre o aceite visual antes de mergear PRs de UX.

A baseline é o SHA base do PR; o candidato é seu HEAD, não o merge sintético. Em execução manual, ambos usam o SHA selecionado (smoke test). Ambos rodam a mesma fixture e mesmas dependências instaladas do candidato; mudanças de dependência exigem comparação adicional se relevantes. A fixture usa o renderer de comparação real com dados versionados, confirma o escopo pelo botão real e prepara apenas a seleção efêmera de cidades. Não executa app.py, login, navegação global ou persistência. Não equivale a homologação integral. Tema claro usa configuração do checkout; escuro é configuração explícita de teste. O caso parcial usa dois destinos e mantém lacunas reais do snapshot, não simula indisponibilidade de infraestrutura.

Oito cenários por versão: 2/3/5 bases em desktop 1440×900 e mobile 390×844, 2 bases em tema escuro, e escopo parcial desktop. Capturas reais em tiles sobrepostos por seção, sem modificar CSS/altura do viewport para a fotografia. Relatório inclui dimensões dos cards e seções, versões e SHA. Não há score ou diff de pixels automático. Falhas de renderização, navegação e seleção reprovam a execução; overflow novo do candidato é reprovação, overflow comum é registrado para avaliação. A evidência de falhas é publicada quando disponível. Retenção 14 dias.

## Escopo de segurança

Runner hospedado sem credenciais de produção, checkout sem credenciais persistidas, permissões somente leitura, sem pull_request_target, sem alteração de estado oficial. Browser bloqueia recursos HTTP externos. Não inclui dump de sessão. A fixture não é uma rota ou feature de produção.

## Local

Instale requirements.txt e playwright==1.56.0 em ambiente de desenvolvimento, depois execute python -m playwright install chromium. A partir da raiz:

```bash
python tools/visual_qa/capture.py --repo . --output visual-report/candidate
```

Para comparar dois checkouts, execute o mesmo capture.py do candidato com --repo apontando para a baseline e --output visual-report/baseline; depois python tools/visual_qa/report.py visual-report.

## Aceite inicial

QA01 somente está operacional após workflow real produzir as oito evidências de cada checkout e o relatório abrir corretamente. Nenhum ganho visual da UX136E é reivindicado por este PR.
