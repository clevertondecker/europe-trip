# ITA03 — Auditoria e evidências iniciais (06/12/2026)

Base auditada: `e11423c` (DATA50A na main, ITA01 integrado; ITA02 #374 aberto).
Não alterar os arquivos compartilhados do ITA02 antes de sua integração.

## Contratos reutilizados

- `italy_honeymoon_model.py`: distribuição de 9–14 noites; bilhetes, despesas fixas e variáveis, `italy_budget_preview` e consentimento FIN03B.
- `italy_budget_ui.py`: inputs manuais com desconhecido distinto de zero, exportação/importação explícita de rascunho por plano, revisão e escopo.
- `unified_budget.py`: `scenario_total` substitui somente rubrica Itália; preserva passagens, reserva e deltas existentes. `official_budget_model.py` segue independente.
- `data26a_housing_evidence_model.py`, `housing_finance_model.py`: identidade de propriedade, fontes, condições, valores desconhecidos; não usar critérios franceses de internet, cozinha, lavanderia e trabalho remoto como obrigatórios.
- `data/trip.json`: rubrica Itália R$12.545 (60k) / R$14.636 (70k); reserva inclusa R$4.000 / R$5.000. Não alterar referência.
- Quatro bases com `hotel_five_nights_eur=null`; não preencher esse campo legado como cotação de cinco noites para 2027.

## Critérios

Quarto/apartamento exclusivo de casal e banheiro privativo são requisitos. Limpeza, segurança, acesso com malas e contratação clara exigem verificação; não inferir de estrela ou preço. Mar, varanda, piscina, ar-condicionado, café e localização perto de praia/restaurantes são preferências. Nada de ranking numérico. Usar as tipologias da mesma propriedade sem contá-la múltiplas vezes. Fonte, período, ocupação, unidade, taxa, café, condição e lacunas no JSON.

## Comparação qualitativa editorial

Roma: Centro Storico favorece caminhadas até Panteão e praças; pode ter custo e ruído maiores. Trastevere favorece jantar e clima de lua de mel, mas exige planejar acesso a Termini; Janus fica na encosta do Gianicolo. Monti combina ruas agradáveis e acesso ao Coliseu/Termini. Prati favorece Vaticano e metrô; deslocamento adicional ao centro antigo. Termini facilita trem e chegada, mas conferir ruído, acesso e ambiente noturno. Não eleger bairro sem cotar condições equivalentes.

Costa: Maiori favorece dias de praia sem transporte; Minori, gastronomia e escala compacta; Amalfi, conexões e proximidade de Ravello; Salerno, trem e infraestrutura, com deslocamentos para praia costeira. Positano é comparador premium, não nova base canônica. Não comparar um B&B econômico a uma suíte como se fossem a mesma qualidade.

Nápoles: opção de uma noite dependente do voo. Comparar A) último hotel em Nápoles + acesso ao aeroporto, B) mesma hospedagem costeira + transfer terrestre, C) Salerno + conexão terrestre. Não somar uma noite a mais se apenas redistribuir a última noite. Sem cotação dos transfers terrestres, não concluir vencedora. Ferry no dia do voo é risco, não alternativa garantida.

## Pesquisa inicial

19 propriedades, 29 tipologias: 4 publicadas para temporada 2027, 2 históricas de setembro 2026, 9 sazonais sem ano, 9 genéricas, 3 antigas (2015/2023) e 2 sem preço. Salerno Centro e Mamma Rosa publicam temporada 2027, não disponibilidade específica. Tarifas antigas de Fontana e Baia d'Amalfi são contexto, não simulação selecionável. Hotel Santa Lucia sem preço; Amalfi e Minori carecem de amostra contemporânea comparável. Roma e Nápoles: referências gerais sem datas de setembro, úteis para cotar, não estimativas sazonalmente equivalentes. Fontes de cardápio Roma/Maiori e guia secundário Minori; perfis alimentares são hipóteses editoriais editáveis, não médias de mercado.

Para o casal, exemplos de multiplicação exclusivamente da diária: Pensione Reale 8 noites padrão €1.440 vs vista mar €1.520 (2026; taxas desconhecidas). Salerno Centro 8 noites queen €1.040 vs king terraço €1.280 (2027; taxa e condições a revalidar). A diferença não prova disponibilidade ou qualidade. Números de imóveis não são número de cotações.

## Integração preparada

