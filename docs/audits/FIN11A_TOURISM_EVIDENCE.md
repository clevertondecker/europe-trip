# FIN11A — Auditoria de despesas turísticas

## Etapa A — inventário e baseline observado (13/12/2026)

Base de trabalho main 74968a4, sincronizada em 2dd0598. Reutilizar a auditoria FIN11C e sua CI bem-sucedida 49141486468 (job 151167350459, 15 registros FIN11C_REPLAY), não reexecutar pesquisa de moradia. Cenários sintéticos, casal, 15 dias Itália, EUR6,30 / CHF7,10; sem leitura ou alteração de roteiro privado. A CI de sincronização 49143212158 passou; não constitui validação de uma nova implementação.

Catálogos efetivamente inspecionados: DATA26B1 (45 referências originais, 5 retornos, 27 adicionais, 6 tarifas direcionais publicadas, 14 produtos regionais); rail_fare_observations_2027 (0 cotações integrais, 8 amostras de horário); outing_cost_evidence_2027 (12 referências complementares de planejamento); attractions_2027. Contagens são registros, não tarifas elegíveis. O produtor filtra escopo, moeda, identidade, datas, escolha, direção e condições.

### Denominador fixo: cesta comum FIN11C, 65 dias/30 férias
Cada base: três destinos, dois sentidos por destino, sem grupo, mesmo ingresso Basel Münster selecionado. Fonte: logs do HEAD 59280f8. P = parcela conhecida; D = ausente/incompatível para a ocorrência, não zero. Valores BRL para casal por trecho; P não significa cotação para 2027.
| Base | Basel ida | Basel retorno | Interlaken ida | Interlaken retorno | Obernai ida | Obernai retorno |
|---|---:|---:|---:|---:|---:|---:|
| Sélestat | D | D | D | D | D | D |
| Colmar | P 226,80 | P 226,80 | D | D | D | D |
| Metz | D | D | D | D | D | D |
| Strasbourg | D (alternativas incompatíveis) | P 340,20 | D | D | P 50,40 | P 50,40 |
| Mulhouse | P 50,40 | P 50,40 | D | D | D | D |

7/30 ocorrências precificadas (23,3%); 23 pendentes. Admissão Basel Münster: cinco ocorrências gratuitas documentadas, separadas do denominador de transporte. Última milha, alimentação diferencial, atividades não escolhidas e hospedagem eventual não são automaticamente cobertas. Nenhum ranking de custo de bases a partir dessa cesta parcial.

### Grupo Alpes FIN11C
Colmar, base temporária Interlaken, 09–11/10/2027, duas noites, Lauterbrunnen e Wengen. Quatro de seis trechos precificados (A: tabela publicada na janela, ainda sem disponibilidade): Interlaken Ost ↔ Lauterbrunnen CHF16,40/casal por sentido; Interlaken Ost ↔ Wengen CHF31,20/casal por sentido, via Lauterbrunnen. CHF95,20 = BRL675,92. Hotel Bernerhof faixa CHF180–240/quarto/noite em outubro, sem ano explícito (C), ponto médio CHF210 × 2 = BRL2982,00. Total parcial do grupo BRL3657,92. Colmar ↔ Interlaken D nos dois sentidos. Basel fora do grupo BRL453,60, total conhecido dos passeios BRL4111,52; Colmar ↔ Obernai D. Não somar novamente os trechos via Lauterbrunnen nem o hotel. Os replays de 45/50/55/60/65 dias, 20/30 férias, estão em FIN11C_INTEGRATED_FINANCIAL_AUDIT.md; usar os valores observados como baseline, não os antigos FIN10B.

