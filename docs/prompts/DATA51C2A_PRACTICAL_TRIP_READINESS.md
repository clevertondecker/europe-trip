# DATA51C2A — Auditoria pragmática de viabilidade dos passeios

## Contexto e objetivo

Atue como Staff Software Engineer Python, especialista em planejamento ferroviário, qualidade de dados e tomada de decisão sob incerteza. O aplicativo serve para escolher uma cidade-base na Europa para uma estadia de cerca de dois meses na França, em setembro–novembro de 2027, com trabalho remoto durante a semana, passeios de fim de semana, Paris obrigatório e possibilidade de 1–2 pernoites fora da base por mês.

Precisão suficiente para escolher a cidade, não para comprar passagem. Horários de dezembro de 2026 são referências, não garantias de operação em setembro de 2027. Não exigir identidade de data entre sentidos para estimativas de planejamento, nem gastar tempo corrigindo divergências pequenas que não alteram a decisão. Preservar o rigor para alegações operacionais e os contratos produtivos existentes.

Dependência: PR #397 (DATA51C1). Antes de implementar, sincronizar com main após seu merge, reexecutar a baseline efetiva e verificar produtores REC12D1, DATA51A, DATA51C1 e DATA49B; não assumir que a CI anterior permanece válida.

## 1. Escopo e abordagem

- Auditar offline todas as 34 bases e os 13 destinos da cesta pública existente (442 combinações, locais separados). Priorizar análise detalhada do grupo A (8 bases, 102 combinações não locais) e B (7 bases, 90), sem excluir as demais. Recalcular grupos pelos produtores vigentes e registrar desvios da baseline.
- Reaproveitar referências selecionadas, evidências REC06/REC11, manifestos, contextos DATA13/REC12D1 e outros insumos já aceitos. Respeitar precedência produtiva. Não criar um segundo catálogo ou modificar registros de origem.
- Preservar por sentido: duração e semântica (mínimo publicado, amostra, faixa), modalidade, estações/cidade, baldeações quando conhecidas, fonte, data, limitações e eventual evidência de frequência/serviço de fim de semana. Separar estimativa editorial de fato documentado.
- Uma fonte datada em outro dia pode apoiar estimativa, desde que a identidade do destino, modo e tipo de serviço sejam coerentes. Divergências menores de horário, nomenclatura inequívoca de estação e datas não equivalentes não bloqueiam a análise aproximada. Estações materialmente distintas, transferências urbanas não contempladas, serviço sazonal, rota incompleta e divergências que mudem categoria exigem ressalva ou indeterminação.
- Não somar mínimos como tempo esperado, não inventar média, frequência, disponibilidade de retorno ou baldeações. Não presumir simetria como fato. Se só um sentido tiver referência razoável, permitir estimativa unilateral de conveniência explicitamente identificada (hipótese de simetria apenas como cenário exploratório, nunca como retorno comprovado nem faixa calibrada). Não usar distância geográfica como duração.
- Usar faixa somente quando sustentada por observações comparáveis ou cenários explicitamente rotulados; se só existir uma amostra, mostrar a amostra e a limitação, não acrescentar margem percentual arbitrária. Se fontes divergirem materialmente, mostrar a incerteza. Sem prometer conexão ou disponibilidade 2027.

## 2. Classificação indicativa e confiança

Implementar função pura, determinística, separada dos produtores de ranking. Limites editoriais configuráveis em minutos por sentido: até 90 confortável; >90 até 150 viável; >150 até 210 cansativo; >210 pernoite a considerar. Para duas referências adequadas, usar o maior tempo por sentido como indicador conservador, sem confundir com duração total; para uma referência, classificar somente como estimativa unilateral de baixa confiança. Se faixa cruzar limites relevantes, apresentar categorias possíveis ou indeterminação, sem escolher artificialmente a melhor categoria. Local é categoria própria. Ausência de dados não é passeio ruim. Pernoite a considerar não significa obrigatório, nem impossibilidade de bate-volta.

Separar classe logística de nível de evidência: bilateral aproximada (ambos sentidos coerentes, sem exigir datas idênticas), unilateral indicativa, contexto insuficiente/indeterminado, local. Qualidade de fonte e semântica restringem confiança: duas fontes compartilhando feed não constituem confirmação independente. Uma opção documentada atual não garante representatividade de fim de semana.

