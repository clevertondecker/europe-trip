# DATA51C3 — Comparação logística decisória

## Implementação e escopo

A interface existente Minha comparação > Logística passa a usar o modelo compartilhado de esforço editorial. As regras C2A e os gates documentais C1 foram extraídos sem intenção de alteração semântica; os módulos de auditoria reexportam as APIs anteriores. A UI usa a recomendação real, valida o escopo confirmado, consulta apenas pares dirigidos independentes fora da matriz e não reexecuta auditorias públicas. A matriz mantém ida, retorno, locais, divergências, fontes e limitações. O gráfico é condicional: duas ou mais referências homogêneas, mesmas bases, destinos e sentidos, sem extrapolação. A matriz documental anterior permanece recolhida como evidência/fallback. Custos, rotina, seleção e handoff permanecem no fluxo original. Nenhuma coleta externa.

## Auditoria

```bash
python -m tools.audit_data51c3_logistics_comparison
python -m tools.audit_data51c3_logistics_comparison --original-scope
```

A baseline medida em #398/CI 48042925353 foi 34 × 13, 344/438 ao menos um sentido, 112 bilaterais aproximadas, 94 sem classe conjunta; 540 ocorrências quantitativas, 46 qualitativas e 1.939 descritivas. São valores históricos de referência, não resultados da nova CI. A auditoria C3 produz perfis das 34 cidades com exemplos concretos de vantagem/desvantagem e filtros de evidência; cesta demonstrativa Colmar, Metz, Mulhouse, Strasbourg, Sélestat (não shortlist). A C2A será reexecutada pelos testes. A análise não força vencedora nem shortlist; a seleção de até cinco bases na interface não exclui alternativas. C2B permanece fechado.

Resultados da C3, paridade, revisão visual e CI ainda pendentes neste commit. Não confundir exemplos demonstrativos com escolha definitiva.

## Resultados medidos no primeiro HEAD (27ee0ae, CI 48046520028)

O teste de integração C2A/C3 produziu 442 ocorrências (34 × 13), 438 não locais, 344 classificáveis em pelo menos um sentido, 127 bilaterais documentais, 112 bilaterais aproximadas, 94 sem classe conjunta. Paridade com a baseline C2A confirmada pelo resultado emitido; a CI integral falhou em seis testes de apresentação, não no cálculo. O benchmark inicial também falhou por mudança de texto do cabeçalho compartilhado; não houve alteração dos fingerprints das projeções no ponto de falha. Correções preservam cabeçalho legado, matriz documental recolhida, identificação da matriz principal, escopo, bandeiras e acessibilidade, e isolam somente o painel novo no fingerprint legado (tempo completo, erros, warnings e limite de 250 ms mantidos). Nova validação necessária.

### Comparações concretas extraídas do resultado C3

| Destino/sentido | Referência A | Referência B | Diferença | Limitação |
|---|---:|---:|---:|---|
| Interlaken, ida | Mulhouse 134 min | Strasbourg 192 min | 58 min | Mantida sem amostras/opções; não é tempo típico |
| Interlaken, ida | Colmar 159 min | Strasbourg 192 min | 33 min | Mantida sem amostras/opções; não é tempo típico |
| Paris, retorno | Metz 90 min | Colmar 145 min | 55 min | Não se mantém ao excluir amostras/opções |
| Interlaken, retorno | Saint-Louis 145 min | Metz 342 min | 197 min | Não se mantém ao excluir amostras/opções |
| Obernai, retorno | Kehl 65 min | Mulhouse 107 min | 42 min | Não se mantém ao excluir amostras/opções |
| Basel, retorno | Saint-Louis 8 min | Offenburg 138 min | 130 min | Não se mantém ao excluir amostras/opções |

A cesta demonstrativa comum a Colmar, Metz, Mulhouse, Strasbourg e Sélestat não produziu sequer um estrato acumulável: nenhum gráfico de soma deve ser exibido para esta seleção pública. Não é evidência de inviabilidade dos passeios; há comparações direcionais em subconjuntos. A escolha tem tradeoffs: Metz para Paris, Mulhouse/Colmar para Interlaken em relação a Strasbourg, Saint-Louis para Basel e Interlaken em relação a algumas concorrentes, Kehl para Obernai. Manter as oito recomendadas para análise integrada (Colmar, Kehl, Metz, Mulhouse, Offenburg, Saint-Louis, Sélestat, Strasbourg); não excluir promissoras ou alternativas externas. Os resultados de vantagens de Aachen, Arlon, Esch, Freiburg, Liège, Lörrach, Luxembourg City, Saarbrücken e Trier são sinais para inspeção, não promoção. Não há fundamento para forçar shortlist de 3–5, dada a cesta comum vazia neste exemplo, diferenças que desaparecem com filtros e hospedagem ainda não integrada. A C3 passa a expor o diagnóstico específico entre as 28 combinações de bases A para documentar vantagens nos dois sentidos de comparação e lacunas nos imperdíveis. C2B continua fechado. A conclusão editorial é avançar para comparação econômica das alternativas, não declarar uma base vencedora.
