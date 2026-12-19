# FIN21 — Lote 05: sazonalidade efetiva de 2027 e novos filtros de oferta

Reconsulta: 19/12/2026. Escopo: casal, 30–50 noites flexíveis entre outubro e dezembro de 2027, unidade privativa, quarto independente, cozinha/banheiro, internet e condições de trabalho remoto. Nenhuma reserva, disponibilidade, proposta privada ou contato.

## 1. Evidência inédita ou reconferida no tarifário canônico

| Unidade | Banda publicada (entrada a saída exclusiva) | Semanal / diária | Condições publicadas |
|---|---|---:|---|
| [Sélestat PAP 208002658](https://www.papvacances.fr/annonce/location-gite-selestat-67600-r208002658) L65–84 | 28/08–28/11/2027 | €440 / €125 | mínimo 3 noites |
| mesma unidade | 28/11/2027–02/01/2028 | €490 / €150 | mínimo 2 noites |
| [Colmar PAP 208701124](https://www.papvacances.fr/annonce/location-gite-colmar-68000-r208701124) L65–80, 88–124 | 25/09–20/11/2027 | €490 / €80 | mínimo 3 noites |
| mesma unidade | 20/11/2027–02/01/2028 | €1.100 / €200 | mínimo 3 noites |
| [Rouffach PAP 208900829](https://www.papvacances.fr/annonce/location-maison-rouffach-68250-r208900829) L20–32, 93–145 | 25/09–20/11/2027 | €525 / €75 | mínimo 3 noites |
| mesma unidade | 20/11/2027–02/01/2028 | €590 / €90 | mínimo não publicado na ficha |

- Sélestat 90 m², três quartos; limpeza €45, tributo €1,10/adulto/noite, caução €100. Aquecimento e descontos no texto antigo de 2023 não transferidos a 2027.
- Colmar dois quartos, entrada independente; limpeza/roupas incluídas e tributo €1,85/adulto/noite. Caução, aquecimento, serviço e ocupação contínua pendentes. Não confundir valor de outra unidade do mesmo operador.
- Rouffach 65 m², um quarto, casal aceito, cozinha, banheiro, lavadora, Wi-Fi anunciado, estação 20 minutos a pé conforme anúncio. Limpeza, enxoval e tributo incluídos no tarifário: **zero adicional** desses componentes, não isenção de imposto. Caução, consumo, serviços, dois postos e continuidade a confirmar. Não presumir que a tarifa baixa do lote 03 (outro operador com conflito) seja equivalente a este imóvel.

Variação publicada de **uma mesma unidade** em semanas (não variação média de mercado): Sélestat +11,4%; Colmar +124,5%; Rouffach +12,4%. Não generalizar para contratos mensais nem outras cidades.

### Alteração de dados

Em `data/housing_seasonal_tariffs_2027.json` (blob inicial `0536161950864df97cebf90dc1c35536f20d6343`, commit `32e2c70f13f009b1a3f3f315c6d79f46263771e9`), acrescentadas as duas bandas festivas de Sélestat/Colmar e uma nova referência de Rouffach de out–nov. Contagem canônica **3 → 4** referências sazonais (uma nova identidade documental). Atualizados os checked_at dos registros reconferidos; não substituir outras bandas ou outros dados.
- O consumidor atual `load_seasonal_housing_tariffs` requer início e fim em 2027 e mínimo inteiro positivo. Preservado esse contrato: as duas bandas festivas integradas terminam em 31/12/2027 (saída exclusiva), mesmo que a fonte publique até 02/01/2028. Portanto a noite de 31/12 e extensão a janeiro não são estimadas pelo consumidor. A banda festiva de Rouffach fica apenas documentada acima, pois o mínimo não foi publicado; não inventar valor para fazê-la passar. É uma limitação explícita de cobertura, não indisponibilidade.
- Nenhuma cotação/adotável nova. A evidência pode alterar referências automáticas **de planejamento** em janelas compatíveis segundo FIN F2, inclusive se não existir grupo mensal homogêneo, mas não é decisão de adoção nem edição do orçamento salvo/TripPlan. Revisar impacto na projeção e diffs antes do merge.

### Sensibilidades do mesmo imóvel

Hipótese somente de planejamento: semanas completas + diárias remanescentes na mesma banda, um casal, limpeza uma vez, tributo por todas as noites salvo inclusão. Não atravessar bandas, não aplicar descontos não publicados. Arredondar na apresentação; valores abaixo são despesas parciais conhecidas, exclusões não zeradas.

| Imóvel / banda | 30 noites | 40 noites | 50 noites |
|---|---:|---:|---:|
| Sélestat out–nov | €2.121 | €2.958 | €3.360 |
| Sélestat festiva | €2.371 | — | — |
| Colmar out–nov | €2.231 | €2.998 | €3.695 |
| Colmar festiva | €4.911 | €6.648 | — |
| Rouffach out–nov | €2.250 | €3.000 | €3.750 |
| Rouffach festiva (somente cenário documental, mínimo não informado) | €2.540 | €3.400 | — |

Traço = a duração não cabe inteiramente na banda, não ausência de imóvel. Rouffach festiva não está no catálogo de cálculo. Os resultados de 30/40/50 demonstram por que não usar multiplicação cega de mensalidade: para um tarifário, dias restantes podem encarecer a equivalência. Sem confirmação de serviço, aquecimento ou limite de cobrança. Estes três imóveis são referências turísticas de substituição acima da meta, não faixa econômica da cidade.

## 2. Prospecção complementar e falsos positivos

| Base | Fonte / valor | Disposição |
|---|---|---|
| Colmar | [PAP 209010808](https://www.papvacances.fr/annonce/location-gite-colmar-r209010808) L18–61: 1 quarto, casal, Wi-Fi, lavadora, €420/semana out–nov 2026 e €720 período festivo 2026, tarifa de janeiro 2027 apenas | mesmo operador da PAP 208701124, unidade diferente (identificadores de télédéclaration distintos); não tratar como 2º operador nem aplicar tarifa 2026 ao fim de 2027 |
| Colmar | [MorningCroissant 48148](https://www.morningcroissant.fr/appartement/appartement-tout-equipe-parking-48148) L35–54, 109–167: €1.050/mês, 2 quartos, contas incluídas e lavadora | descrição restringe bail mobilité a jan/fev 2027, 1–2 meses, apesar de widget 1–3; não elegível na janela pedida; não usar como piso |
| Metz | [Triplex Wizi/SeLoger](https://www.seloger.com/annonce/location/grand-est/moselle-57/metz-57000/257GQZ9I46DV) L211–214, 275–285: headline €950/mês, descrição €795 em contrato longo e período curto sob consulta, gás/luz/água à parte; caução €350, 30 m², 1 quarto, fibra e lavadora | ocupação ideal de uma pessoa, preço curto indefinido, não incluir em grupo casal; aliases Logic-Immo e Locamoi |
| Haguenau | [MC 23261](https://www.morningcroissant.fr/appartement/mignon-t1-tout-equipe-centre-ville-23261) L34–54, 73–134: €1.260/mês, caução €900, contas anunciadas incluídas com consumo excessivo retido; 28 m² | mínimo 3 meses e capacidade estruturada 1 (descrição 1–2), incompatível 30–50 noites; aliases Idealista/AVendreALouer |
| Belfort | [HousingAnywhere 1410984](https://housinganywhere.com/fr/room/ut1410984/fr/Belfort/rue-de-prague) L39–59, 79–80: €630/mês, água/aquecimento incluídos, sem Wi-Fi e sem cama, comprovantes específicos | não mobiliado adequadamente, excluir; catálogo genérico também inclui Sochaux/Offemont, não atribuir a Belfort |
| Saint-Louis | [SkylineStudio LBC 3328719245](https://www.leboncoin.fr/ad/locations/3328719245): resultado indexado agora exibe €1.400, ficha não acessível | não promover ao grupo mensal, periodicidade/encargos/casal/validade não confirmados na página; alias já no lote 04 |
| Mulhouse | [INNOV-HOME 1311](https://www.innov-home.fr/location-appartement-meuble-mulhouse-1311) L25–37, 58–98; [1310](https://ppd.innov-home.fr/location--meuble--1310) L11–19, 43–58 | 1 quarto e mesa/bureau anunciam potencial de trabalho; descrições semelhantes, possível alias; 1311 sem preço, 1310 vários valores semanais sem associação legível à ocupação; não atribuir preço casal ou duplicar imóvel; mesma ressalva domingo–sexta e perfil profissional |
| Barr | [Misele / Chez Mamema](https://www.paysdebarr.fr/visiter/fr/sejourner/gites-et-meubles?id=213012339) L50–95: 1 quarto, 2 hóspedes, Wi-Fi, lavanderia comum, €50–150/noite | unidade pode comunicar com Katzele (mesmo operador); sem mapa de estação ou longa duração, não multiplicar por 30 |
| Saverne | [Meet & Stay, L’Atelier de l’Émeraude](https://meetandstay.com/fr/latelier-de-lemeraude) e [Monwaï](https://meetandstay.com/fr/monwai) | novas pistas de operador já pesquisado, sem tarifa longa recuperada; não extrapolar valor de vitrine |
| Sélestat/Benfeld | buscas por tarifas válidas 2027 devolvem também Orschwiller, Hilsenheim, Mussig e outros municípios, e identidades Benfeld já conhecidas | sem nova amostra monetária compatível; não deslocar município para melhorar cobertura |

## 3. Verificação direcionada e limites

Executadas via Python as funções reais `load_seasonal_housing_tariffs` e `seasonal_housing_context` extraídas do produtor vigente, com módulo real `evidence_validation`, JSON revisado em diretório temporário e conversão BRL substituída por stub (FX não testado). Loader aceitou 4 registros; 8 asserções de cenários passaram: Colmar/out €2.231 e festivo €4.911; cruzamento de bandas bloqueado; Sélestat/out €2.121 e festivo €2.371; Rouffach/out €2.250 com tributo/limpeza incrementais zero e caução desconhecida; Rouffach/festivo e extensão janeiro rejeitadas; todos preservam confirmed_total_eur=null, availability_confirmed=false, adoptable=false. Não equivale a suíte integral ou execução da aplicação. Nenhum código de produtor alterado.

Próximo: revisão de impacto no produtor/nomes de testes, ampliar amostras mensais comparáveis (principalmente Belfort, Saint-Louis e cidades centrais menores), consolidar lacunas G2P em matriz e distinguir estresse festivo dos contratos mensais. Sem autorização de contato, propostas comerciais permanecem pendentes.
