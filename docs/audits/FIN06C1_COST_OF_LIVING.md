# FIN06C — roadmap e FIN06C1, rodada inicial

Base main 6301a372fa8678b959e571afd4d7fa8f12828407 (FIN06B2 mergeado). Autorização para implementar FIN06C1 em draft, não para merge nem para alterar hipóteses privadas. C2 e C3 não abertos. Pesquisa parcial em 08/12/2026. Nenhum acesso à planilha privada ou ao roteiro privado.

## Roadmap e reutilização

| Entrega | Escopo | Gate |
|---|---|---|
| C1 | Moradia, consumo e urbano, despesas recorrentes | Dados utilizáveis via REC08/DATA47E, FIN02 e FIN06B/B1, sem adoção automática |
| C2 | Tarifas direcionais e atrações, custos não cobertos | LOG01D/DATA26B1, reconciliação por destino, agrupamentos não presumidos |
| C3 | Itália, aéreo e demais despesas | FIN03B/ITA03, distribuição e escopo de passagens, sem extrapolação linear |
| D | Consolidação visual ampla | Fora da pesquisa; FIN06B2 já na main |

| Informação | Existe / utilizável | Limitação | Ação |
|---|---|---|---|
| Moradia | DATA26A/47/48, REC06, FIN02; 63 registros mensais no catálogo e zero cotações completas | disponibilidade, condições, taxas, dois postos | Reutilizar e reconferir apenas lacunas |
| Cesta | REC08 €137,06/semana casal, origem Drive histórico; quatro produtos de novembro em grocery_weekend | composição integral não consta no catálogo público; não local | Complementar amostras, construir cesta com quantidades antes de adoção |
| Refeições | Round2, DATA47E, cardápios Colmar, referências antigas Metz/Mulhouse/Strasbourg | agregados antigos não equivalem a refeição pesquisada; amostras distintas | Complementar cardápios comparáveis; não promover agregado sem revisão |
| Urbano | city_market e REC06 | Metz sem período civil no contrato anterior; Colmar já qualificado para hipótese | Atualizar Metz, reutilizar restantes |
| Coworking | Round2 | Horários, IVA e elegibilidade; não obrigatório | Contexto, não somar automaticamente |
| Logística | DATA51A/C3, UX136BC | comparações direcionais, não preços | Reutilizar; C2 só preços |
| Passeios | LOG01D, DATA26B1, FIN04A/06B | retornos e custos locais incompletos | C2 |
| Itália | ITA03, FIN03B | referências parciais, sem adoção automática | C3 |
| Aéreo/seguro | FIN06A, provisões históricas | escopos e condições faltantes | C3 |
| Persistência | FIN06B1, archive v2 | fontes e compatibilidade revalidadas | Manter |

Não encontrado PR DATA51D aberto na busca realizada; não equivale a inexistência de roadmap. DATA51A/C3 e UX136BC já cobrem auditoria, logística e comparação; não criar ranking nem repetir pesquisa de horários. Seleção inicial Metz, Strasbourg, Mulhouse e Colmar: as quatro constam das sete baselines completas DATA51A documentadas (não significa preços completos); contrastes C3 Metz–Paris e Mulhouse/Colmar–Interlaken justificam comparação, Strasbourg é referência regional. Sem excluir demais bases. Não consultar 34 bases.

## Inventário mensal existente (contagem de registros, não de imóveis elegíveis)

| Base | Registros mensais | Sem ressalvas documentais explícitas | Principais limitações |
|---|---:|---:|---|
| Metz | 3 | 2 | 43476 layout ambíguo |
| Strasbourg | 6 | 5 | 47405 elegibilidade do contrato incerta |
| Mulhouse | 3 | 2 | 44473 versões conflitantes |
| Colmar | 3 | 1 | 34077 identidade inferida, 45245 layout ambíguo |

A elegibilidade real é a do FIN02/DATA47E na janela escolhida, não essas contagens. Colmar 45779 mantém precedência REC06 €1180 com sobretaxa de curta duração, não €1080 do anúncio. Não duplicar a unidade. Sem alteração do preço ou promoção de registros incompatíveis.

