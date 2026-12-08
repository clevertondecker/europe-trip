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