Frequência, baldeações e calendário de fim de semana são fatores explicativos quando existentes, não pré-requisitos universais. Não inventar valores nem penalizar lacuna como zero. Destinos sazonais ou com conexão urbana importante devem receber alerta relevante. Não calcular horas aproveitáveis a partir de horários incompatíveis; se desejar exemplificar, usar janela hipotética configurável (ex.: 08–20), duas durações adequadas e rotular cenário, sem apresentar como itinerário. Não implementar agenda/roteiro de fim de semana nesta fase.

## 3. Metas e critérios de aceite

Baseline pós-DATA51C1 observada: 344/438 idas qualificadas, 127/438 bilaterais (A 56/102; B 40/90), imperdíveis A 28/31 e B 27/28; confirmar na main. Zero candidatos semânticos estritos no grupo A não significa zero utilidade aproximada.

Metas de resultado (objetivos, não números garantidos):
- A: pelo menos 85% (87/102) de combinações não locais com classificação indicativa sustentada (bilateral ou unilateral explicitamente separadas).
- A+B: pelo menos 80% (154/192) classificáveis, mostrando separadamente a cobertura bilateral aproximada e a unilateral. Nunca rebatizar unilateral como bilateral.
- A: pelo menos 90% (28/31) dos imperdíveis com classificação sustentada, e explicitar individualmente os restantes; manter Paris obrigatório e cesta original como controle.
- Analisar comparabilidade de escopo comum entre bases e sensibilidade a limites ±30 min e à remoção de hipóteses unilaterais. Identificar 3–5 bases candidatas ao piloto somente se sustentado pelas evidências; se resultados inconclusivos, manter conjunto maior e explicar por quê. Não alterar ranking produtivo, nem inventar desempate.
- 100% das classificações rastreáveis à evidência e à semântica original; zero retorno fabricado, zero garantia 2027, zero alteração dos dados produtivos, zero regressão em ranking/orçamento/roteiro.
- Mostrar contagens e percentuais por grupo/cidade, classe, nível de evidência, cobertura dos imperdíveis e lacunas decisivas; não maquiar denominador, esconder indeterminados ou mudar limites para atingir meta. Se não alcançar metas, reportar valor real e causas.

## 4. Limite de esforço e decisão de continuidade

DATA51C2A é auditoria offline; zero pesquisas externas e zero admissões novas neste PR. Não repetir 108 pesquisas nem implementar novo coletor ou flexibilizar REC06. Identificar no máximo 12 lacunas direcionadas candidatas a pesquisa no futuro piloto DATA51C2B; priorizar somente lacunas que possam mudar a escolha da base, classe de passeio, necessidade de pernoite ou acesso a imperdível. Divergência pequena que não muda classe, duplicação de fonte e diferença de data isolada não justificam pesquisa. Se a cobertura atual já permite decisão estável, recomendar pular o piloto externo e avançar à comparação. Se falta de evidência impede decisão, propor piloto pequeno e medir valor marginal; não expandir automaticamente.

## 5. Entregáveis técnicos

- Inspecionar arquitetura e reutilizar funções atuais; propor módulo puro de classificação e CLI offline, preferencialmente tools/audit_data51c2a_practical_trip_readiness.py, com relatório JSON e resumo legível, sem novo estado persistente desnecessário.
- Relatório em docs/audits/DATA51C2A_PRACTICAL_TRIP_READINESS.md: baseline, critérios, resultados reais, quadro por cidade/grupo, imperdíveis, sensibilidade, shortlist condicional, lacunas de alto impacto e recomendação go/no-go para C2B/C3.
- Testes unitários de fronteiras 90/150/210, dados ausentes, local, ida unilateral, semântica de mínimo, datas diferentes, estações incompatíveis, conflitos de classe, sazonalidade, hipótese exploratória e ausência de garantia futura. Testes de integração de paridade com produtores existentes, escopo/denominadores, rastreabilidade, determinismo, separação bilateral/unilateral, não mutação de fontes e ranking. Cobrir que nenhum caso incerto vira exclusão automática ou pernoite obrigatório.
- Rodar CI integral e review rigoroso; atualizar descrição com resultados medidos. Não implementar DATA51C2B/C3/D, UI, roteiro, novos pesos, política de decisão ou compras de passagem. Não mergear automaticamente.

## 6. Condição de encerramento

A entrega é a auditoria que responde: os dados atuais já permitem comparar de forma aproximada e útil a logística das bases? Onde a incerteza pode realmente mudar a decisão? O PR pode ser concluído com metas quantitativas não atingidas se o diagnóstico for transparente, reproduzível e indicar um próximo passo limitado; não perseguir 100% de cobertura ou previsão operacional distante. Implementação somente após aprovação deste prompt.
