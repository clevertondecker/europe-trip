# FIN14 — Encerramento documental parcial e continuidade

Data de referência: 14/12/2026. PR [#471](https://github.com/clevertondecker/europe-trip/pull/471). Review de suficiência [6342158062](https://github.com/clevertondecker/europe-trip/pull/471#pullrequestreview-6342158062). Após apresentação do parecer, o mantenedor autorizou prosseguir com a consolidação da entrega parcial e validação de integração. Este documento não certifica suficiência das faixas, não modifica os critérios de qualificação nem autoriza merge sem os gates técnicos finais.

## 1. Resultado entregue e limites

Baseline FIN13 `5bb9202ebca0607da92872423a36693e474e5eab`; HEAD documental revisado `e691c66f7de8ca5ed61e732b9b7bc4c26ccbb32e`. O escopo original permanece no [prompt histórico](../prompts/FIN14_QUALIFIED_HOUSING_PERIPHERY.md).

| Indicador estruturado | Antes | Depois |
|---|---:|---:|
| Candidatos | 68 | 106 |
| Referências mensais | 75 | 80 |
| Indicadores de mercado | 25 | 25 |
| Cotações integrais confirmadas | 0 | 0 |

38 novos candidatos documentais; cinco candidatos anteriores e quinze referências mensais tiveram campos revisados. Não somar as duas categorias como inventário de imóveis únicos. Três novas observações mensais datadas de Sélestat foram estruturadas, mantendo preços exibidos, moeda, componentes conhecidos e status não confirmados. Correções de tipologia, identidade, escopo, valores e condições foram registradas sem promover hipóteses a cotações. Os municípios externos não alimentam os preços das cidades centrais. Não alterar `TripPlan`, ranking, motor, ledger ou dados privados.

### Metas não atingidas — não encerradas como sucesso

- Meta de 10–15 imóveis distintos comparáveis por base prioritária quando viável: insuficiente, conforme review.
- Cinco janelas (29/34/39/44/49 noites a partir de 23/09/2027): 21/25 células com displays mensais no quadro de cinco candidatas periféricas; não são 21 cotações. Nenhuma cotação integral confirmada. Data e preço de uma reserva futura não precisam ser garantidos para planejamento, mas duração, identidade, ocupação, unidade de preço e encargos precisam ser verificáveis.
- Cesta comparável e custo completo de acesso/retorno periférico: parcialmente pesquisados; nenhum benefício líquido conclusivo nem promoção oficial de base.
- Representatividade: não há evidência de distribuição de mercado, intervalos probabilísticos ou redução de incerteza suficiente para declarar faixas confiáveis. Os estados atuais de insuficiência permanecem. A entrega parcial preserva a coleta e correções, não certifica a melhoria de faixa originalmente pretendida.

## 2. Evidência efetivamente utilizada pelo motor (replay histórico)

[Replay do HEAD e691c66, run 49427125532](https://github.com/clevertondecker/europe-trip/actions/runs/49427125532), job 152142308008: leitura de 25 registros pareados antes/depois, 25/25 housing idênticos, zero diferenças em total, caixa e recomendado; quatro mudanças apenas no inventário de grupos Metz (50/55/60/65 dias totais). CI 5/5 no HEAD revisado, incluindo [Validate Streamlit](https://github.com/clevertondecker/europe-trip/actions/runs/49427125546). Validação visual baseada nos checks, sem nova inspeção individual de imagens neste review. Resultados históricos não certificam o commit de integração.

| Base | Amostra central efetiva nas janelas de 34–49 noites | Substitutos documentais | Lacuna principal |
|---|---:|---:|---|
| Colmar | 1 | 2 | 29 noites sem faixa; 34 sem dispersão de aluguel sustentada |
| Sélestat | 1 tarifário | 2 | Ausência de grupo mensal central comparável, substitutos do mesmo operador |
| Mulhouse | 1 (dois quartos) | 1 | 29/34 noites sem dispersão sustentada; grupo T2 insuficiente |
| Metz | 2 | 2 | Grupo pequeno, encargos e duração |
| Strasbourg | 3 | 1–2 | 29 noites sem faixa integral |
| Saverne | Não coberta no replay | Não avaliado | Ausência de grupo mensal básico qualificado no levantamento |
| Haguenau | Não coberta no replay | Não avaliado | Divergência de condições e ausência de grupo mensal básico qualificado |

Cinco de 25 cenários têm `rent_dispersion_supported=false`, incluindo os dois sem faixa. Nos outros casos, dispersão documentada não equivale a representatividade. Os substitutos são alternativas para estresse de custo, não amostras equivalentes ao grupo central. Para valores e sensibilidade, ver seção "Auditoria de suficiência das faixas" no [relatório de pesquisa](FIN14_HOUSING_PERIPHERY_RESEARCH.md).

## 3. Índice de evidências, incluindo lotes posteriores

A [auditoria extensa](FIN14_HOUSING_PERIPHERY_RESEARCH.md) preserva fontes individuais, janelas, valores, conflitos, aliases e motivos de exclusão, inclusive os 51 IDs Airbnb periféricos e os tarifários Kintzheim/Mussig. Os comentários abaixo complementam a documentação versionada, sem entrada adicional no JSON por falta de qualificação. Todos são registros documentais, não novos valores no ledger.

| Registro | Evidência e decisão |
|---|---|
| [Barr — rechecagem de transporte](https://github.com/clevertondecker/europe-trip/pull/471#issuecomment-7717930656) | Sábado 19/21 e domingo 14/15 serviços diretos amostrados (ida/volta); não comprova último retorno ou calendário de 2027. Rechecagens PAP e exclusões por layout. |
| [Lote Abritel/Roomlala](https://github.com/clevertondecker/europe-trip/pull/471#issuecomment-7718330095) | Quatro totais de 28 noites em 15/03–12/04/2027, casal: Eschbach-au-Val EUR1302, Houssen 2594, Andolsheim 2581, Zimmerbach 3683. Outra época, municípios externos, tipologias distintas. Niedermorschwihr EUR1709/mês e Hunawihr EUR913/mês com condições pendentes. |
| [Lote Abritel e centrais](https://github.com/clevertondecker/europe-trip/pull/471#issuecomment-7718372844) | Oberhergheim EUR1135, Kintzheim EUR1732, Dieffenthal EUR2012 na mesma janela de março/abril. Rouffach EUR1428 já existente. Sem preço datado central; hipótese de alias CasaSavernoise/O Sohno, não somar sem identidade individual. |
| [Studapart e tarifa Turckheim](https://github.com/clevertondecker/europe-trip/pull/471#issuecomment-7718602945) | Mulhouse Studapart 159328 EUR750/mês: painel início 01/10/2027, incompatível com entrada 23/09, descrição divergente. Turckheim Marie-Rose EUR1300/mês + EUR150 aquecimento em meses frios, máximo dois meses, provável alias Airbnb 21455762; não aplicar a Colmar. Colmar 3270367771 EUR900/mês pausado, ano indeterminado. |
| [Último lote e operador direto](https://github.com/clevertondecker/europe-trip/pull/471#issuecomment-7718650159) | Mulhouse Airbnb 33043943 EUR700/mês com tipologia ambígua; Colmar Studapart 78284 EUR565 com conflito de contas/prazo; duas ofertas HousingAnywhere inativas. Le Confort de l'Ours: sete unidades, desconto longo não quantificado e checkout inacessível; não contar sete amostras. |

Os registros acima preservam as referências e critérios de rejeição sem reproduzir o relatório inteiro. Não houve revalidação ao vivo de todas as URLs neste encerramento. Sem novas despesas ou uso de TinyFish nesta fase; pesquisas com baixo retorno marginal interrompidas.

## 4. Handoff e backlog direcionado (não execução automática)

- Colmar, Mulhouse e Sélestat: prioridade para novas evidências individuais centrais com quarto separado, casal, internet e escopo de contas, especialmente 29/34 noites e grupos comparáveis; não reutilizar imóveis externos nem misturar unidades/encargos.
- Metz/Strasbourg: aumentar grupos de mesmo escopo; resolver 29 noites de Strasbourg. Saverne/Haguenau: pesquisa separada de duração e condições. Reavaliar fontes quando tiverem calendário ou tarifários aplicáveis, sem repetir bloqueios. Não abrir novos lotes pagos nem exigir reserva/contato sem autorização.
- [BASE04A #476](https://github.com/clevertondecker/europe-trip/pull/476): Barr, Benfeld, Brumath, Rouffach, Châtenois — matriz direcional completa. [BASE04B #477](https://github.com/clevertondecker/europe-trip/pull/477): qualificação comparável. [BASE04C #478](https://github.com/clevertondecker/europe-trip/pull/478): integração de custos e eventual habilitação. Usar a auditoria FIN14 como fonte de triagem, não prova de suficiência. A conclusão documental parcial não dispensa gates de C nem autoriza adoção de bases.
- Continuidade financeira quando houver evidência material nova: atualizar somente mediante contratos atuais e replay, manter ausência explícita, sem alterar o orçamento até base documental adequada.

## 5. Gate de integração

Main de integração `9f925cf169d14da0d9c8f760c02ce244fbfb5141`, árvore `3f0440c68c1a2677d1e5d9e51ca7fcf1601d98fa`. Verificados os blobs dos três arquivos preexistentes modificados pela FIN14 contra baseline e main: idênticos no baseline e na main; os dois documentos adicionados pela FIN14 não constam no conjunto de alterações concorrentes. Usar árvore da main como base, preservar os cinco blobs do HEAD revisado e adicionar somente este documento. Merge commit na branch FIN14 com ambos os pais; sem force push e sem escrita na main.

Antes de merge do PR: confirmar estado integrado e diff restrito; executar CI e conferir replay FIN13/FIN08, contratos de dados, QA vigente, alterações esperadas e ausência de regressões; review final do HEAD integrado. Se falhar, corrigir sem flexibilizar critérios. Não habilitar auto-merge, não marcar como entrega integral, não mergear enquanto gate técnico pendente.
