# FIN21 — Lote 08: reconciliação de fontes em bases pequenas

Consulta documental: 19/12/2026. PR #506. Recorte de planejamento: casal, 30–50 noites contínuas entre outubro e dezembro de 2027, meta EUR 1.000/30 noites, referência superior EUR 1.400/30 noites. Não é cotação, disponibilidade, confirmação de internet ou adoção financeira.

## Registros incorporados

| Base | Unidade/fonte | Evidência publicada | Lacunas |
|---|---|---|---|
| Sélestat | [Foncia/SeLoger, 268P34X8AYEQ](https://www.seloger.com/annonce/location/grand-est/bas-rhin-67/selestat-67600/268P34X8AYEQ), L170–176, 210–240, 278–316 | T2 45,51 m², EUR745/mês incluindo EUR55 de encargos, honorários EUR505,16 (vistoria EUR137,90 já incluída), caução EUR690, aquecimento individual elétrico. | Residencial, data publicada de 2026, prazo/ocupação casal, utilidades, internet e dois postos não demonstrados. |
| Benfeld | [Gîtes de France regional, H67G013604](https://www.gites-67.alsace/fr/location/locations-gites-benfeld-l-alcove-des-p-tits-coeurs-h67g013604), L12–33, 35–118 | Anexo independente 47 m², quarto duplo, cozinha/banheiro, lavadora, internet anunciada; limpeza e enxoval incluídos, toalhas EUR12/pessoa, aquecimento extra. | Sem preço base ou vigência 2027; não transferir tarifário de outros canais. |
| Brumath | [Gîtes de France, H67G013551](https://www.gites-de-france.com/fr/grand-est/bas-rhin/bohnappart-h67g013551?adults=2&children=0&infants=0&page=1), L82–173 | Casa inteira 65 m², dois quartos, Wi-Fi, aquecimento central e enxoval incluídos; lavadora comum, limpeza final EUR40 como opção; gare 1 km segundo anúncio. | Descritivo 2026 pode mudar em 2027; tarifa e permanência contínua desconhecidas. |

Os dois gîtes já eram pistas do lote 04; novas fichas documentais, não duas descobertas inéditas. A identidade do Alcôve é corroborada pela referência regional e anfitriã; divergência de área (47 m² na ficha regional versus 54 m² em outra fonte) e de encargos impede combinar tarifas dos canais. O [espelho LocService](https://www.locservice.fr/bas-rhin-67/location-appartement-selestat/p-cf-109180861406) repete texto, preço e área arredondada de Foncia, não é amostra independente. SeLoger não integra a enumeração do modelo mensal: não ampliar o contrato neste lote nem promover ao grupo comparável.

Exemplo de efeito dos honorários, **não projeção contratual**: se fosse possível celebrar um mês pelo preço publicado, EUR745 + EUR505,16 = EUR1.250,16 de custo conhecido, antes de utilidades não demonstradas. A caução reembolsável EUR690 é fluxo de caixa separado (EUR1.940,16 conhecidos incluindo caução). Não inferir proporcionalidade, continuidade ou preço de 2027 com essa conta.

## Triagem sem promoção

- Saverne: [operador Location Saverne](https://www.location-saverne.com/) L137 descreve os próprios apartamentos alugados também como coworking em base diária/semanal. Não comprova escritório separado, dois postos ou preço incluído. Complemento à ficha César, não nova unidade.
- Saverne: [La Licorne MEUBLE0321](https://www.immo-la-licorne.fr/locationsetgestionsimmobilieres/locations/meuble-saverne-centre) anuncia estúdio 23 m² com números conflitantes entre cabeçalho/ficha (EUR430 + 50) e descrição (EUR400 + 30), disponibilidade de 2026. Não demonstrou dormitório separado nem prazo, excluir do catálogo novo.
- Sélestat: [Gîte des Humanistes](https://mobile.chezvotrehote.fr/mobile/region/fiche/annonce-location-gite-bas-rhin-selestat,4064.html) apresenta valores semanais inconsistentes entre cabeçalho e tabela, data de vigência ausente, internet não comprovada. Não usar para estabelecer limite inferior.
- Brumath: [L'Escalier](https://www.lescalier-brumath.com/pt-BR/chambres-et-tarifs) lista suítes com kitchenette e espaços comuns. Sem tarifa pública sem datas ou isolamento suficiente do dormitório e estrutura remota. Não promover.
- Nenhuma fonte consultada comprova uma nova faixa integral de outono, aptidão remota simultânea ou disponibilidade comercial para o casal.

## Validação e estado

- Catálogo documental: 145 → 148; um registro anterior enriquecido. 81 referências mensais e todas as demais seções JSON preservadas.
- Executado localmente o _validate_candidates real do modelo com o módulo evidence_validation real e chaves de bases derivadas dos registros (validação isolada, não suíte integral): 148 aceitos. Comparação estrutural confirmou demais seções inalteradas. CI integral pendente.
- Nenhum campo de confirmação preenchido, nenhum contato enviado, nenhuma reserva/preço adotado.
- Próximo: mudar o foco de quantidade de pistas para fechamento de faixas por base, priorizando operadores que publiquem média duração e encargos; investigar lacunas de dezembro e manter G2P, G2C e G3 separados.
