# FIN19 — Hospedagem econômica e comparável para estadias de 30–50 noites

**Prompt de implementação — trabalho a executar.** Não repetir mecanicamente FIN15B/FIN16/FIN17. O objetivo é passar de pistas de mercado para referências comerciais integrais e comparáveis, especialmente nas cidades menores; uma localização só é de fato econômica quando hospedagem, acesso e custo dos deslocamentos são interpretados adequadamente.

## Escopo comum de pesquisa (aprovado em 17/12/2026)

- 15 bases de avaliação: Colmar, Sélestat, Strasbourg, Mulhouse, Metz, Saverne, Saint-Louis, Benfeld, Brumath, Rouffach, Barr, Châtenois, Haguenau, Thionville e Belfort.
- IDs: `colmar selestat strasbourg mulhouse metz saverne saint_louis benfeld brumath rouffach barr chatenois haguenau thionville belfort`.
- Cesta pública comum: `amsterdam basel belfort colmar freiburg haut_koenigsbourg interlaken lauterbrunnen obernai paris riquewihr strasbourg vianden`. Resolver aliases por `destination_identity`; Paris é obrigatório para a comparação, com referência preferencial de até 180 min por sentido, sem mudar a política REC10 ou vetar automaticamente lacunas.
- 195 células (15 × 13), 3 locais (Colmar, Strasbourg e Belfort), 192 relações não locais/384 direções. A cobertura bilateral é medida na relação não local; se a população mudar, congelar e explicar novo denominador, nunca comparar percentuais incompatíveis. Recorte sintético, não lista de desejos privada nem roteiro oficial.
- Baseline indicativo reproduzido em main `2f1986cbc68fd1ece23c0d0ad94beba923c5ed91` usando `evaluation_catalog`, `evaluation_projection_options`, `ux132_research_coverage_model` e REC08/LOG01D: 134/192 (69,8%) relações bilaterais utilizáveis de logística; 17/192 (8,9%) com referência indicativa de tarifa em ambos os sentidos. Reproduzir na main atual antes de qualquer coleta e reconciliar diferenças; esses números não são operação/checkout 2027.
- Candidatas menores integram a mesma pesquisa; não equiparar capacidade de avaliação a capacidade de adoção. Não promover automaticamente para TripPlan, excluir por dado ausente ou mudar ranking/pesos. Novas cidades fora da lista somente como fila exploratória justificada por evidência econômica e conectividade, sem alterar o denominador principal.

| Base | Bilateral logística / não locais | Bilateral preços / não locais |
|---|---:|---:|
| Colmar | 8/12 | 3/12 |
| Sélestat | 13/13 | 0/13 |
| Strasbourg | 12/12 | 5/12 |
| Mulhouse | 13/13 | 5/13 |
| Metz | 9/13 | 3/13 |
| Saverne | 13/13 | 0/13 |
| Saint-Louis | 10/13 | 0/13 |
| Benfeld | 8/13 | 0/13 |
| Brumath | 7/13 | 0/13 |
| Rouffach | 9/13 | 0/13 |
| Barr | 7/13 | 0/13 |
| Châtenois | 5/13 | 0/13 |
| Haguenau | 8/13 | 0/13 |
| Thionville | 6/13 | 0/13 |
| Belfort | 6/12 | 1/12 |
| Total | 134/192 | 17/192 |

## Escopo comercial e pesquisa

1. Reproduzir inventário com `data26a_housing_evidence_model`, `housing_finance_model`, `stay_financial_projection`, FIN15B e o acervo FIN16/FIN17. Em 17/12 a situação conhecida é de referências documentais, não cotação integral confirmada; reavaliar estado, identidades (inclusive aliases), janelas, condições e canais. Usar a fila e o template de cotação FIN17; não contabilizar anúncios repetidos como novos imóveis.
2. Comparar casal em apartamento inteiro privativo mobiliado, quarto separado, cozinha e banheiro privativos, internet instalada/ Wi-Fi, mobiliário/mesa e cadeiras suficientes aos dois simultaneamente; dois escritórios são opcionais, lavadora privativa desejável. Ergonomia/velocidade não comprovadas são pendências, inadequação explícita exclui. Não transferir imóvel de periferia/outro município para cidade-base. Registrar distância/tempo até estação e mercado quando fonte permitir, sem inventar acesso porta a porta.
3. Janela primária comum **23/09–11/11/2027 (49 noites)**, variante separada 50 noites até 12/11; sensibilidades 29/34/39/44/49 noites das rodadas anteriores podem ser reusadas se datas exatas equivalentes. Novas janelas de 30 e 40 noites devem ser comparadas separadamente, mesma entrada e ocupação. Não prorratear anúncio de outra data ou confundir mês civil, mensalidade mínima, 30 noites e total integral. Validar calendário, permanência mínima/máxima, direito/condições de locação temporária e preço para casal.
4. Meta desejada <€1.000 por 30 noites de despesa integral; teto de interesse €1.400/30 noites (49 noites: ~€1.633 e ~€2.287 respectivamente, apenas referências de comparação normalizada; o operador pode ter forma de cobrança diferente). Não descartar automaticamente oferta superior, documentar se não houver alternativa adequada demonstrada. Priorizar Benfeld, Brumath, Sélestat, Haguenau, Rouffach, Barr, Châtenois, Thionville, Belfort; mesma metodologia para todas as 15. Registrar pistas econômicas fora da lista para triagem, sem promover base ou adotar preços.
5. Usar Airbnb, Booking, Abritel, Gîtes de France, PAP Vacances, MorningCroissant e canais locais/operadores institucionais idôneos, conforme adequação e termos. Reusar FIN17: priorizar mecanismos legítimos de checkout datado e tarifários diretos aplicáveis; se não houver informação pública, preparar fila de proposta por operador (sem enviar contato até aprovação). Não repetir buscas em páginas bloqueadas sem estratégia nova, não gastar créditos de API indiscriminadamente nem criar contas.
6. Para cada propriedade, preservar identidade, URL, evidência da janela, ocupação, valores e forma de cobrança, encargos obrigatórios (utilidades, limpeza, tributo, comissão, serviços), itens incluídos, caução separada/reembolsável, condições cancelamento/pagamento e trabalho remoto; distinguir preço de anúncio residencial, oferta turística, display parcial, tarifário aplicável, proposta escrita integral e checkout datado. Não agregar mínimos de imóveis/canais diferentes; não inventar descontos ou disponibilidade.
7. Consolidar faixas somente em grupos de condições comparáveis, informar amostras físicas e operadores independentes, dispersão e limitações de n pequeno; buscar várias alternativas independentes onde possível, sem transformar uma quota artificial em critério de suficiência. Classificar abaixo da meta, dentro do teto, acima e inconclusivo; ausência não significa que cidade é cara. Usar FIN02/FIN08/FIN15B e REC08; preservar precedência, caução fora da despesa, adoção explícita. Candidatas ainda sob restrição de capacidade podem aprofundar avaliação sem alterar o plano oficial.

