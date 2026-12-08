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
