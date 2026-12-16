# BASE04E — Paris: conferência das pernas em GTFS

Reprocessamento local dos 30 arquivos de Transitous e dos dois ZIPs retidos BASE04A. 316 ocorrências de pernas ferroviárias (não serviços únicos): 201 com uma correspondência em cada publicação, 91 com correspondência única em apenas uma, 24 sem correspondência única. Comparação por data de serviço ativa, número comercial, nomes normalizados das estações, horários locais exatos, sequência e permissão de embarque/desembarque. Não é uma prova de identidade física: nomes normalizados podem coincidir. Ainda é preciso revisar IDs de estações, regras de transferência específicas, caminhos e a proveniência íntegra. Duas publicações do mesmo operador não constituem fontes independentes.

| Base | Cadeias de ida | Cadeias de volta | Ida <=180 min | Volta <=180 min |
|---|---:|---:|---:|---:|
| Benfeld | 3 | 0 | 3 | 0 |
| Brumath | 8 | 0 | 3 | 0 |
| Barr | 13 | 1 | 2 | 0 |
| Rouffach | 10 | 7 | 0 | 0 |
| Châtenois | 0 | 0 | 0 | 0 |
| Total | 34 | 8 | 8 | 0 |

Critério adicional da triagem de cadeia: somente ferroviário, todos os serviços programados e não cancelados, continuidade pelo stopId do Transitous, intervalo entre serviços >=20 minutos, chegada no mesmo dia. 42 cadeias passaram a triagem, não a admissão REC06. O recorte de fontes retidas não cobre todos os serviços de retorno; faltam especialmente os TER de Benfeld/Brumath listados no manifesto. Não interpretar ausência como inexistência do serviço. Châtenois demanda validação multimodal separada. Os dados Transitous de três datas continuam úteis como evidência preliminar.

Script de replay versionado; o cálculo local foi executado, CI e replay no repositório ainda pendentes. Arquivos brutos de Transitous não incluídos no repo. Nenhuma consulta externa adicional, nenhuma admissão, nenhuma mudança de produção. Próximo passo: extrair os TER de retorno faltantes das fontes originais e conferir as regras de transferência, antes de solicitar novos lotes regionais.
