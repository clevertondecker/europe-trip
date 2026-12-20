# LOG04 — Lacunas de conectividade e bate-voltas realmente utilizáveis

**Prompt de implementação — trabalho a executar.** Atue como engenheiro de dados de transporte. Aumentar suficiência para escolher base e planejar os passeios em fins de semana, não construir roteador novo nem rediscutir o ranking.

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

## Estratégia e execução

1. Reproduzir cobertura via `ux132_research_coverage_model.build_coverage_view` com `evaluation_catalog` e `evaluation_projection_options`. Reusar DATA64, BASE04E, REC06 e DATA51C3/REC12C. Separar a classificação dos sentidos (utilizável ferroviário/integral, inconclusivo, lacuna, não avaliado, local) e par bilateral. Comparar intervalos <=60/90/120/180 min por sentido (em ambos), sem confundir com possibilidade de retorno no mesmo dia.
2. Priorizar lacunas que possam mudar a decisão das cidades menores e a cesta desejada: Paris (<=3h como requisito de preferência explícito, sinalizar se só uma direção conhecida), destinos até 60–120 minutos, últimos retornos de vilas/castelos e conexões internacionais materialmente relevantes. Exemplo inicial: Colmar/Riquewihr, Colmar/Haut-Koenigsbourg, Metz/Vianden e lacunas das sete cidades menores com pior cobertura, verificadas novamente na baseline. Não presumir que falta no consumidor significa falta na fonte: recuperar acervo e resolver conflitos antes de buscar.
3. Usar Transitous/GTFS e operadores oficiais conforme política habitual. Consultar semana nominal representativa (fim de semana é foco; sábado e domingo independentemente, dias úteis quando influenciam férias, instalação ou caso concreto). Não consultar sistematicamente avisos temporários irrelevantes nem repetir todas 39×68 relações. Amostrar ida diurna, retorno de fim da tarde/noite, frequência/calendário nominal, trocas, pontos de acesso, terminal e conexão física. Guardar datas/horários e fontes de cada sentido; nunca reverter ida, colar dias incompatíveis ou promover horário de serviço excepcional. Sem cobertura de calendário, classificar pendente.
4. Qualificar serviço/itinerário com contratos existentes (REC11, BASE04E, LOG), preservar composição por fonte, identidade e relógios, margem de troca, permissões e data. Intervalos e transferências incertas ficam explícitos. Feeder local essencial (bus Fluo, conexão de vilas, estações reais) deve ser investigado quando faz diferença; distinguir ida/retorno documental vs caminho compatível no mesmo dia. Preferir janelas úteis que deixem pelo menos 4h no destino como objetivo editorial DATA64, não garantia nem veto automático para destinos próximos/visitas curtas. Mostrar tempo disponível, último retorno identificável, conexões, calendário e lacunas de porta a porta; sem afirmar operação 2027. 
5. Admitir somente evidência revisada nos catálogos/overlays existentes; conservar paridade das 34 bases não afetadas e capacidade das cinco candidatas BASE04D. Reutilizar DATA64/LOG03 e mecanismos do comparador para revisar a cobertura, sem novo UI nem peso oculto. Não alterar classificação REC10, wishlist, seleção de base, agrupamentos ou agendamento (PRs históricos #365/#367 não são pré-requisitos).
6. Entregar corredores, sentidos e amostras revisados para FIN18/FIN20; valores de tarifa são de FIN18, não abrir produtor paralelo. Se houver candidata com preço atraente mas falta Paris ou retorno de destinos-chave, manter em triagem e sinalizar condição; cidade não perde competitividade por dado faltante.

## Critérios de aceite
- Meta **>=95% (183/192)** de relações não locais bilaterais utilizáveis, com caveat de metas aspiracionais e registro de casos inviáveis/indeterminados; cobertura não é frequência, janela de visita, nem operação futura.
- Relatório por cidade/destino com números em cada faixa de duração, Paris em ida/retorno, dados faltantes, janelas nominais de domingo/sábado separadas, retorno compatível e tempo útil, inclusive para destinos de vila e transfronteiriços. Não atribuir viagem viável ao grupo com sentidos em datas incompatíveis.
- Evidência original e amostras/conflitos/rejeições preservados; testar identidade e alias de estação, dia/calendário, permissão, direção, margem de troca, referência mínima vs opção integral, local, lacunas sem inferência, paridade das referências não alteradas, nenhuma alteração em plano privado. Reexecutar diagnóstico e validar consumidor existente.
- Se alvo não atingível com fontes legítimas, entregar explicação por corredor, benefício marginal de nova coleta, e decisão de continuidade; não inventar serviço nem rebaixar o requisito de evidência.
## Complemento da revisão integrada

- No handoff para FIN18/FIN20, referenciar a opção efetivamente selecionada em cada sentido, identidade de estação/terminal, operador/serviço quando documentado, data/calendário, conexões e fonte original. Reusar `return_reference` e `direction_counts`; cobertura bilateral não certifica retorno no mesmo dia nem compatibilidade tarifária. Identidade de serviço ausente permanece limitação, sem fabricar identificador ou novo catálogo.

## Regras de execução e entrega

- Ler `AGENTS.md`, [contrato de pesquisa](../RESEARCH_CONTRACT.md), [planejamento](../PLANNING_CONTRACT.md), [logística](../LOGISTICS_CONTRACT.md) e [política habitual](../POLITICA_CONECTIVIDADE_HABITUAL.md); para valores, [contrato financeiro](../FINANCIAL_CONTRACT.md). Código e testes vigentes prevalecem. Reusar produtores/validadores/consumidores; não criar motor, armazenamento ou painel paralelo.
- Atualizar branch a partir de main; revisar alterações concorrentes (incluindo #497 e #500 se ainda abertos) sem empilhar branches. Trabalhar em lotes de tamanho razoável com progresso e revisão de evidência; reaproveitar acervo e fontes oficiais antes de gastar créditos; sem nova API paga, login, contato externo, pagamento/reserva ou dados pessoais sem autorização. Respeitar termos/licenças e rate limits, não tentar contornar bloqueios.
- Registrar fonte/URL exata, consulta, validade, escopo, unidade, identidade, moeda, método e limitações; preservar registros e hashes disponíveis antes de admitir. Ausência/bloqueio/incompatibilidade não é zero, inexistência, tarifa alta ou evidência utilizável. Não fabricar amostras para obter cobertura.
- Separar catálogo público de estado/plano/cotações privados; não ler ou publicar dados privados nem alterar roteiro ativo, adoções, ranking, orçamento salvo ou hipóteses do mantenedor. Dados de referência sustentam simulações; não implicam adoção, disponibilidade ou contratação.
- Medir baseline/delta por base e destino no mesmo universo, candidatos/admitidos/rejeitados, lacunas e materialidade. Meta é orientativa; se não atingir, explicar bloqueios, próxima evidência e suficiência real por cidade; não rebaixar gates. Relatório compacto e reproduzível, não inventário permanente duplicado.
- Testar contratos relevantes, regressão de seleção/paridade dos dados anteriores, casos negativos e reconciliação do consumidor real (fixtures sintéticas); executar validação/CI padrão e QA visual apenas se mudar apresentação. Review formal de código e dados/fontes no HEAD final, corrigir e revalidar. Não mergear sem autorização do mantenedor. No fechamento, consolidar decisões duráveis nos contratos existentes e tratar este prompt como especificação histórica, seguindo a política DOC02.
