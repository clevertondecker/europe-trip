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
