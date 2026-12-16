# BASE04E — divergências de relógio SNCF/Fluo
A coleta complementar (run 49823055602, artifact 17011747426) passou nos três testes, baixou uma publicação Fluo diferente (SHA256 5e645d9f3ffdca7fd68020a1676771c0087d10f35e04a1d6053a4adf53779a42), e devolveu 0/33 correspondências exatas. Não é evidência de ausência dos serviços.

Investigação dos dois extratos retidos mostrou que as 33 chaves têm serviço ativo único com mesma linha, UIC/parent, número comercial, data, partida e sequência. Em todos os casos, o relógio de chegada da Fluo é igual ao de partida na estação de destino da SNCF, e a Fluo usa o mesmo relógio para chegada/partida nesse ponto. Diferenças de 1 a 8 min (1:15, 2:1, 3:1, 4:3, 5:6, 6:2, 7:1, 8:4). Não generalizar a regra para outros serviços ou interpretar o horário Fluo como chegada física garantida. Manter os dois originais, sem tolerância genérica. Script de reconciliação e testes novos; replay CI pendente.

Triagem local adicional das opções Transitous de até 180 minutos, nas três bases prioritárias: usando chegada posterior da Fluo nos serviços reconciliados, reduzindo intervalos de conexão e acrescentando diferença no fim da viagem, permanecem 36 cadeias preliminares, com >=20 min entre serviços e <=180 min por sentido. Permanência máxima por dia (minutos):

| Base | Sábado | Domingo | Terça |
|---|---:|---:|---:|
| Benfeld | 674 | 275 | 521 |
| Brumath | 286 | 362 | 494 |
| Barr | 492 | — | — |

Esse cálculo é uma triagem local, não admissão. Ainda falta validar identidade também nas pernas anteriormente exatas, regras de transferência específicas, integridade dos caminhos e incluir o registro em um validador REC06 isolado. Sem confirmação independente, disponibilidade em 2027 ou alteração na recomendação. Nenhuma consulta nova ao Transitous.
