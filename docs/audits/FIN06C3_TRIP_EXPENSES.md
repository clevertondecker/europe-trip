# FIN06C3 — Fundamentação da Itália, passagens e despesas gerais

Estado: **draft, etapa A auditada, primeira rodada de B/C implementada; não pronto para merge**. Base 5eab850. Nenhuma consulta privada, compra ou adoção. FIN06C2 não encontrado na main; não duplicar sua futura pesquisa de passeios.

## A — Inventário e decisão

- FIN06A/B/B1: provisões históricas permanecem no snapshot data/trip.json; adotar Itália, alimentação e moradia via FIN06B. Arquivo privado não suporta passagens/seguro; extensão exige aprovação. FIN06B2 mantém ledger/Visão financeira como autoridade.
- Partida candidata 09/09/2027, casal, 65–75 dias; distribuição ainda depende do TripPlan. A base, aeroporto final brasileiro, aeroporto de saída italiana e bilhetes não estão confirmados. Não ler plano privado.
- ITA03: 26 propriedades, 7 fontes de alimentação antes desta rodada, 3 perfis €78/123/184 por dia casal, 3 transfers terrestres e referência de praia. Reutilizar stay_reference, prepare_fin03b_inputs, compare_fin03b_hypotheses e global_duration_rows; não criar calculadora. ITA01–05: distribuição flexível, seleção canônica de visitas, preço publicado não reserva. FIN03B italy_budget_preview e adopt_italy já substituem provisão, com airport_allocations.
- Hospedagem: Maiori Acquamarine €85 (sazonal sem ano, café extra), Pensione Reale €180/190 (2026, café incluído), Amalba €120/160 banheiro não confirmado. Roma: Eden Cusmano €110 (até 15/09 sem ano), Prima Prati €183–209 (27–30/09/2026; não extrapolar para 09/09), demais preços genéricos. Minori: Europa €80 sem ano, Santa Lucia/Nanninella sem setembro qualificado, San Giovanni antiga. Amalfi: La Bambagina €410 (13–20/09/2026 premium), Bellevue genérica. Nápoles: Napoli B&B €63–85 sem data; somente se variante exige noite. Complementar lacunas Roma/Minori/Amalfi e Nápoles se necessário; não admitir contexto como cotação.
- 23 referências de bilhetes ITA, incluindo Leonardo, Italo, Travelmar, SITA, Capri e Pompeia. Reutilizar seleção e unidade; atualizar apenas preço ou serviço conflitante. Atrações com preço publicado mas não somado ficam na cobertura do FIN03B, não adicionar duas vezes.
- LOG02B1: 100 registros de acesso aeroporto–estação; DQ21 FRA/ZRH → GRU horários históricos não confirmam preço. Complementar bilhete completo, aeroporto final e acesso. Não inferir retorno.
- FIN06C1: 16 referências recorrentes; reutilizar em Cotações/Simulações. Seguro/instalação agregados sem discriminação histórica. Manter reserva/caução separadas.

## B — Primeira rodada de evidências (08/12/2026)

