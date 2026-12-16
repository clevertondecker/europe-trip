# BASE04E — Transitous: piloto Paris (19/12/2026)

Dez respostas JSON enviadas pelo mantenedor, todas lidas integralmente; 50 itinerários. Consulta pontual v6, sem chamadas externas adicionais pelo agente. MinTransferTime solicitado 20, janelas 06h/15h locais, coordenadas de estação ou parada. O campo requestParameters veio vazio: parâmetros documentados conforme comando executado, não ecoados pela API. Durações abaixo incluem acesso/saída e transferências; não são mínimos publicados. Os serviços são programados, sem garantia operacional. Fonte SNCF NeTEx de 14/12/2026 e, para algumas pernas, Fluo/IDFM etc.; não constitui corroborador independente do operador.

| Base | Melhor ida min | Melhor volta min | Maior permanência amostrada com ambos <=180 e >=240 min | Resultado nesta amostra |
|---|---:|---:|---:|---|
| Benfeld | 163 | 164 | 674 | sim |
| Brumath | 168 | 149 | 286 | sim |
| Barr | 175 | 172 | 492 | sim |
| Rouffach | 192 | 185 | — | não demonstrado |
| Châtenois | 214 | 197 | — | não demonstrado |

Os dois melhores tempos por direção podem ser de horários incompatíveis entre si; permanência calculada separadamente, usando chegada/partida na coordenada-alvo. Retornos que atravessam a madrugada não contam. Châtenois tem ônibus explícito (510, TER rodoviário 44260), não trem direto; distinguir Ancienne gare e Châtenois Gare. Três opções de volta chegam no dia seguinte e algumas usam transporte sob demanda. Rouffach tem melhor retorno estação a estação de 181 min, não arredondar para 180. Nenhuma base excluída por este único sábado. Próximos testes úteis: domingo e dia útil em lotes pequenos, começando por Rouffach e Châtenois; alinhar uso intensivo com Transitous antes de expansão. A coleta do piloto não muda REC06, REC10, orçamento ou adoção.

O manifesto compacto contém as 50 linhas, índices originais, números comerciais e SHA256 dos 10 arquivos. Não contém os JSONs brutos nem todas as pernas; não é suficiente sozinho para admissão produtiva. Recuperar os originais antes de validar serviço, identidade e transferência. Nenhuma nova admissão. 
