# DATA54 — Primeiro lote de investigação (10/12/2026)

Baseline comum com UX139A: 2a0da49879d3f63798c069a9c542ab103fffb0dc.
As capturas mostram uma cesta privada de 15 destinos, não o fixture REC12 de 13.
Usar a ferramenta audit_data54_logistics com escopo público fixo e, separadamente, arquivo de IDs/prioridades explícitos quando disponível.

## Evidências secundárias consultadas

| Par dirigido | Mínimo / média min | Exemplo histórico da mesma página | Fonte |
|---|---:|---|---|
| Annecy → Wengen | 327 / 410 | 15/09/2026 07:44–13:11, 327 min, 4 trocas | https://www.thetrainline.com/en/train-times/annecy-to-wengen L140–155,192–197 |
| Belfort-Ville → Lauterbrunnen | 230 / 317 | 29/09/2026 09:06–12:56, 230 min, 3 trocas | https://www.thetrainline.com/en/train-times/belfort-ville-to-lauterbrunnen L150–172,193–196 |
| Annecy → Lauterbrunnen | 312 / 391 | 22/09/2026 05:44–10:56, 312 min, 3 trocas | https://www.thetrainline.com/en/train-times/annecy-to-lauterbrunnen L139–173,197–203 |
| Wengen → Strasbourg | 266 / 308 | 25/08/2026 13:11–17:39, 268 min, 3 trocas | https://www.thetrainline.com/en/train-times/wengen-to-strasbourg L134–160,188–200 |

Consultadas em 10/12/2026; exemplos de terça-feira, não horários atuais nem de 2027.
Annecy/Wengen e Belfort/Lauterbrunnen são candidatos a resumo indicativo de ida conforme o contrato DATA53. Annecy/Lauterbrunnen lista também operadores de ônibus; confirmar modo integral antes de propor admissão ferroviária. Não admitir retorno Wengen/Strasbourg por resumo comercial (contrato explícito de retorno exige evidência datada corroborada ou composição revisada).
Nenhum dos quatro pares consta no catálogo REC06 bruto da main consultada; isso não prova ausência em outras fontes. Confirmar precedência e projeção efetiva.

## Retornos de Wengen

DATA53 já tem cadeia oficial revisada para Wengen → Colmar, em 20/12/2026:
WAB 366 → R62 168 → IC61 984 → TER 96250, 17:11–22:04.
O trip ID TER 96250 termina em Strasbourg no feed, mas a retenção DATA53 só documenta o endpoint Colmar. Reutilizar as três pernas suíças revisadas, reter linhas originais das paradas Mulhouse/Strasbourg, validar calendário, sequência, permissões e regras da mesma composição. Não inferir horários das outras paradas do identificador de serviço. Se a composição for válida, registrar os dois retornos separadamente.

## Estado

- Inventário inicial implementado, não executado localmente.
- 4 candidatos documentados, zero novas admissões produtivas confirmadas.
- Tentativa de atualização do catálogo REC06 pelo conector falhou; consulta posterior confirma zero linhas DATA54. Manter candidatos no ledger e resolver a publicação de forma verificável.
- Metas: 80% de ida utilizável no escopo geral; 100% dos imperdíveis; 90% de retornos gerais e 100% dos imperdíveis em bases prioritárias. Não tratar meta como resultado.
- Próximo lote: inventário público completo, retenção oficial dos dois retornos de Wengen, demais lacunas por ordem de prioridade; testes e relatório antes/depois.