Admitidas como observações contextuais, não cotações para setembro 2027:
- [Bar del Cinque Roma](https://www.bardelcinque.it/): cappuccino €4 e cornetto €2 (casal €12), menu italiano €10/pessoa (casal €20), americano €13/pessoa. Menu substitui componentes, não acumula.
- [Enjoy Bistrot Maiori](https://enjoybistrot.it/menu-ristorazione/): dois spaghetti al pomodoro €24 + coperto €5 + água grande compartilhada €3 = €32; dois pratos de €19 + coperto €5 + água €3 + duas sobremesas €14 = €60. São combinações editoriais ilustrativas, não preço médio, sem garantia futura. Perfis existentes mantidos, cafés e despesas adicionais a confirmar.
- [TAP vitrine](https://www.flytap.com/pt_br/passagens-de-florianopolis): FLN–FCO ida/volta 17/05–02/06/2027 R$5.270/pessoa; FLN–ORY 26/04–10/05/2027 R$6.027/pessoa. Tarifas desde, não setembro/novembro, sem bagagem confirmada. [Tarifas TAP](https://www.flytap.com/pt-br/reservas/tarifas-tap): Discount sem porão, Basic intercontinental com porão. Rejeitadas como substituição da provisão.
- [easyJet NAP–BSL](https://www.easyjet.com/en/cheap-flights/Naples/Basel-Mulhouse-Freiburg): rota publicada, sem tarifa compatível confirmada. Não somar ao total.
- [SafetyWing Essential](https://safetywing.com/nomad-insurance): US$62,72 por 28 dias/pessoa de 10–39 anos, até 364 dias, limite global US$250 mil e evacuação médica US$100 mil vitalício. FAQ indexada US$67,72 divergente. Não cotação, nem comparação direta com BRL histórico. [Universal Assistance](https://www.universal-assistance.com/br/perguntas-frequentes): recomenda longa estadia >60 dias. [SUSEP](https://www.gov.br/susep/pt-br/assuntos/meu-futuro-seguro/seguros-previdencia-e-capitalizacao/seguros/seguro-viagem): escopo depende do contrato. Elegibilidade, franquia, repatriação, atividade remota e lista de países não validadas. [France-Visas](https://france-visas.gouv.fr/fr/faq) informa regra com dispensas; [Your Europe](https://europa.eu/youreurope/citizens/travel/entry-exit/non-eu-family/index_pt.htm) prevê regime específico familiares de cidadão UE. Não presumir exigência igual para ambos nem cobertura automática.

### Alternativas aéreas — plano de coleta, sem total

| Alternativa exploratória | Trechos | Pendências |
|---|---|---|
| Multidestino | Brasil–Roma / Nápoles–BSL ou acesso terrestre à base / FRA ou ZRH–Brasil | Aeroportos BR, datas exatas, tarifa total, bagagem, acesso à base, compatibilidade LOG02B |
| Ida e volta via hub europeu | Brasil–hub / hub–Roma / saída Itália–base / base–hub–Brasil | Bilhete conectado ou independente, perdas de conexão, bagagem e transfer |
| Bilhetes independentes | Brasil–Roma / Itália–base terrestre ou aéreo / aeroporto europeu–Brasil | Comparar custo completo e risco de conexões, não somar vitrine ida/volta |

Nenhuma alternativa foi cotada integralmente, portanto totais/diferenças permanecem desconhecidos.

## C — Integração inicial

Observações gastronômicas entram no catálogo ITA03, com unidades explícitas. Contexto aéreo no DQ21, seguro no snapshot público como metadados adicionais, sem alterar rubricas. Cotações e Simulações exibem os dados somente por opção explícita; controle existente de variação aérea mostra total hipotético. Nenhuma referência parcial é adotável, não há novo motor ou mudança de archive.

## D — Cenários e comparação (parcial)

Cenários exploratórios para testes, não escolhas do casal: 10/60 com 4 Roma + 5 Maiori; 12/60 com 4+7; 15/60 e 15/55 com 5+9. Noites totais 9/11/14/14. Alimentação equilibrada bruta €1.230/1.476/1.845/1.845 antes dos cafés incluídos (FIN03B calcula o líquido). Hospedagem, taxas, transporte complementar, experiências e provisão restante ainda não preenchidos como hipótese completa. Teste verifica FIN03B permanece inelegível quando entradas desconhecidas.

| Rubrica 70k | Histórico BRL | Hipótese completa | Diferença | Pendências |
|---|---:|---|---|---|
| Aéreo | 16920 | desconhecida | — | itinerário completo e bagagem |
| Itália | 14636 | desconhecida | — | hipótese de estadias, taxas, refeições e experiências |
| Seguro e taxas | 2200 | desconhecida | — | contrato e cotação 70–75 dias; separar taxas |
| Instalação | 1500 | desconhecida | — | quantidades e itens não incluídos em moradia/rotina |

CI integral e validação visual ainda pendentes. Próxima rodada: lacunas sazonais de hospedagem, composição FIN03B reproduzível e escopo de passagem completa; não exigir preço inexistente nem reduzir artificialmente provisões. FIN06D: avaliação final depois da validação de usabilidade, sem redesign nesta rodada.


## Segunda rodada — 08/12/2026

### Hospedagem e transporte
- [Optimus B&B](https://www.optimusbb.com/), Termini: €120/quarto duplo/noite direto, café e IVA inclusos; €6/pessoa/noite de taxa, chegada após 22h €20 adicional. Tabela não identifica mês selecionado, portanto **contexto**, não setembro qualificado. 2 min de Termini segundo operador; banheiro privativo e elevador anunciados.
- [Agriturismo Villa Maria](https://www.agriturismovillamaria.it/rates/), Minori: 1 jun–30 set sem ano, €60/pessoa/noite com café = €120/casal. Meia pensão €90/pessoa é alternativa, não adicional. Sinal de 30% é parte do pagamento, não caução. Taxa €2/dia sem unidade individual/limite claros; banheiro privativo não verificado, manter preliminar. Encosta/limoneto, verificar malas e escadas. [Quartos](https://www.agriturismovillamaria.it/en/rooms/).
- [ATAC BIT](https://www.atac.roma.it/en/tickets-and-passes/bit) €1,50/pessoa/100 min; [24h/48h/72h](https://www.atac.roma.it/customer-experience/condizioni-generali-di-trasporto/biglietti-e-abbonamenti) €8,50/15/22, alternativas, não cumulativas. [Cartão recarregável](https://www.atac.roma.it/en/atacricaricabile) pode custar €0,50. [Italo Roma–Salerno](https://www.italotreno.com/en/destinations-timetable/rome-salerno-tickets) mantém desde €14,90; não alterar catálogo nem garantir promoção.
- [DT Service](https://www.maiorishuttle.com/service/maiori-minori-to-naples-private-transfer/) reconferido €160/veículo; €15 para centro fora aeroporto/estação, €25 Afragola. Corrigida ambiguidade anterior; cenário NAP usa €160 sem adicionar Alibus. Confirmar bagagem, horário e data.
- Rejeitados como preço compatível: La Residenza Roma Centro tarifa €140 de setembro restrita à comunidade universitária; pacote trekking Hotel Amalfi de 2019; SWISS snippet de setembro 2026 não reproduzido na página atual; easyJet rota NAP–BSL página atual não renderiza preço no navegador textual. Não inventar disponibilidade.

### Composição exploratória A–D
O exemplo produtivo somente leitura usa funções ITA03/FIN03B; não é nova calculadora nem escolha do casal. Quarto Optimus €120 genérico + Pensione Reale €180 histórico; perfil equilibrado €123/dia menos €16 por café incluído (uma manhã por noite). Rome tax anunciada €12/noite/casal, taxa costeira **provisão editorial €8/noite/casal**, não evidência; outras taxas seguem desconhecidas. Visitas sintéticas: três atrações de Roma, Amalfi e Positano. Bilhetes €257,80/casal (inclui FCO–Termini, Italo promocional e Salerno–Maiori); 2 BIT por pessoa/noite em Roma + €160 transfer privado até aeroporto Nápoles. Sem Alibus, sem duplicação de passagens. Provisão restante null: exemplo não adotável e total completo desconhecido.

| Cenário | Itália/Europa | Roma/Maiori noites | Quartos EUR | Taxas hipotéticas EUR | Alimentação EUR | Bilhetes EUR | Complementos EUR | Subtotal parcial EUR | BRL a 6,30 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | 10/60 | 4/5 | 1380 | 88 | 1086 | 257,80 | 184 | 2995,80 | 18873,54 |
| B | 12/60 | 4/7 | 1740 | 104 | 1300 | 257,80 | 184 | 3585,80 | 22590,54 |
| C | 15/60 | 5/9 | 2220 | 132 | 1621 | 257,80 | 190 | 4420,80 | 27851,04 |
| D | 15/55 | 5/9 | 2220 | 132 | 1621 | 257,80 | 190 | 4420,80 | 27851,04 |

Valores aritméticos esperados, verificação por teste adicionada; CI ainda não confirmada. Subtotal de 10 dias já supera o agregado histórico R$14.636 em R$4.237,54, mas escopos não são comprovadamente equivalentes. Não é recomendação de adoção nem economia. Duração da temporada europeia não muda o exemplo italiano. Alterar dias/visitas/diárias reais pelos controles existentes; sem transferência automática de exemplo fixo.

### Seguro e aéreo
[Levantamento secundário SeguRank](https://segurank.com/pt/guides/quanto-custa-seguro-viagem-2026/) registra 90 dias na Europa, 35 anos, Universal R$2.867,94 e Assist Card R$4.180,60 por pessoa; seção de levantamento histórico de novembro, produtos de 90 dias não discriminados. Casal aritmético R$5.735,88 / R$8.361,20, não cotação de 70–75 dias, não comparável à provisão agregada de R$2.200. A fonte primária com condições equivalentes ainda falta; não extrapolar proporcionalmente. Contexto inserido no consumidor existente.
Tentativa de reconfirmar tarifas sazonais SWISS FLN–FCO e easyJet NAP–BSL não retornou preço datado verificável na página aberta. Itinerário completo com malas e preços de ida/retorno permanece desconhecido. Não incluir trechos isolados como total, não modificar archive privado.

**Pendências remanescentes:** tarifa comparável Roma/Minori/Amalfi nas datas, seguro 70–75 dias com contrato, itinerários completos, revisão de atrações e jornada de adoção/validação visual. Sem merge.


## Encerramento da rodada de pesquisa — 08/12/2026

### Reconferência e achados materiais
- [Optimus B&B, página italiana](https://optimusbb.com/): €150 direto e €190 via Booking no quadro exibido, mês não identificável; primeira observação €120 direto permanece contextual. Faixa de **observações** €120–150, não faixa garantida de setembro. Usar €150 como hipótese editorial conservadora, mantendo valores anteriores nesta auditoria como rodadas históricas. Taxa €6/pessoa/noite e suplemento tardio €20; não somar este último sem hipótese.
- [Pensione Reale](https://www.pensionerealemaiori.it/it/servizi.html) confirma €180/190 na alta temporada de 2026, café e cancelamento até 15 dias. [FAQ municipal Maiori](https://www.comune.maiori.sa.it/area_faq/pagsistema.html): limite de dez noites e valor depende da categoria. Não foi obtida tarifa aplicável de 2027 para a propriedade; €8/casal/noite continua provisão explícita, não taxa verificada. Tabela municipal de 2025 não autoriza inferir 2027.
- Rejeitado [Domus Gallo](https://www.domusgalloroma.it/inglese/Tariffe.html): setembro €65–105, mas tabela sem ano e taxa antiga de €3,50; não admitir como nova evidência qualificada. [Prima](https://book.octorate.com/octobook/site/reservation/calendar.xhtml?codice=548146&lang=EN&room=501838) e [Ventisei Scalini](https://book.octorate.com/octobook/site/reservation/calendar.xhtml?codice=1151049&lang=EN&room=695207): índice antigo de setembro, página reaberta exibe novembro/dezembro de 2026, não reproduz os preços sazonais; não criar duplicatas nem promover snippets. Villa Maria permanece preliminar (banheiro não explícito).
- **Vaticano:** [tarifa oficial](https://www.museivaticani.va/content/museivaticani/en/organizza-visita/tariffe-e-biglietti.html) €22 + €5 online a partir de 01/01/2027, antes €20+€5. Atualizado preço canônico de €25 para €27/pessoa; disponibilidade não confirmada. Revalidação de adoções FIN06B1 já usa digest do catálogo italiano, sem mudança de schema. [Coliseu](https://colosseo.it/en/tickets/colosseum-roman-forum-palatine/) €18 combinado e [Panteão](https://direzionemuseiroma.cultura.gov.it/en/pantheon/) €7 permanecem.
- **Aéreo:** [Lufthansa FLN–FCO](https://www.lufthansa.com/lhg/br/pt/o-d/cy-cy/florianopolis-roma) calendário setembro 2027, saída 22/09, R$7.810/pessoa, pesquisa padrão 14 dias; data exata do regresso não exibida. Casal R$15.620 aritméticos, **não** preço da viagem de 70–75 dias; malas não verificadas. [TAP FLN–FRA](https://www.flytap.com/pt_br/passagens-de-florianopolis-para-frankfurt) 10–27/03/2027 R$6.160/pessoa, contexto incompatível. Busca nos operadores e agregadores não retornou multidestino completo FLN–FCO / FRA–FLN, com trecho entre etapas, bagagens e acesso à base. Não inferir indisponibilidade real. [EuroCity](https://www.trenitalia.com/it/eurocity/eurocity-per-la-svizzera.html) permite pesquisar saída terrestre via Milano/Basel; não somar a NAP–BSL. Três estratégias agora consultáveis em Cotações e Simulações; nenhuma precificada integralmente.
- **Seguro:** [SafetyWing FAQ](https://safetywing.com/nomad-insurance/faq) anuncia contratação Essential de 5–364 dias, até 69 anos, sem franquia para sinistros cobertos e elegibilidade fora do país principal de residência com exceções. [Página de preços](https://safetywing.com/nomad-insurance) reconfirmada US$62,72/28 dias, faixa 10–39 anos. Não multiplicar para declarar prêmio de 70–75 dias. [Universal Assistance](https://www.universal-assistance.com/br/perguntas-frequentes) longa estadia >60 dias, [Assist Card](https://www.assistcard.com/br/faq) voucher e apólice específicos. Não consegui cotação completa com condições contratuais equivalentes sem interação adicional. Trabalho remoto, repatriação médica e condições individuais precisam de apólice específica; preservar provisção histórica como provisão, não preço verificado.

### Comparação revisada (substitui apenas o exemplo da segunda rodada)

| Cenário | Itália/Europa | Quartos EUR | Taxas hipotéticas EUR | Alimentação EUR | Bilhetes EUR | Complementos EUR | Subtotal parcial EUR | BRL a 6,30 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | 10/60 | 1500 | 88 | 1086 | 261,80 | 184 | 3119,80 | 19654,74 |
| B | 12/60 | 1860 | 104 | 1300 | 261,80 | 184 | 3709,80 | 23371,74 |
| C | 15/60 | 2370 | 132 | 1621 | 261,80 | 190 | 4574,80 | 28821,24 |
| D | 15/55 | 2370 | 132 | 1621 | 261,80 | 190 | 4574,80 | 28821,24 |

Impacto do Optimus €120→150: +€120 em A/B e +€150 em C/D. Vaticano +€4/casal quando selecionado. Não preencher provisão restante com zero. Não aplicar automaticamente qualquer hipótese. Diferenças aritméticas versus R$14.636: +R$5.018,74 / +R$8.735,74 / +R$14.185,24, não comparação de escopo equivalente.

**Fechamento de coleta:** encerrada a rodada de pesquisa delimitada; não confundida com confirmação de preços, critério de aceite integral ou autorização de merge. Pendências externas que exigem cotação real: hospedagens de setembro 2027; itinerário completo e bagagens quando base/aeroportos e datas forem escolhidos; seguro contratual de 70–75 dias para dois; quantidades de instalação; valores opcionais. Não há benefício em colecionar mais anúncios de duração incompatível. Próximos passos do PR são validar integração, jornada FIN03B/FIN06B1, CI e usabilidade. FIN06D não deve ser aberto antes dessa avaliação. Nenhuma reserva, dado privado ou mudança de schema.


## Correções do review final

- Ajustadas três expectativas FIN03B pela diferença de €4/casal do Vaticano (R$25,20 a 6,30), sem alterar asserções de reconciliação.
- Preparação explícita de diárias e perfil Roma/Maiori no editor ITA03 existente, com taxas e cafés ainda a confirmar; cópia existente para FIN03B. Transporte complementar pode ser preparado separadamente após declarar atribuição à Itália. Nenhuma alteração automática da seleção de visitas, do plano ou do archive.
- Passagens: hipótese manual estruturada por trecho, bagagens e acessos adicionais, com confirmação de escopo, valor desconhecido bloqueando transferência e delta encaminhado ao controle existente; escopo da alternativa revalidado quando cidade, período ou referência mudar. Não é cotação e não persiste como decisão oficial. Sobreposição depende de declaração do usuário, inclusive traslados FIN03B.
- Sensibilidade A–D via scenario_total, com temporada ajustada e provisão italiana substituída pelo subtotal parcial apenas para ilustração; total completo continua desconhecido. Comparador manual inclui 55 dias quando Itália tem 15.
- Textos do exemplo derivados do catálogo, fontes e taxas publicadas separadas de provisões editoriais; painéis de passagens/seguro/instalação em abas, composição opcional de itens FIN06C1 por quantidade, sem coworking ou lavanderia automática.
- Novos testes de escopo aéreo, sensibilidade global, revalidação do digest, archive e ledger. CI e validação visual do novo HEAD ainda não confirmadas.

Revisão de integração: confirmação aérea vinculada também à hipótese italiana efetivamente aplicada (alocações, distribuição, visitas, custos e câmbio), exibida no editor aéreo. Alterações invalidam somente o ajuste preparado; valores manuais permanecem editáveis. AppTests cobrem cópia explícita de passagens e preparação italiana com taxas pendentes. Sem validação visual real neste turno.

### Correção de CI — seleção ITA03
No HEAD 1c89533, benchmark, Visual QA, checks e shards 1–3 passaram. Shard 0: erro único entre 615 testes (`ValueError: 'optimus_bb_double' is not in list`), na serialização do seletor formatado após preenchimento programático. Os seletores de hotel e perfil passaram a usar os próprios rótulos como valores do widget, mapeando para IDs canônicos no rascunho e no cálculo; migração explícita do estado antigo e tratamento de opções ausentes. Preservado o AppTest com edição de taxas, cópia e transporte; ampliado para troca manual e novo preenchimento. CI do novo HEAD pendente.
