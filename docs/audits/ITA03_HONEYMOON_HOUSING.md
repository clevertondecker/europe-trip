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
