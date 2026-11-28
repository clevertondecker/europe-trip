# DATA27 — Integração das evidências complementares do DATA26C

Continuação autorizada pelo usuário em 28/11/2026, após merge do PR #278 (e720ec052458e6c6ce602f0b299d35461812edea; CI do HEAD 9f930b1 aprovado). Novo PR único, escopo congelado. A fonte de pesquisa é docs/prompts/DATA26C_DECISION_QUALITY_REVIEW.md, não uma fonte operacional. Não copiar alegações sem confrontar a fonte original; datas e preços indexados não provam disponibilidade futura.

## Checklist de implementação
- [x] DATA26A / UX132C2: integrar 15 candidatos de hospedagem das cinco bases, em classificação documental distinta de cotação; reusar contrato existente, diferenciar candidato preliminar, mobiliário, serviços e internet anunciada versus comprovada. Janela hipotética 29/09–27/11/2027 (59 noites), dois adultos, sem editar TripPlan. Não preencher cotações sem total, taxas, caução, condições, cancelamento e disponibilidade efetivamente consultados. Registrar bloqueios.
- [x] Integrar cinco referências de transporte urbano contemporâneas com validade, preço por adulto/mês, fonte e elegibilidade, sem sobrescrever snapshot histórico nem inferir elegibilidade residencial. Cesta local completa só se evidência comparável; não inventar valores.
- [x] Integrar evidências das 11 atrações e acessos já pesquisados nos contratos existentes, preservando IDs, valores anteriores, conflitos, tarifas variáveis e expiradas; não converter distância reta em caminhada, nem declarar duração desconhecida como zero. Não alterar orçamento automaticamente.
- [ ] Avaliar Colmar e Luxemburgo sob condições comparáveis às amostras Paris, somente se serviços datados acessíveis; preservar lacunas caso não. Nenhuma expansão indiscriminada da pesquisa.
- [ ] Conferir revisão ferroviária, caso Strasbourg–Arlon e paridade DATA24/REC02 herdados do #278. Preservar denominadores 270/60, histórico, UX133, TripPlan, wishlist, orçamento, CHOICE/SCOPE/DRAFT, persistência e handoffs. Não criar motor, página ou ranking adicional.
- [x] Reutilizar Cobertura dos dados para evidências integradas, distinguindo tentativa, referência documental, cotação e disponibilidade; Markdown não é fonte de verdade em runtime.
- [ ] Testes específicos de contratos, projeção e interface, preservar baseline, verificar suite completa e CI do HEAD final; QA desktop/mobile quando disponível, documentar se não realizado. Relatório por domínio, sem métrica agregada artificial. Manter draft até review e autorização específica de merge deste novo PR.

Não reabrir #278. Commits pequenos, reais, com evidência e testes. Não declarar dados completos quando bloqueados; não fabricar fontes.

## Relatório de implementação (28/11/2026)

- Moradia: 15 candidatos documentais em cinco bases, incluindo um preliminar, separados de cotações. Zero cotações completas, disponibilidade e internet residencial comprovada continuam desconhecidas. Janela hipotética, sem alterar TripPlan.
- Vida cotidiana: cinco referências mensais urbanas por adulto; observações antigas preservadas, incluindo divergência de Metz. Cesta comparável completa ainda não documentada.
- Atrações: 11 revisões documentais, 3 gratuitas, 3 tarifas fixas, 2 variáveis, 1 expirada, 2 desconhecidas; acessos parciais em cinco atrações, conflito de 10/20 minutos em Metz preservado. Nenhum tempo de rota ou valor orçamentário inferido.
- Horários: cinco amostras Paris preservadas e três novas amostras de domingo 29/11/2026, consultadas em 28/11, com ida após 07:30, retorno antes da meia-noite, trens diretos e estações com identificação local da fonte. Strasbourg–Colmar: 07:51–08:21 / 22:06–22:39 (janela bruta 825 min); Mulhouse–Colmar: 07:45–08:04 / 23:25–23:44 (921 min); Metz–Luxembourg: 08:33–09:24 / 21:39–22:28 (735 min). URLs e serviços no contrato DATA26B. Não são cotações, disponibilidade ou duração líquida. Nancy–Luxembourg: fontes de ida e retorno com datas incompatíveis, não integradas; seis outros pares ainda não avaliados neste lote. Comparação incompleta, não afirmar ausência de serviço.
- Validação: testes de contratos/projeção acrescentados; suite e paridade DATA24/REC02/UX133 dependem do CI do HEAD final. QA visual desktop/mobile não realizado nesta execução. PR mantido draft, sem merge.

### Correção de integração após CI #2138
- O merge de teste com main (`23aea72`, ARCH15B) removeu `_https` em favor de `evidence_validation.is_https_url`. Candidatos e novas revisões usam o validador compartilhado.
- Catálogo histórico `data/attractions_2027.json` restaurado ao blob `6354e3c837bd0bf181e3fca7537b58509707bd43`, sem alterar testes/artefatos de auditoria. Revisões contemporâneas em `data/attraction_documentary_reviews_2026_11.json`, com validação de identidade, mesma projeção e sem efeitos financeiros.
- Suite anterior: 1534 testes, 2 falhas, 9 erros e 2 ignorados. Nova CI ainda necessária.

### Ajustes do review de código
- Escopo das cinco bases reutiliza RESEARCH_BASE_IDS (DATA25 e DATA26B1); janela de moradia compartilhada e estritamente de 59 noites; datas ISO pelo validador comum.
- Projeção de moradia carrega/valida uma vez; referência urbana evita revalidação no caminho padrão, aceita fonte injetada e valida entradas externas. Mantidos contratos legados de cotações sem candidatos.
- Interface sem código interno e com formatting.eur para novos valores. Testes de janela, injeção, validação única e datas acrescentados; CI pendente.
