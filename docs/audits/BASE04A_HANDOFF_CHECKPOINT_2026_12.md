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

## Atualização do checkpoint — rodada 7

- [Colmar 830/816](https://github.com/clevertondecker/europe-trip/actions/runs/49433975014), 11 testes aprovados, duas relações adicionais de ida Rouffach–Eguisheim/Riquewihr. [Auditoria](base04a_colmar_local_2026_12.json).
- [Ledger atualizado](https://github.com/clevertondecker/europe-trip/actions/runs/49434238864): artefato 16830074644, SHA256 `d6b47da6f3fa48a0d2293365063d439f80a1e822af0e61c54e60d43945b98e40`; 558 completas preliminares na janela padrão + 15 terminais + 72 retornos diurnos = 645/680. 35 sem candidato em qualquer janela (5 alternativas documentais do castelo mantidas separadas). Por base: Benfeld 134/136, Barr 130/136, Brumath 131/136, Rouffach 131/136, Châtenois 119/136. Nenhuma admissão oficial.
- [Isolamento de produção](https://github.com/clevertondecker/europe-trip/actions/runs/49434417348) aprovado; artefato 16828389944, SHA256 `63dd5d0feb2931d9074041f5fb2ac531163b4db090ebc232b4b1f8a785276e55`. Snapshots do catálogo, pesquisa, ferrovia, opções de bases e REC06 idênticos ao baseline congelado. 34 bases, 68 destinos, 559 referências REC06 (incluindo pendentes/não comparáveis), 150 referências datadas na mesma janela; não equivalem a pesquisa integral ou ao indicador de pares exatos. Nenhuma regressão nesses cinco conjuntos. Primeiras execuções do verificador falharam por dependência do coletor e comparação de IDs brutos, corrigidas; não eram falhas da produção.
- [Lacunas restantes](base04a_remaining_gaps_2026_12.json): 33 relações com caminho estático de até cinco arestas nos extratos (não uma viagem válida), duas de Châtenois–Wengen sem caminho estático nesse limite. [Última milha suíça](base04a_swiss_last_mile_2026_12.json): cinco relações com hipótese documental de caminhada na margem norte do Reno, sem conversão da margem sul, sem contagem nova. Oeschinensee publicou horários de outono 2027, mas tarifas/reservas pendentes; não confundir Kandersteg com o lago.
- Backup local v2 `BASE04A-evidencias-2026-12-v2.zip`: 26 artefatos originais, SHA256 `b5056a00694b75a24e0684ca0eae9ae928a887b14ea5b31048ab0edc5eb7372c`. Guarda durável pelo mantenedor ainda necessária; não publicado no repositório.
- Gate residual: qualificação explícita REC06, 35 lacunas, 15 terminais e CI geral final. Não repetir consultas sem ganho; não considerar falta de evidência ausência de transporte. Draft mantido.

## Consolidação de suplementos — rodada 8

[Ledger final de pesquisa](https://github.com/clevertondecker/europe-trip/actions/runs/49436450787) aprovado, artefato 16830848130, SHA256 `2b8573b6393ba0711ef0fdf437b49bec8096ee38d5682f07119073012cd9f850`. [Manifesto](base04a_gap_and_direct_supplements_2026_12.json). Categorias disjuntas:

| Base | Preliminar completa | Terminal | Documental | Sem alternativa | Relações diretas revisadas |
|---|---:|---:|---:|---:|---:|
| Benfeld | 130 | 4 | 2 | 0 | 4 |
| Barr | 127 | 4 | 4 | 1 | 5 |
| Brumath | 127 | 4 | 5 | 0 | 5 |
| Rouffach | 129 | 4 | 3 | 0 | 7 |
| Châtenois | 124 | 4 | 3 | 5 | 0 |
| Total | 637 | 20 | 17 | 6 | 21 |

657 relações com candidato GTFS (96,6%, inclusive terminais), 674 com alguma alternativa (99,1%, incluindo documentais), 680 tentativas. A coluna direta é subconjunto, não categoria adicional. Zero admissões oficiais.

- Paris: [12 relações documentais](https://github.com/clevertondecker/europe-trip/actions/runs/49435271977), transferência urbana estimada, sem horário datado de metrô; não incluir nos indicadores padrão.
- Suíça: [12 relações](https://github.com/clevertondecker/europe-trip/actions/runs/49435793652) com até seis pernas e janela de retorno 06h–22h, sete completas preliminares e cinco terminais. Não equivalem a bate-volta.
- Diretas: [registro explícito isolado](base04a_direct_registry_2026_12.json) revalidado em 49435441872; [corredores](https://github.com/clevertondecker/europe-trip/actions/runs/49436007867) com 216 correspondências adicionais brutas. União deduplicada 221 serviços datados, 21 relações, mesma operadora SNCF/Fluo. Validador de capturas existente passou; registro/admissão oficial permanece para revisão de escopo BASE04B, sem afrouxar REC06.
- Lacunas residuais: Barr←Annecy, Châtenois←Annecy/Arras/Dinan/Rennes e Châtenois→Wengen. Não equivalem a ausência de transporte. Última milha: 20 relações (terminais não são atrações). Handoff C deve pesquisar acesso e tarifas com datas/condições.
- Backup privado v3 `BASE04A-evidencias-2026-12-v3.zip`: 30 artefatos ZIP originais, hashes conferidos; SHA256 `429348f67bf3579162bb1c496003370848f796f06b4a06d19165beeaf6b74ab1`. Arquivo local entregue ao mantenedor, não publicado no GitHub; guarda durável necessária. O ledger final é o artefato 16830848130; não substituir os indicadores de janela padrão com as contagens de suplementos.
- CI geral de versões anteriores cancelada por novos commits; gate agregado falhou por cancelamento de shards. Não tratar como CI verde. Revisão final deve conferir HEAD estável. Preservar draft enquanto houver lacuna material, zero promoção, sem merge automático.