## Critérios de aceite
- Todas as 15 bases têm ficha comparativa, janela/ocupação idênticas na matriz, fonte e status de custo e aptidão. Meta: preço integral verificável e condições claras, com amostras independentes suficientes para comparação onde o mercado permitir. Relatar explicitamente cidades sem imóvel demonstrado abaixo de €1.000 ou €1.400, sem alegar inexistência.
- Medir cobertura por cidade de referências, tarifas compatíveis, cotação integral, condições de trabalho, custo total e amostras por faixa; não usar mera contagem de leads como aceite comercial. Sem respostas/checkout quando exigidos, registrar gate bloqueado, parecer técnico parcial e solicitar decisão sem promover preços contextuais.
- Testar duração, data exata, moeda, taxas já incluídas, depósito, unidade/ocupação, aliases, condições conflitantes, ambiguidades, preservação do ledger e plano privado. Se houver nova referência válida, demonstrar consumo pelo comparador existente e ausência de adoção automática.
- Entregar tabela de alternativas por cidade, shortlist documentada e condicionantes, estratégia de próximos contatos não enviados e limitações residuais. Sem duplicar FIN17; se pesquisa pública saturada, mudar de canal ou suspender explicitamente até evidência comercial nova.
## Complemento da revisão integrada

- Antes de nova coleta, reconciliar FIN15B/FIN16/FIN17 por identidade física e janela; registrar motivos de descarte ou bloqueio (duração, ocupação, encargos, aptidão, canal, disponibilidade não demonstrada), distinguindo inadequação comprovada de informação ausente. Reusar `planning_housing_groups` e `housing_sample_sensitivity` quando aplicáveis; reportar sensibilidade por identidade e escopo, sem transformar leads ou amostras pequenas em estimativa representativa.

## Regras de execução e entrega

- Ler `AGENTS.md`, [contrato de pesquisa](../RESEARCH_CONTRACT.md), [planejamento](../PLANNING_CONTRACT.md), [logística](../LOGISTICS_CONTRACT.md) e [política habitual](../POLITICA_CONECTIVIDADE_HABITUAL.md); para valores, [contrato financeiro](../FINANCIAL_CONTRACT.md). Código e testes vigentes prevalecem. Reusar produtores/validadores/consumidores; não criar motor, armazenamento ou painel paralelo.
- Atualizar branch a partir de main; revisar alterações concorrentes (incluindo #497 e #500 se ainda abertos) sem empilhar branches. Trabalhar em lotes de tamanho razoável com progresso e revisão de evidência; reaproveitar acervo e fontes oficiais antes de gastar créditos; sem nova API paga, login, contato externo, pagamento/reserva ou dados pessoais sem autorização. Respeitar termos/licenças e rate limits, não tentar contornar bloqueios.
- Registrar fonte/URL exata, consulta, validade, escopo, unidade, identidade, moeda, método e limitações; preservar registros e hashes disponíveis antes de admitir. Ausência/bloqueio/incompatibilidade não é zero, inexistência, tarifa alta ou evidência utilizável. Não fabricar amostras para obter cobertura.
- Separar catálogo público de estado/plano/cotações privados; não ler ou publicar dados privados nem alterar roteiro ativo, adoções, ranking, orçamento salvo ou hipóteses do mantenedor. Dados de referência sustentam simulações; não implicam adoção, disponibilidade ou contratação.
- Medir baseline/delta por base e destino no mesmo universo, candidatos/admitidos/rejeitados, lacunas e materialidade. Meta é orientativa; se não atingir, explicar bloqueios, próxima evidência e suficiência real por cidade; não rebaixar gates. Relatório compacto e reproduzível, não inventário permanente duplicado.
- Testar contratos relevantes, regressão de seleção/paridade dos dados anteriores, casos negativos e reconciliação do consumidor real (fixtures sintéticas); executar validação/CI padrão e QA visual apenas se mudar apresentação. Review formal de código e dados/fontes no HEAD final, corrigir e revalidar. Não mergear sem autorização do mantenedor. No fechamento, consolidar decisões duráveis nos contratos existentes e tratar este prompt como especificação histórica, seguindo a política DOC02.