### Prioridades editoriais
| Lacuna | Evidência existente/limite | Decisão |
|---|---|---|
| Colmar/Sélestat ↔ Interlaken | Sem preço direcional selecionado | Prioridade máxima; testar tarifa integral sem desconto |
| Basel ↔ Interlaken | Horário nominal SBB; não prova preço | Procurar amostra explícita; não somar a um percurso que já o inclui |
| Colmar/Sélestat ↔ Obernai | Strasbourg ↔ Obernai não transferível | Consultar fonte direta |
| Freiburg | Dual 1 via Mulhouse/Mülheim, EUR14,80/pessoa/dia, escopo regional; Duo+ local EUR11,30/grupo/dia 2027 | Não usar como preço integral de outras bases; investigar itinerário específico |
| Metz ↔ Luxembourg | Ticket Lorraine Luxembourg, sem valor por par; gratuidade doméstica separada | Investigar preço internacional, sem presumir zero |
| Vianden | Castelo EUR13/adulto, EUR1 tributo incluído; transporte doméstico gratuito; teleférico EUR9,50 adulto ida/volta | Preservar preços; transporte internacional e última milha pendentes |
| Alsácia | Haut-Koenigsbourg EUR12/adulto; L500 EUR3/pessoa/trecho com calendário anterior; Riquewihr Fluo EUR4/pessoa/4h | Não duplicar produtos; validade da linha e quantidade pendentes |
| Harder Kulm | CHF46/40 por adulto, funicular ida/volta opcional em temporadas de 2027 | Não confundir mirante com escolha de funicular; preservar condicional |
| Freiburg Münster | Visita genérica sem preço; torre EUR5/adulto, coro EUR2/adulto (opções diferentes) | Não inferir visita às áreas pagas nem gratuidade sem fonte específica |

## Etapa B — pesquisa focal inicial

### SBB Colmar ↔ Interlaken Ost, amostra em janeiro de 2027 (B contextual)
Consulta interativa pública SBB em 13/12/2026, sessão f3c73cb3-20fe-413a-a6e5-8297fd51dc73. Um adulto, 2ª classe, sem cartão de desconto; fluxo visitante com dados fictícios de exemplo exigidos pelo formulário, sem login, reserva, contato ou pagamento. Não armazenar identificadores do formulário. Não há arquivo bruto/captura imutável anexado; registro do resultado da sessão, sujeito a revisão de fonte antes da promoção. A amostra é fora da janela setembro–novembro e não confirma preço, operação ou disponibilidade futura.

