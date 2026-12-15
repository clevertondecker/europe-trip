# BASE04A — checkpoint de handoff (14/12/2026)

## Resultado verificável

- Escopo congelado: 5 candidatas × 68 destinos públicos × 2 direções = 680; todas pesquisadas em 19, 20 e 22/12/2026. Não inclui destinos pessoais ou Itália.
- [Consolidação](https://github.com/clevertondecker/europe-trip/actions/runs/49433270355) aprovada: artefato 16829448111, SHA256 `dd3d13e424d6219915c40a583ccc306b690c1737ccad3ecedb4382c34b692bdd`.
- Janela padrão: 556 relações com candidato preliminar completo, 15 com terminal de última milha, 109 sem candidato. Complemento de retorno 06h–15h para viagens longas: 72 completas preliminares adicionais, nunca usadas no bate-volta padrão. União: 643/680; 37 sem candidato na busca amostrada.
- [Review direto](https://github.com/clevertondecker/europe-trip/actions/runs/49432679723): artefato 16828649218, SHA256 `03cd8a9260e744332fbbeb6157eaabf7d6d1538c61cbb8bd37baad0e68b56921`. 39 pares de capturas em 16 relações passaram pelo validador REC06 de captura e por concordância de serviço/data/relógios/estações/linha. SNCF e Fluo são publicações do mesmo operador, não fontes independentes. Admissão oficial exige registro explícito e revisão de escopo no modelo; zero admitidas.
- [Composição NL](https://github.com/clevertondecker/europe-trip/actions/runs/49432394767): artefato 16828418141, SHA256 `4267615aa2c51c3d6181710a577afdd27b0644f04ab33ca031c427e0759db1aa`, dez relações de ida. [Retornos matinais](https://github.com/clevertondecker/europe-trip/actions/runs/49432990219): artefato 16830222790, SHA256 `fd013615870d959d2020e6d7168bf874be8bc4069701c153c1cbf085954dd7e1`, inclui dez retornos NL.
- [Acesso a atrações](base04a_attraction_access_2026_12.json): nove composições documentais em cinco relações de retorno de Haut-Koenigsbourg, não adicionadas à contagem GTFS; fonte oficial e calendário visualmente conferidos. Oeschinensee e Rhine Falls permanecem com última milha por revisar.

| Base | Completa janela padrão | Terminal | Retorno diurno adicional | Sem candidato | Captura direta revisada |
|---|---:|---:|---:|---:|---:|
| Benfeld | 117 | 4 | 13 | 2 | 4 |
| Barr | 113 | 3 | 14 | 6 | 4 |
| Brumath | 115 | 4 | 12 | 5 | 2 |
| Rouffach | 113 | 4 | 12 | 7 | 6 |
| Châtenois | 98 | 0 | 21 | 17 | 0 |
| Total | 556 | 15 | 72 | 37 | 16 |

## Contratos e limites

- Não houve alteração do catálogo canônico, TripPlan, ranking, persistência, orçamento ou roteiro ativo. Todos os novos arquivos são pesquisa, testes, auditorias e workflows isolados no branch.
- Pares de bate-volta: mesma data, IDs de parada escopados ao feed nas duas pontas, retorno antes da meia-noite, ≥4h de permanência, opcionalmente ≤90 min por perna. Não tratar a busca limitada como mínimo ou prova de ausência.
- Handoff B: consumir ledger auditado, preservar status/direção/janela, resolver lacunas e registrar capturas explicitamente conforme DATA62/REC06 antes de habilitar as novas bases. Comparar com 34 bases existentes só com métricas equivalentes; não misturar cobertura preliminar e qualificada.
- Handoff C: última milha e referências de tarifa apenas com fonte/data/condições. Linha 500, EUR 3 por passageiro/trecho em dinheiro em 2026, não cotação 2027. Não extrapolar.
- Retenção: artefatos Actions originais expiram; os sete feeds integrais vencem 15/03/2027. Backup privado local entregue ao mantenedor: `BASE04A-evidencias-2026-12.zip`, 23 ZIPs originais e manifesto SHA256, SHA256 do pacote `9f8b93d99ba9fa940c6e15b432444984d2ccc6518659e92b5ee9b3e635507033`. Não está anexado ao repositório; requer guarda durável pelo mantenedor e revisão das licenças antes de republicação. 
- Pendências: 37 relações sem candidato GTFS (cinco com alternativa documental), 15 terminais, admissão REC06 explícita, comparação homogênea com bases existentes, CI completa e review final. Transitous em escala não executado sem coordenação do provedor. Draft; sem merge automático, sem TinyFish, sem serviços pagos.
