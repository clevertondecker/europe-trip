# FIN08 — Lote 1: moradia focal, Colmar e Sélestat

Consulta 12/12/2026; base de código 588e9f0. Shortlist aprovada: Sélestat, Colmar, Strasbourg, Mulhouse e Metz; casal, apartamento inteiro privativo, quarto separado, cozinha e trabalho remoto simultâneo. Primeira etapa foca as duas cidades com maior lacuna. Premissa de pesquisa (não leitura/alteração do plano privado): partida 09/09/2027, 15 dias Itália + 50 dias temporada. A convenção atual de housing_window usa chegada 24/09 e saída 12/11/2027, 49 noites (50 dias inclusive). Se 50 noites forem pretendidas, rever janela. Preservada janela histórica de 59 noites do catálogo DATA26A, que não é cotação desta estadia.

## Evidências rechecadas — cinco unidades em Sélestat, três em Colmar

| Cidade / unidade | Preço publicado | Condições / barreiras | Decisão |
|---|---:|---|---|
| Sélestat PAP G62/1682, 49 m² | €790/mês; caução €1300 | Um quarto, cozinha, fibra declarada; duração mínima/máxima e contas não demonstradas | Manter registro mensal preliminar; não usar como aluguel temporário |
| Sélestat Momo | desde €380/semana baixa temporada | Um quarto, cozinha, Wi-Fi anunciado; limpeza extra, prazo contínuo e tarifa incertos | Reusar candidato existente |
| Sélestat Capucins | €525–630/semana por temporada | Um quarto, cozinha, Wi-Fi Orange, imposto turístico incluído; limpeza extra possível | Reusar candidato existente |
| Sélestat Nenette | desde €490/semana baixa temporada | Dois quartos, 70 m², Wi-Fi e rede anunciados, 500 m da estação; limpeza extra, exclusividade integral e prazo a confirmar | Novo candidato preliminar |
| Sélestat Hérisson | €360/semana baixa; €360–420 alta | 32 m², um quarto, kitchenette, 700 m da estação, imposto turístico extra; internet não indicada | Novo candidato preliminar, não adequado confirmado |
| Colmar Alsace Chic 45779 | €1080/mês (950+130); REC06 €1180/mês curta duração | 54 m², um quarto, 2 pessoas, cozinha, uma mesa anunciada; água/internet incluídas; energia/aquecimento fora, limpeza €150, caução €1900, min. 1 mês | Manter precedência REC06/FIN02; não reduzir tarifa pelo cabeçalho |
| Colmar 21368 | €900/mês (790+110), limpeza €50, caução €790 | 46 m², quarto, cozinha, 2 pessoas, 1–12 meses, água/energia/aquecimento; fotos de unidade-tipo; internet sem inclusão explícita | Manter unit_identity_inferred; não qualificar |
| Colmar 45245 | €800/mês, limpeza €60 | 30 m², 1–10 meses; ficha indica uma peça mas campo quartos=1; texto descreve cama na área de estar | Manter layout_ambiguous; não assumir quarto independente |

Nenhuma comprovação de 2 postos de trabalho simultâneos, internet medida, exclusividade integral de todos os gîtes, tarifa total ou disponibilidade na janela. Não transformar fonte indexada em verificação do proprietário. Não contatar proprietários, não reservar, não adotar hipóteses.

Fontes de 12/12 (páginas individuais; indexação variável; localizadores suficientes para nova consulta):
- https://www.pap.fr/annonces/appartement-selestat-67600-r466201682 — referência G62/1682, linhas 19–35 e 49–58; prazo omitido; anúncios SeLoger/LeBonCoin equivalentes não contados.
- https://www.routedesvins.alsace/sit/222004744-gite-du-patissier-momo/ — ficha existente, preço inicial semanal.
- https://www.selestat-haut-koenigsbourg.com/fiche-sit/gite-des-capucins-selestat-222004488/ — linhas 134–143, 164–188.
- https://www.routedesvins.alsace/sit/222004750-gite-du-patissier-nenette/ — linhas 94–118, 121–137.
- https://www.selestat-haut-koenigsbourg.com/fiche-sit/location-de-vacances-le-petit-gite-du-herisson-selestat-222007821/ — linhas 101–150, 153–172.
- https://www.morningcroissant.fr/appartement/alsace-chic-colmar-45779 — linhas 34–60, 61–151; tarifa de curta duração retida do REC06, sem revalidar regra contratual hoje.
- https://www.morningcroissant.fr/appartement/appartement-tout-equipe-a-louer-21368 — linhas 38–48, 49–136, 337–341.
- https://www.morningcroissant.fr/appartement/loft-grenier-a-fruits-colmar-gare-45245 — linhas 30–47, 48–139.