Reconferida a página individual [Metz 38959](https://www.morningcroissant.fr/appartement/proche-gare-t2-45m2-parking-38959): €840 + €150 = €990/mês, €600 caução; inteiro mobiliado, 45m², casal, cozinha/banheiro/quarto separado, Wi-Fi e máquina de lavar anunciados; mínimo um mês, máximo ilimitado, pré-aviso um mês. Água, luz, aquecimento e internet anunciados incluídos. Fonte indexada há quatro dias no momento da consulta, não calendário de 2027. Atualizada identidade/reconferência do registro existente, sem mudar preço nem provar internet adequada. Taxas de plataforma/limpeza, forma de cobrança parcial, disponibilidade e dois postos permanecem pendentes. Dois meses inteiros seriam €1980 de aluguel anunciado, €600 caixa adicional, não total contratado. A referência permanece no adaptador FIN02/REC08 existente.

Avaliada [Mulhouse 43348](https://www.morningcroissant.fr/appartement/appartement-en-residence-43348): €1500/mês e €1500 caução, inteiro para dois, 51m², 1–12 meses, contas anunciadas incluídas, áreas comuns compartilhadas com residência e fotos de unidade-tipo. A página aberta traz snapshot antigo/inconsistente com resultado recente; adiar admissão até confirmar atualidade e identidade frente às demais residências. Não duplicar nem promover.

## Evidências novas

- [LE MET’](https://www.lemet.fr/quel-tarif-choisir/): Liberté Mensuel €45,90/adulto/mês civil, viagens ilimitadas; cadastro/cartão e preço futuro a confirmar. Atualizada referência existente de Metz e habilitada hipótese DATA47E de meses civis, sem mudar a despesa canônica. Dois meses civis: €183,60 para casal, três meses civis: €275,40, cartão à parte. Período real calculado pelo produtor existente. Colmar já tem €34/adulto/mês civil; [FAQ Trace](https://www.trace-colmar.fr/aide-et-contact/foire-aux-questions-faq/) reconfirma vigência civil. Strasbourg €56, Mulhouse €47 permanecem valores existentes a reconfirmar.
- Carrefour: [frango 1kg €8,29](https://www.carrefour.fr/p/filets-de-poulet-5413458017578), [banana 1kg €1,99](https://www.carrefour.fr/p/bananes-cavendish-vrac-3000000033272), [cenoura 1kg €1,19](https://www.carrefour.fr/p/carottes-3276554571540). Consulta 08/12/2026, preços de Drive/entrega variam por loja; sem desconto presumido. Três novas amostras no catálogo existente, quatro antigas preservadas com datas de novembro. Amostras não são cesta semanal nem substituem €137,06.
- Metz [Charlie's Corner](https://heintzimmobilierethotellerie.com/actualites/charlies-corner-a-metz-lance-trois-nouvelles-formules-dejeuner/), comunicado do grupo 15/09/2026: almoço Express €13,90 (prato, água, café), Plaisir €19,90 (entrada, prato, sobremesa; bebida não especificada); casal €27,80 ou €39,80, respectivamente. [La Réserve](https://www.lareserve-metz.com/): almoço prato + sobremesa/café gourmand €29/pessoa, jantar três tempos €49/pessoa; bebidas não confirmadas. Exemplos de escopos diferentes, não média local. Documentados para próxima rodada, não admitidos como agregado nem em catálogo de refeição de fim de semana sem confirmação de dias.
- Relato secundário [DNA, 31/08/2026](https://www.dna.fr/economie/2026/08/31/logement-nourriture-sorties-faire-des-economies-quand-on-est-etudiant-a-mulhouse-et-colmar): público estudante, preços com elegibilidade específica; não usar tarifa de estudante para casal. Contexto apenas.

## Impacto e limites

Nenhum ajuste para bater R$60/70 mil. Exemplo sintético com 59 noites, Metz: hipótese mensal de €990 com dois meses inteiros equivale a €1980; a R$6,30/€ dá R$12.474 de aluguel vs R$10.937 da provisão histórica (+R$1537), antes de taxas desconhecidas. Caução R$3780 fora de despesas. Não é comparação de total contratado, economia nem adoção. O FIN02 calcula quando o usuário escolher premissas. Urbano: a comparação agora tem preço documentado para as quatro bases, hipótese de mês civil e condição; não altera orçamento principal. Refeições e supermercado: não recalcular subtotal sem cesta/hábitos e consentimento.

Rodada inicial limitada à reconferência de 1 imóvel existente, triagem de 1 lead, 1 lacuna urbana, 3 itens de varejo, 2 restaurantes; não exaurir pesquisa. Restam cesta semanal com quantidades (e fontes de pão, outras proteínas/laticínios, café, higiene), cardápios dos quatro municípios, integração da escolha de referência alimentar sem forçar adoção, revalidação dirigida de moradias com poucas opções, telefonia/lavanderia/coworking e relatos de estadias prolongadas. Não ampliar C2/C3 antes de avaliar C1. Testes determinísticos adicionados; CI e navegador pendentes. Sem execução local nesta rodada.

Amostras de varejo agora acessíveis sob controle opcional em Minha comparação > Custos > Configurar alimentação e Orçamento > Simulações > Informar consumo. A tabela preserva fonte, embalagem, preço, data e condição; nenhum total de cesta é inferido. O teste AppTest da apresentação read-only verifica datas e ausência de ações de adoção. O valor de €137,06 permanece intocado.


## Rodada 2 — 08/12/2026

O catálogo existente passa de 7 para 16 exemplos de varejo e de 6 para 10 exemplos de refeições. As quatro observações de novembro mantêm a data original; as nove adições de dezembro têm data individual. Os links, embalagens e preços constam de `data/grocery_weekend_evidence_2026_11.json` e são reutilizados pela tabela read-only. Nenhuma localização de loja foi demonstrada. O conjunto mistura datas e não equivale a uma cotação simultânea.

### Cesta experimental de sete dias, duas pessoas

Hipótese explícita de consumo e não recomendação nutricional, não inferida da planilha privada nem de hábitos observados. Composição parcial de compras domésticas, sem refeições fora. Embalagens fracionadas representam consumo econômico; a compra inicial de embalagens inteiras é separada. Nenhuma extrapolação para 2027 ou adoção na UI.

| Produto / embalagem | Embalagens consumidas | Preço por embalagem EUR | Subtotal de consumo EUR |
|---|---:|---:|---:|
| Leite 1 L | 4 | 1,05 | 4,20 |
| Massa 500 g | 2 | 0,70 | 1,40 |
| Arroz 1 kg | 1 | 1,75 | 1,75 |
| Ovos 12 un | 2 | 2,99 | 5,98 |
| Frango 1 kg | 3 | 8,29 | 24,87 |
| Banana 1 kg | 2 | 1,99 | 3,98 |
| Cenoura 1 kg | 1 | 1,19 | 1,19 |
| Pão 500 g | 3 | 0,89 | 2,67 |
| Café 250 g | 1 | 2,55 | 2,55 |
| Iogurte 4 × 125 g | 3 | 0,65 | 1,95 |
| Lentilhas 500 g | 1 | 1,55 | 1,55 |
| Azeite 1 L | 0.25 | 6,69 | 1,67 |
| Maçã 1 kg | 2 | 2,69 | 5,38 |
| Atum 140 g drenado | 4 | 1,79 | 7,16 |
| Batata 2,5 kg | 1 | 3,99 | 3,99 |
| Manteiga 250 g | 0.5 | 2,99 | 1,50 |
| **Subtotal parcial** | | | **71,79** |

Compra das embalagens inteiras para essa hipótese, sem estoque inicial: €78,30. Azeite e manteiga geram estoque remanescente, não despesa semanal repetida. Faltam verduras adicionais, temperos, outras proteínas, bebidas e snacks, e validação de quantidades com o casal; não considerar o saldo frente aos €137,06 como economia. Não somar higiene ou refeições ao subtotal de alimentação sem verificar sobreposição.

### Cardápios: escopos e dias

| Base | Operador | Prato principal por pessoa | Casal | Dia qualificado |
|---|---|---:|---:|---|
| Metz | [56 Maison Chapelle](https://www.56maisonchapelle.fr/menu) | €18,00 | €36,00 | sábado e domingo almoço; domingo à noite fechado |
| Strasbourg | [Tonneau](https://www.restaurant-tonneau.fr/) | €19,90 | €39,80 | sábado; domingo fechado fora de dezembro |
| Mulhouse | [Auberge du Zoo](https://www.auberge-zoo.com/carte-dimanche) | €19,50 | €39,00 | carta de domingo, jantar documentado; não inferir almoço |
| Colmar | [Meistermann](https://www.meistermann.com/carte-menus/) | €20,50 | €41,00 | sábado e domingo almoço; domingo à noite fechado |

Pratos de escopo semelhante (principal, sem entrada, sobremesa e bebidas), mas não amostra estatística nem ranking. Os preços de menus de dias úteis de Tonneau (€9,90 prato), Meistermann (€15 prato) e [Mealtin'Potes](https://www.mealtinpotes.fr/) (€18 prato, terça a sexta almoço) não são transferidos ao fim de semana. Em todos os casos reconfirmar operação, menu e preço em 2027. Cobertura de domingo de Mulhouse ainda não resolve almoço.

### Despesas recorrentes: primeira evidência adicional

- [Free Mobile](https://mobile.free.fr/): Série Free 150 GB na França continental, €12,99/mês por linha no primeiro ano, sem fidelização, depois migração para Free 5G+; 30 GB na Europa/DOM, sem presumir inclusão da Suíça. Duas linhas: €25,98 por mês de cobrança. Free 5G+ €19,99/mês por linha, 350 GB na França continental e 35 GB em destinos publicados; confirmar lista, taxas de SIM, meios de pagamento, endereço e elegibilidade do visitante. Não presumir contratação em 2027 nem adicionar a provisão existente.
- [Carrefour papel higiênico](https://www.carrefour.fr/r/hygiene-et-beaute/papiers/papier-wc): Confort Doux 12 rolos €2,99; exemplo de higiene separado de alimentos e sem frequência presumida. Limpeza/lavanderia e coworking permanecem pendentes de qualificação.

Próximo incremento: fechar itens faltantes e quantidades da cesta, confirmar almoço dominical Mulhouse, qualificar mais alternativas imobiliárias em Colmar/Mulhouse e custos recorrentes adicionais. Nenhum ajuste nas fórmulas, persistência, valor adotado ou abertura de C2/C3. CI e navegador ainda não validados nesta rodada.


## Rodada 3 — encerramento do escopo de implementação

- Cesta de 27 produtos, com quantidades explícitas para dois adultos e sete dias: **€103,10 de consumo hipotético**, **€111,83 de compra inicial** sem estoque. Inclui verduras adicionais, outras proteínas, laticínios, snacks, bebida e tempero. Corrigidos atum (€1,75) e batata (produto 2,5 kg €3,69) pelas páginas de categoria exibindo os preços. O valor da rodada 2 é histórico, não a cesta vigente. Preços não específicos de loja ou cidade, água da torneira presumida, sem refeições fora, álcool, higiene ou entrega; nenhuma garantia nutricional. €137,06/semana REC08 continua inalterado. Não interpretar a diferença como economia confirmada.
- Cinco novos exemplos de cardápios de rotina, separados das seis observações históricas de passeio. [Le 34](https://www.le-34-mulhouse.fr/carte-menus/), Mulhouse: almoço dominical de carpas fritas €32/pessoa sem sobremesa, reserva necessária. Não usar o jantar do Zoo como almoço. Cardápios distintos não constituem média local; nenhum custo de passeio ou orçamento foi recalculado.
- Dezesseis referências recorrentes com unidade, preço, condições e fonte: lavanderia nas quatro bases (Metz 10 kg €6; Strasbourg 5–9 kg €5; Mulhouse 8 kg €5,50; Colmar 8 kg €5,50), secagem/detergente quando publicados, higiene, limpeza, telefonia e coworking. IVA não incluído nos coworkings explicitamente HT; condições de visitante, necessidade e frequência a confirmar. Não duplicar custos incluídos na moradia.
- [Colmar 21368](https://www.morningcroissant.fr/appartement/appartement-tout-equipe-a-louer-21368): €900/mês anunciado, caução €790, limpeza €50, 46 m², dois adultos, 1–12 meses; fotos de unidade-tipo, identidade inferida, internet não confirmada. Mantido fora dos grupos qualificados.
- [Mulhouse 45041](https://www.morningcroissant.fr/appartement/electricite-et-internet-inclus-45041): €1240/mês anunciado, caução €1000, limpeza €80, 48 m², 1–12 meses; página em snapshot antigo, seguro obrigatório, energia excedente a 500 kWh/mês cobrável, enxoval opcional, reserva até seis meses antes. Nenhuma disponibilidade de 2027 ou dois postos confirmados. Um posto e fibra apenas anunciados. Nenhuma cotação completa nova.
- Reconferência documental dos preços urbanos existentes: [Soléa 26–64](https://www.solea.info/titres-tarifs/abonnements/26-64-ans), €47/mês, tarifa em vigor desde 01/07/2026; [CTS tarifa plena](https://www.cts-strasbourg.eu/fr/acheter/nos-titres/titres-reguliers/abonnement-tarif-plein/), €56/mês, condições de acesso a verificar. Não presumir subsídio empregador ou elegibilidade de visitante.
- Reutilização das duas telas existentes, sem nova calculadora ou persistência. Tabelas read-only de preços, cesta, cardápios e recorrentes; hipóteses vigentes só mudam por decisão explícita nos controles existentes. Preservadas as quatro observações originais de novembro e seis cardápios de passeios; testes históricos não devem mudar para ajustar o resultado.
- Benchmark UX135C: comparação de código com os mesmos dois catálogos econômicos da base quando os dados mudam, worktree isolada; execução adicional na versão real com os dados novos, sem apagar a paridade estrita. Não é validação de navegador.
- Limites de encerramento: evidência de preço 2026, não cotação contratual para 2027; não há acesso a calendário/contrato, confirmação de dois postos, hábitos privados ou preços de loja local. C2/C3 permanecem fora de escopo. Gate de aprovação: CI integral, benchmark e revisão visual. Não mergear automaticamente.


## Review final — correções

- Cesta FIN06C1 selecionável explicitamente nas hipóteses existentes. DATA47E converte pelo número de noites, FIN06B pelo número de dias de consumo, sem arredondamento intermediário. Compra inicial não é base da adoção. A referência histórica e os valores manuais continuam disponíveis. A adoção usa o contrato de referência já existente com digest opcional retrocompatível da cesta (revisar se conteúdo mudar). Não altera TripPlan.
- Suite Aube: condições específicas estruturadas na ressalva de preço e propagadas ao FIN02/REC08; custos obrigatórios desconhecidos continuam pendentes. Colmar 21368 permanece preliminar.
- Observações com identidade estável e finalidade explícita, localizador da evidência e estado de reconferência. Preços sem reconferência independente identificados como tais; não inferir preço atual. Painel optativo em abas com síntese e fontes.
- Contratos de rotina reforçados e testes negativos, conversões, preservação de rubricas não relacionadas e propagação de ressalvas. CI e revisão visual ainda pendentes.

Correção de CI (precedência REC06): Suite Aube 45041 já estava no catálogo REC06. A identidade DATA47B habilita a opção, mas não duplica nem substitui o preço detalhado REC06. As ressalvas da mesma unidade são propagadas em REC08 e FIN02; eletricidade condicionada não é tratada como integralmente incluída. Teste mantém a exigência original e cobre ambos os consumidores, unicidade, preço, taxas e utilidades pendentes.
