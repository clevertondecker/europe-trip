# FIN22 — Comparação financeira e sensibilidade das cidades-base

## Objetivo
Transformar FIN21 (#506, merge d4ae372) e evidências logísticas existentes em comparação útil para escolher a base, sem substituir automaticamente Colmar ou o TripPlan. Trabalhar com 15 bases FIN21: Colmar, Sélestat, Strasbourg, Mulhouse, Metz, Saverne, Saint-Louis, Benfeld, Brumath, Rouffach, Barr, Châtenois, Haguenau, Thionville e Belfort. Incluir todas mesmo com lacunas. Casal, apartamento inteiro, quarto separado, cozinha e banheiro privados, dois postos simultâneos, internet e lavadora preferencial. Meta de hospedagem < EUR1000/30 noites, teto de interesse EUR1400, não filtro absoluto.

## FIN22A — Inventário e baseline (antes de escrever código)
- Ler AGENTS.md, contratos FINANCIAL_CONTRACT e RESEARCH_CONTRACT, FIN21 e checkpoint FIN19; verificar main atual e PRs concorrentes. Reproduzir contagens, não congelar números históricos (153 fichas, 81 mensais no merge FIN21).
- Mapear data26a_housing_evidence_model, housing_finance_model, planning_housing_groups, stay_financial_projection, financial_adoption_model, produtores de alimentação FIN09, logística/REC e tela Comparar bases. Confirmar nomes e interfaces reais no código. Documentar inputs, outputs, unidades, cobertura, dependências e lacunas; localizar cálculos equivalentes antes de propor novos.
- Reproduzir orçamento e roteiro ativos, ledger, ranking, cenários e testes relevantes; guardar baseline de regressão. Identificar se já existe simulação compatível e reaproveitar. Entregar matriz produtor -> campo -> consumidor e plano mínimo de alterações. Não criar nova camada se composição existente resolver.

## FIN22B — Cenários comparáveis
- Simular 30, 40 e 50 noites com início em outubro, novembro ou dezembro de 2027; mês é recorte de sensibilidade, não data contratada. Para janelas que atravessam meses, usar bandas e regras reais por noite/período; distinguir extensão a janeiro de 2028 e marcar lacuna sem evidência. Não aplicar multiplicador natalino global nem extrapolar tarifas além da validade.
- Usar janelas representativas reproduzíveis e explicitar datas técnicas, não alterar datas oficiais. Quando houver várias janelas válidas, mostrar faixa suportada e cobertura; não chamar mínimo/máximo de percentis ou preço provável sem amostra defensável.
- Compor hospedagem, alimentação, transporte local e passeios/pernoites incrementais pelos produtores existentes. Manter cesta de destinos, perfil de consumo, ocupação, dias úteis/férias e câmbio iguais para comparar bases. Explicitar quais componentes são comuns e quais variam. Não misturar lua de mel italiana, passagens internacionais ou custos afundados na comparação incremental.
- Separar aluguel, encargos obrigatórios, provisões, caução reembolsável e fluxo de caixa. Não tratar mês civil como 30 noites, não ratear mínimo contratual, não somar encargos inclusos duas vezes. Reusar regras de cobrança e Decimal/arredondamento existentes. Exibir EUR e BRL pelo câmbio canônico quando disponível.
- Ausência não é zero: total parcial deve indicar componentes faltantes e não competir com total completo como se fosse equivalente. Separar referência publicada, projeção, provisão, cotação confirmada e adequação remota; preservar conflitos e deduplicar identidades/operadores. Nenhum contato externo, compra, reserva ou coleta extensa neste PR.

## FIN22C — Decisão e sensibilidade
- Para cada base/cenário retornar componentes, faixa defensável ou ponto de referência, escopo, fontes, cobertura, limitações e estado de confiança fundamentado nas regras existentes; não inventar pontuação. Mostrar G2P, G2C e G3 independentemente.
- Comparar destinos acessíveis pela mesma cesta e critérios vigentes (incluindo Paris até 3h quando aplicável), tempo de deslocamento, frequência/viabilidade de ida e volta, custos e pernoites. Não inferir rota ausente como impossível, nem contar duas vezes pernoite já incluído no ledger. Usar dados logísticos existentes com validade e lacunas.
- Calcular diferença incremental entre bases somente para escopos equivalentes; ponto de equilíbrio = economia de hospedagem versus acréscimo de transporte/pernoites e demais custos diferenciais conhecidos. Mostrar tempo separado de dinheiro.
- Exibir alternativas por objetivo: menor custo comparável, melhor conectividade, equilíbrio (fronteira de Pareto sem pesos arbitrários), menor exposição sazonal, adequação remota documentada. Empates e insuficiência explícitos. Não declarar vencedor geral se evidência insuficiente; não excluir base por uma rota faltante. Não mudar ranking oficial REC ou adotar cenário.

## FIN22D — UX integrada
- Evoluir tela Comparar bases existente, sem nova página por padrão. Controles simples de 30/40/50 noites e mês; respeitar estado e preferências existentes. Resumo compacto de custo total/faixa, barras de componentes comparáveis, destinos e tempo; detalhes expansíveis com fontes, encargos, caução, lacunas e confiança. Mostrar todos os candidatos com filtro opcional e ordenação explícita; desconhecidos não aparecem como gratuitos.
- Comparar com base ativa como referência, sem gravar alterações. Usar design system atual, bandeiras existentes quando aplicável, responsividade e acessibilidade; evitar texto repetido e gráficos redundantes. Nenhum dado fictício na UI produtiva. Se já houver componente equivalente, adaptar em vez de duplicar.

## FIN22E — Testes e encerramento
- Fixtures sintéticas: 30/40/50 noites, mês civil, mínimo, bandas festivas e virada de ano, encargos inclusos/ausentes, caução, alias, conflito, custo parcial, rota ausente, pernoite duplicado, empate e Pareto. Testar monotonicidade apenas quando regras tarifárias sustentarem; não impor proporcionalidade. Testar invariância da cesta e câmbio, ausência de adoção e persistência, e comparação com baseline.
- Reexecutar FIN01/08/09/13/15B/DATA27 e testes logísticos pertinentes, suíte padrão e QA visual global/financeiro/comparação. Registrar resultados e review formal; corrigir regressões antes de liberar.
- Critérios de aceite: 15 bases visíveis ou justificadas; cenários reproduzíveis com lacunas explícitas; nenhum preço inventado; comparabilidade e proveniência auditáveis; nenhuma duplicação de produtores/ledger; roteiro, orçamento salvo e ranking oficial intactos; UI legível; CI verde. Se a auditoria A mostrar que parte da proposta já existe, reduzir escopo e documentar. Não ampliar coleta nem abrir sub-PRs sem necessidade. Merge somente com autorização.

Estado inicial: especificação, implementação ainda não iniciada.