## Sensibilidade: não é orçamento adotável

Aritmética apenas para evidenciar o risco de misturar aluguel residencial, aluguel mensal temporário e gîte. Para 49 noites, 7 semanas ou 49/30 meses de hipótese proporcional. Nenhuma confirmação de que as tarifas se repetem durante a janela ou desconto mensal; não afirmar faixa de mercado.

| Referência | Aritmética publicada/hipotética, sem adicionais desconhecidos |
|---|---:|
| Colmar Alsace Chic, tarifa histórica curta | €1180 × 49/30 + €150 limpeza = €2077,33; energia, aquecimento e taxas extras pendentes; €1900 caução separada |
| Sélestat Momo | €380 × 7 = €2660, mínimo de baixa temporada extrapolado |
| Sélestat Nenette | €490 × 7 = €3430, mínimo de baixa temporada extrapolado |
| Sélestat Capucins | €525–630 × 7 = €3675–4410, cenários de tarifas semanais |
| Sélestat Hérisson | €360–420 × 7 = €2520–2940, cenários; imposto turístico extra |

Não concluir que Sélestat é mais cara: falta oferta mensal efetivamente compatível. Não usar PAP €790 como piso de estadia curta, nem contar candidatos semanais como amostras mensais qualificadas. Caução reembolsável é necessidade de caixa, não despesa líquida. Não incluir total em REC08/FIN07 até condições verificáveis.

## Rotina e outras finalistas: reuso, não nova coleta

REC06 contém ELSA €28 por 31 dias consecutivos (25–65, consulta 10/12), que não é mês civil. Duas recargas por adulto, se ambos elegíveis e compra permitida: hipótese €112 por casal. Trace Colmar €34/mês civil (26–65, consulta 28/11), setembro/outubro/novembro: €204 por casal se elegíveis. Não promover hipóteses a cotação 2027; confirmar idade/visitantes, alternativas por bilhete e uso real. Diferença teórica €92 não decide a base. Sélestat segue sem transporte urbano quantificado na apresentação padrão; precisa validar semântica/eligibilidade do produto antes de eventual alteração pontual.

#446 (59 noites) tinha 9 amostras Strasbourg (€805–1800), 4 Mulhouse (€620–1500), 2 Metz (€990–1700), 1 Colmar (€1180), 0 Sélestat. Essas faixas incluem estúdios e não comprovam quarto separado, trabalho simultâneo, janela de 49 noites ou preço integral. Triagem de registros brutos existentes:
- Strasbourg: 15603 (€805) e 37530 (€870) são estúdios, fora do requisito de quarto separado; 19210 (€999), 41303 (€1190), 44711 (€1800, dois quartos) são candidatos a revalidar. Não formar faixa nova sem confirmar condições.
- Mulhouse: 41511 (€620, dois quartos; energia/aquecimento fora, internet incerta), 45041 (€1240, um quarto; eletricidade incerta no registro mensal), 37559 (€1500, dois quartos) merecem revisão. Studapart 159328 anunciava entrada 01/10/2027, posterior a 24/09; não aceitar como adequada sem reconciliação.
- Metz: 38959 (€990, um quarto, contas/internet declaradas), 36362 (€1700, estúdio, fora), 43476 (€920, layout ambíguo), Lodgis LPA331715540 (dois quartos, €830/860 conflitantes, taxas dependem do contrato). Não admitir alternativa ambígua.
- Custos de supermercado/jantar comuns da auditoria não demonstram equivalência de custo de vida. Cesta privada de passeios não inspecionada; não imputar custos desconhecidos.

## Alteração e gate

Dois candidatos preliminares no contrato DATA26A, sem novo schema/código, nenhuma cotação, nenhuma mudança em monthly_offers nem em tarifas/planos. Revalidação focada de outras três bases e investigação de opções realmente mensais de Sélestat (sem insistência em aluguel residencial) permanecem. Não há ainda evidência suficiente para comparação financeira integral. CI e review antes de merge.