`italy_housing_model.py`: valida dataset, calcula ilustrações de estadia e converte hipóteses explicitamente preenchidas (diária, total de taxas da estadia, cafés já pagos) nos campos existentes FIN03B. Valores sem taxas ficam desconhecidos; nenhum preço automático. Usa mesmo conjunto de visitas em comparação por `italy_budget_preview`. Não cria conversão, orçamento ou persistência paralela.

Próxima integração: após ITA02 #374, mostrar alternativas e comparação na interface italiana, permitir escolha explícita, respeitar escopo do rascunho FIN03B e usar `scenario_total` para margem global. Não adicionar contrato concorrente ou alterar duração oficial. Cenários França 30/45/60 dias devem ser confrontados com a faixa total real 65–75 e férias; combinações inviáveis apenas como sensibilidade fora do plano.

## Pendências

Cotar setembro de 2027 (ou evidência setembro 2026), especialmente Roma, Minori, Amalfi e Nápoles; adicionar apartamentos equivalentes, cardápios Salerno/Amalfi e transfer terrestre/serviços praia com condições. Confirmar banheiro, escadas, ruído, taxa vigente, condições de cancelamento e pagamento, horário do voo. Comparação econômica completa, adoção e AppTest após integração UI. CI ainda não confirmada. Sem reserva ou preço definitivo.

## Segunda rodada — alimentação e saída terrestre