Ida: [SBB 16/01/2027](https://www.sbb.ch/en?stops=Colmar_I8718201~Interlaken+Ost_I8507492&day=2027-01-16&time=08_00&moment=dep&reduction=none); TER 96209 Colmar 08:23 → Basel SBB 09:08; IC61 965 09:45 → Interlaken Ost 11:59. Regular offer CHF79,00/adulto: Tarif Normal Colmar–Basel CHF17 + Regular offer International Basel–Interlaken CHF62; troca/reembolso possível. Saver Flex CHF61,70/adulto; Saver CHF54,20/adulto (17 + 37,20), sem troca/reembolso. Reserva de assento e seguro opcionais não escolhidos.

Retorno: [SBB consulta ida/retorno](https://www.sbb.ch/en/plan/international-return?stops=Interlaken+Ost_I8507492~Colmar_I8718201&day=2027-01-16&time=08_23&moment=dep&trip=0_0&retDay=2027-01-18&retTime=15_00&retMoment=dep); 18/01/2027 Interlaken Ost 15:29 via Spiez e Basel SBB, Colmar 18:34. Regular offer CHF79,00/adulto (62 + 17) observado no rótulo e linhas; Saver Flex CHF64,70; Saver CHF58,60 (41,60 + 17), sem troca/reembolso. Total combinado Saver CHF112,80/adulto efetivamente exibido. Não há total Regular combinado observado em uma única tela; a soma de duas referências individuais é uma derivação, não cotação. Aviso Tecknau–Olten registrado; não veta conectividade habitual fora da viagem, nem prova operação na data.

Dois produtos por sentido, não bilhete integrado nem garantia de proteção de conexão. Unidade observada um adulto; derivação aritmética para casal:
- Regular: CHF158 por sentido = BRL1121,80; dois sentidos CHF316 = BRL2243,60.
- Saver: CHF225,60/casal = BRL1601,76, condicionado à oferta observada; Flex soma CHF252,80/casal = BRL1794,88, mesma ressalva.
- Não combinar com Colmar–Basel separado para a mesma ocorrência; Basel como passeio independente em outro dia continua distinto.
- Somando **condicionalmente** ao grupo conhecido CHF515,20, o exemplo Regular elevaria o grupo a CHF831,20 = BRL5901,52, antes de ingressos/última milha ainda pendentes. Não é novo resultado do ledger. Diferença potencial de BRL2243,60 é material; nenhuma alteração de custo ou cobertura automática foi feita ainda.

### Outras verificações iniciais
- SNCF [Colmar → Obernai](https://www.sncf-connect.com/train/trajet/colmar/obernai) e [Obernai → Colmar](https://www.sncf-connect.com/train/trajet/obernai/colmar): páginas de rota/horário acessíveis sem preço numérico na leitura; não promover horário a tarifa. Sélestat/Obernai também disponível como rota, sem confirmação monetária neste lote.
- [SBB IC61 Basel–Interlaken](https://network.sbb.ch/en/station/BS/target/IO): confirma ligação nominal, não preço. Não usar comentários de fórum como tarifa.
- [Vianden oficial](https://castle-vianden.lu/gb/besuch/): EUR13/adulto, tributo municipal EUR1 incluído, audioguia EUR2 opcional; confirma registro existente de 2026, não nova observação para 2027.
- [Haut-Koenigsbourg visita livre](https://www.haut-koenigsbourg.fr/choisir-ma-visite/adultes/): EUR12/adulto de 12/12/2026 a 31/10/2027; visitas guiada/audioguia separadas. Confirma preço existente e melhora informação temporal para outubro, sem provar novembro. Não alterar o preço.
- [Freiburg turismo oficial](https://visit.freiburg.de/freiburger-muenster): EUR5 torre, EUR2 coro/capelas, não preço obrigatório da visita genérica. Não somar automaticamente.

### Limites e próxima integração
O contrato DATA26B1 de direções adicionais aceita observações de calendário desde em EUR/SNCF, e o contrato de tarifas publicadas é restrito ao lote Jungfrau; não rotular oferta Regular em CHF como preço desde ou tabela anual. rail_fare_observations exige escopo completo documentado para adoção, e não há cotação integral de dois viajantes/datas-alvo. Avaliar extensão pequena e estritamente qualificada no mesmo produtor de referências direcionais, sem novo motor ou catálogo; caso não suficiente, manter observação contextual. Testar representatividade por dia da semana, validade de preço, alternativas Saver/Regular, moeda e quantidade, ausência de dupla cobrança e preservação de adoções. FIN11A ainda em implementação; integração e replays posteriores, CI e review final pendentes. Não mergear automaticamente.

## Etapa C — integração inicial
Admitir somente oferta Regular observada sem desconto, em CHF, por adulto, dois produtos explicitamente reconciliados, em campo adicional do catálogo DATA26B1 existente. A referência é um total por sentido com dois produtos, não bilhete único; não adicionar seus segmentos ao ledger. Normalizar pelo produtor direcional LOG01D, preferir tabela publicada compatível, depois tarifa normal observada comparável por dia da semana, depois observações de calendário e históricas; adoções válidas continuam precedendo automáticas. Sem data da ocorrência, a nova oferta permanece contextual. Alternativas Saver/Flex não entram no cálculo. Para passeios independentes, a nova referência participa somente da projeção fundamentada; editores legados de adoção EUR não são ampliados neste PR (FIN12). Preservar a moeda original e o campo histórico known_eur do breakdown por compatibilidade, sempre acompanhado de currency. Não alterar REC08 histórico nem denominador original. Cotações integrais e condição de conexão continuam pendentes. Pesquisa adicional de SNCF Colmar/Obernai e TER Metz/Luxembourg em 13/12 não revelou preço específico no conteúdo público; RVF mantém produto Dual a partir de EUR14,80 e não comprova percurso fora de seu escopo. Encerrar essa tentativa sem repetir fonte. CI/replays finais ainda pendentes; números da seção anterior são baseline e impactos condicionais, não resultados executados.

### Revisão de apresentação
As referências em CHF para deslocamentos individuais também ficam visíveis no detalhamento direcional existente, com data, moeda, fonte, limitações e estado incluída/contextual. Não são inseridas no seletor de adoção histórico em EUR. Ocorrências compartilhadas continuam no detalhamento do grupo. Testes verificam a presença contextual sem data e a sinalização da parcela efetivamente incluída quando a data é compatível.
