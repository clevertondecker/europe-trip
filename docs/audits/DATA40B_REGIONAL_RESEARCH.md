# DATA40B — expansão regional do catálogo

## Resultado confirmado

Execução [46552646968](https://github.com/clevertondecker/europe-trip/actions/runs/46552646968), HEAD `7d34c3a0536e61d7fe7cc378bf595846528c1330`: 1.712 testes, zero falhas, dois ignorados. O resultado a seguir corresponde àquele HEAD, não à execução posterior do refactor de testes.

| Métrica | DATA40A | DATA40B |
|---|---:|---:|
| Referências REC06 | 112 | 125 |
| Pares documentados | 779 | 792 |
| Pares utilizáveis | 748 | 761 |
| Universo | 2.006 | 2.006 |
| Cobertura utilizável | 37,29% | 37,94% |

13 pares novos, nenhuma remoção, nenhum registro anterior modificado; hospedagem e transporte urbano preservados. Cesta de 11 destinos inalterada. Meta de +40 ainda não atingida.

## Admissões e limites

| Base | Destino | Minutos | Natureza |
|---|---|---:|---|
| colmar | selestat | 11 | Mínimo publicado em tabela datada |
| colmar | stuttgart | 142 | Mínimo publicado em tabela datada |
| colmar | dijon | 95 | Mínimo publicado em tabela datada |
| colmar | annecy | 398 | Mínimo publicado em tabela datada |
| saverne | selestat | 53 | Mínimo publicado em tabela datada |
| selestat | saverne | 52 | Mínimo publicado em tabela datada |
| selestat | saint_louis | 48 | Mínimo publicado em tabela datada |
| freiburg | karlsruhe | 60 | Mínimo secundário, suporte publicado |
| freiburg | baden_baden | 43 | Mínimo secundário, suporte publicado |
| offenburg | kehl | 17 | Mínimo secundário, suporte publicado |
| selestat | besancon | 155 | Mínimo publicado em tabela datada |
| colmar | beaune | 127 | Mínimo publicado em tabela datada |
| saverne | dijon | 163 | Mínimo publicado em tabela datada |

O manifesto contém URLs, datas, horários, serviços, estações e margens; são referências indicativas de ida, não confirmação de operação, retorno, conexão, preço ou validade em 2027. A concordância de mínimos ou de duração de exemplos não implica confirmação independente de um serviço. Páginas dinâmicas podem mudar; em Colmar–Sélestat o review não conseguiu reproduzir a data original de 01/12 especificamente. A tabela reconsultada de 02/12 mantém os valores relatados no review; não tratar isso como reprodução da amostra original. Não há captura original preservada das páginas de horários.

## Correção de duplicidade

CI 46550326681 observou 790 documentados/759 utilizáveis em vez de 791/760. Kehl–Offenburg já estava utilizável na baseline DATA40A; a referência suplementar foi retirada do overlay e retida somente no manifesto. Colmar–Beaune e Saverne–Dijon foram adicionados depois. O CI final de dados confirmou +13.

## Garantias de regressão

A baseline REC06 é uma cópia byte a byte do arquivo versionado no commit `8c42ad06f0780e45ea0a52a0fff87fb786a9ca18` (snapshot `data40a_rec06_snapshot_2026_11.json`). O teste de preservação compara integralmente o overlay real, não reconstrói a baseline com valores live. Os testes de evidência e de cobertura são separados. A medição projeta o overlay live completo, exige delta exato de conjuntos conforme manifesto e verifica células e qualificações não afetadas. Os totais e pares esperados vêm do manifesto; não existe uma segunda lista fixa no teste.

## Próximos passos

As consultas pendentes permanecem no manifesto. A coleta GTFS e auditoria de linhas brutas ([46553604823](https://github.com/clevertondecker/europe-trip/actions/runs/46553604823), [46557587816](https://github.com/clevertondecker/europe-trip/actions/runs/46557587816)) ocorreram em branch auxiliar. Os 73 pares distintos auditados não estão admitidos neste PR. O contrato de duração de um serviço datado não é o de mínimo publicado; qualquer futura admissão precisa preservar essa distinção. Sem alteração de critérios, motor, UI ou orçamento.