- [La Taverna del Duca, Amalfi](https://amalfilatavernadelduca.com/menu/): carbonara/lasanha €18 e prato especial €25, por prato. [Fatte 'Na Pizza, Salerno](https://fattenapizzasa.it/menu/): Margherita para retirada €4,50, frittatina €3; capricciosa no salão €7. Consulta 06/12/2026. Não equiparar prato a refeição completa, nem retirada a jantar romântico.
- [Casa Marisa, Airbnb](https://www.airbnb.com/rooms/8878837): apartamento inteiro para 2, terraço e cozinha; limpeza €70, taxa anunciada €3/pessoa/noite (março–outubro). Diária não disponível; não inferir preço. Identidade CIN no registro.
- [Tabela municipal de táxis de Amalfi](https://comune.amalfi.sa.it/content/download/2546/48771/file/Tariffe_Taxi_Amalfi.pdf), p. 1, consultada 06/12/2026, vigência/ano não explícitos. Até 4 pessoas, saída Zona 1 sem parada/desvio: aeroporto ou estação de Nápoles €170; estação Salerno €130; Ravello €55; Positano €90; Minori €40; Maiori €50. Zona 2 +€10, Zona 3/Pogerola +€15. Não assumir tarifa reversa ou duração porta a porta.
- [Maiori/Minori → Nápoles, DT Service](https://www.maiorishuttle.com/service/maiori-minori-to-naples-private-transfer/): €160 anunciado por transfer; aeroporto/estação ou hotel no centro com suplemento €15; Afragola +€25. Operador indica cerca de 75 min ou mais conforme trânsito. Data/horário/capacidade e bagagens ainda não cotados.
- [Salerno → Nápoles, DT Service](https://www.maiorishuttle.com/service/salerno-to-naples-private-transfer/): página individual €174; listagem agregada €145, divergência não conciliada, priorizar confirmação no operador. Aproximadamente 1h segundo operador, trânsito variável. Não usar valor menor como tarifa garantida.

Exemplo de trade-off (não cotação): comparar última noite na costa com última noite em Nápoles, mantendo total de noites. Diferença de hospedagem = diária total Nápoles - diária total costa; adicionar diferenças de transfer, taxas, alimentação e esforço, sem somar nova noite quando apenas redistribuir. Não presumir vencedor. Estas referências alimentam futuramente o campo de transporte complementar FIN03B, não duplicam o catálogo de bilhetes ITA02.

Total após segunda rodada: 20 propriedades e 30 referências, 5 fontes de alimentação. Ainda sem cotação específica para setembro de 2027. Alfieri anuncia apartamentos a partir de €80 na estação de setembro, mas sem imóvel individual associado; não admitido no dataset. Lae Domus em Atrani apresenta preços conflitantes na mesma página e não é uma das bases canônicas; não admitido.

## Correções do review
- Salerno: legislação municipal vigente desde 01/06/2026, €3 por pessoa/noite em B&B, máximo sete noites. [Fonte](https://www.comune.salerno.it/novita/incremento-tariffe-imposta-di-soggiorno-dal-1deg-giugno-2026). Minori: tabela 2026, hotéis 1–3 estrelas €3, 4–5 estrelas €4, por pernoite; sem teto de cinco noites. [Fonte](https://static.paytourist.com/media/minori/documents/2/default/1014/Tariffe-Minori-2026.pdf-694abb6e11380.pdf). Taxa histórica, não confirmação 2027. Não inferir teto quando anúncio não informa.
- Vigência estruturada onde publicada, CIN quando conhecido, suplementos e cancelamento separados. Comparação documental e preparação explícita de diária/taxas/café por etapa dentro de FIN03B; nenhuma adoção automática. Transfer consultável, sem lançamento automático. Alteração concorrente ITA02 limitada a inserção antes dos widgets financeiros, sem alterar rótulos ou contratos do ITA02.
- Lacuna de evidências contemporâneas de Roma, Amalfi e Minori ainda aberta. Comparação completa de cenários e impacto global continua pendente.

## Terceira rodada — lacunas prioritárias (06/12/2026)
- Amalfi: La Bambagina, King Zio Nicola's Studio, calendário histórico oficial indexado 13–20/09/2026: €410 por diária em cada um dos oito dias, sem café e não reembolsável, antes de taxas. Categoria premium, varanda e serviço de bagagem, não preço típico de Amalfi. CIN IT065006B47HFFT8ZV. [Calendário](https://book.octorate.com/octobook/site/reservation/calendar.xhtml%3Boctobooksessionid%3D512c3191e6a4c90414a9d156c28f?codice=654303&lang=EN&room=184065).
- Roma: Prima Guesthouse Collection, Prati, calendário indexado 27–30/09/2026: €190/209/183/189, total aritmético €771 sem café/taxas verificadas. [Calendário](https://book.octorate.com/octobook/site/reservation/calendar.xhtml%3Boctobooksessionid%3Deaee28815d698b1a752f19198bf4?codice=548146&lang=EN&room=501838). Eden Cusmano: €110 até 15/09, ano não indicado, café incluído; localização periférica. [Tarifas](https://www.edencusmano.it/tariffe/).
- Minori: Nanninella registrada como candidato sem preço; CIN coincide em Booking/Airbnb/Vrbo e [cadastro municipal](https://minori.paytourist.com/strutture-certificate/affitti-brevi/slsa000065-0021.html). Acesso de 40 degraus. Não admitir preço de setembro apenas de snippet de página indisponível. San Giovanni a Mare €140 em setembro de 2024, não admitido por antiguidade. Alfieri a partir de €80 em setembro sem imóvel individual associado permanece contextual.
- Tentativas de consultar 09–13/09/2027 Roma e 13–19/09/2027 Amalfi via Octorate não retornaram preços verificáveis. Nenhuma conclusão sobre indisponibilidade real.
- 24 propriedades, 34 tipologias. Referências históricas de calendário são amostras limitadas, não faixas de preço para todo o mês. Corrigido placeholder em português exigido pelo teste UX126B; validação arquitetural já passou no HEAD anterior. Comparação completa de bases/duração e AppTest ainda pendentes.

## Comparação exploratória das bases
No FIN03B, opção explícita para comparar as quatro bases com distribuição e visitas idênticas. Recalcula bilhetes com o modelo existente; exige diária média com taxas, transporte não coberto e provisão complementar por alternativa; não transporta taxas ou gastos locais de uma base para outra. Roma, Nápoles, alimentação e ingressos manuais são comuns por hipótese. Sem resultado completo quando qualquer componente obrigatório faltar; sem adoção, sem ordenação por subtotal. O ITA02 ainda aberto melhora a cobertura de bilhetes; não presumir ausências como custo zero. AppTest e testes de escopo/câmbio adicionados, nova CI necessária. Comparação 10/12/15 dias e impacto França ainda não implementados na interface.

## Comparações de duração, orçamento global e última noite
A interface FIN03B passa a comparar 10/12/15 dias com distribuição editável, mesma cesta de visitas e confirmação independente de diárias com taxas, alimentação líquida, transporte e provisão. Usa ticket_sample e italy_budget_preview, sem multiplicar bilhetes fixos. O modelo global delega a scenario_total, com referência francesa vigente na simulação, aluguel mensal opcional e combinação 30/45/60 dias; combinações fora de 65–75 dias ou férias insuficientes não recebem total. Não replica outros ajustes personalizados nem altera o plano. A estratégia de saída compara o custo incremental da última noite e trechos associados, não um total de viagem, sem criar uma segunda base canônica. Não adotar automaticamente. Comparação de conforto mostra diferença de diária × noites, antes de taxas. Cardápios Garum (50/70 EUR por menu) e Marina Grande (primavera, valores por prato), tarifa municipal de praia Maiori (25 EUR em setembro 2025, anexo M p.11) documentados e consultáveis. Pesquisa de preços contemporâneos continua limitada; não confundir ofertas genéricas, calendário histórico e disponibilidade. Testes adicionados; CI a validar.

## Correções de regressão e nova pesquisa
CI bf13487: falha de formatação `eur(...)` sem `missing` bloqueava simulações; corrigido em todas as chamadas EUR/BRL. Teste ARCH15B sinalizou nome `_money`, renomeado para validação monetária opcional explícita (continua delegando a money_units.amount). AppTest agora aciona comparação de duração e saída. Roma City Lights, Ostiense, €80–180 por quarto/noite sem período, café/IVA incluídos; Minori San Giovanni a Mare €140 em setembro de 2024, limpeza incluída, contexto antigo não elegível. 26 propriedades/36 tipologias; nenhuma nova cotação de setembro 2027. Consultas Living Amalfi para dois imóveis datados de 2026 retornaram páginas inacessíveis; não admitir preços de snippets. Fonte Alfieri a partir de €80 sem imóvel associado mantém-se contextual. CI final não confirmada.

## Revisão de sessão e sensibilidade financeira
Mudança no rascunho ITA03 previamente copiado invalida a confirmação FIN03B; recópia ou opção explícita de manter os valores manuais anteriores necessária. A chave segue o escopo existente (conta, ID/revisão do plano, datas e visitas), sem persistir preços no TripPlan. AppTest cobre alteração após cópia e mudança de conta. A comparação global inclui também o restante dos dias do roteiro atual, além das sensibilidades 30/45/60. Minori: duas categorias do Hotel Santa Lucia com preços publicados por fonte editorial consultados para 08/06/2027 (€223 Economy French bed e €280 Superior), apenas contexto de outro mês, sem classificação sazonal de setembro; fonte específica por categoria. Calendários de apartamentos Dora/Stefania em Amalfi exibiram dezembro, não setembro; não foram admitidos preços. Nanninella: página sazonal ainda inacessível; não inferir valores. 26 imóveis, 38 tipologias; preços comparáveis de setembro ainda limitados. ITA02 permanece aberto, CI final pendente.

## Correções do review a93ae91
Comparação das bases exige nova reconciliação de transporte/provisão inclusive na base atual; ingressos adicionais comuns definidos explicitamente, sem copiar a cesta histórica para snapshot flexível. Duração usa um valor comum de ingressos adicionais e sinaliza conflitos de datas/períodos explícitos, bloqueando total comparável; reaproveitamento de diárias/alimentação opcional, condicionado à equivalência de taxas/café. Calendários históricos marcados como amostra observada, extrapolação não elegível; cobertura conta propriedades independentes. Salerno Centro: páginas oficiais IT/EN divergentes €115/€110, faixa preservada, início comum 24/03, CIN verificado; taxa municipal anterior mantida. Transfer visível na comparação de saída; meta histórica explícita. Import opcional protegido. Testes adicionados, CI a confirmar. ITA02 ainda aberto; não há integração final nem confirmação de restauração completa neste HEAD.

## Estabilidade e recuperação
A limpeza já utilizada por `apply_pending_restore`, `restore_private_on_start` e `sync_identity` passa a remover também o prefixo temporário FIN03B (inclui ITA03), sem modificar o plano persistido. Recuperação recusada por identidade incompatível não limpa nem publica estado. Recuperação aceita não recupera cópias, valores ou consentimentos financeiros antigos. Em caso de dataset indisponível após cópia, manter valores manuais exige decisão explícita e nova confirmação. Testes cobrem recuperação real via fluxo existente, identidade e AppTest de comparação global com campos preenchidos, orçamento francês real de referência e cenário incompleto. Comparação estática com ITA02 #374 mostra sobreposição apenas em italy_budget_ui.py: ITA02 ajusta textos/identificação de bilhetes e cobertura; ITA03 insere apoio e comparações. Não integrar branch não aprovada; validar novamente após merge do ITA02. CI deste HEAD pendente.
