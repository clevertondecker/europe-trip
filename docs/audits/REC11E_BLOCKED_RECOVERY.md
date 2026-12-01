# REC11E — recuperação direcionada de evidências bloqueadas

Atue como Staff Software Engineer e pesquisador de logística ferroviária. Parta do REC11D (#310), sem depender de alterações não aprovadas na main. O objetivo é melhorar a escolha das cidades-base por meio de recuperação efetiva de evidências, não elaborar outro motor.

1. Reproduza a baseline DATA39A + REC11D usando o motor real. Audite os pares disputed, inconclusive e partial da cesta de 34 bases × 11 destinos. Priorize confirmações pendentes, capturas não reproduzidas, modalidade/estação ambígua e jornadas parciais; não misture unknown com esses bloqueios.
2. Pesquise fontes atuais oficiais (operadores/GTFS) e, se necessário, fontes secundárias verificáveis. Compare datas, endpoints, serviços, modalidade, duração, esperas, mínimo versus média versus amostra. Para conflitos, mantenha o histórico e registre uma nova observação; nunca transforme coincidência de minutos em corroboração. Não invente dados, não some segmentos isolados e não declare retorno ou 2027 confirmado.
3. Admita somente registros que atendam aos contratos REC06/REC10 existentes. Uma nova tabela oficial com mínimo explicitamente publicado e amostra integral pode substituir uma referência em cache sem alegar que a antiga foi reproduzida. Uma amostra oficial não exige uma segunda fonte quando o contrato existente não a exige. Não desative crosscheck pendente, nem contorne divergências de modalidade ou estações. Não altere critérios, pesos, thresholds, UI, orçamento ou rankings. Não crie nova arquitetura.
4. Mantenha um manifesto pequeno com resultado por par, URL, data de leitura, motivo e evidência necessária. Não duplique registros canônicos ou grandes snapshots. Distinga fonte aberta, resultado indexado e falha de acesso. Separe pesquisas não realizadas de pesquisas inconclusivas.
5. Compare projeções reais antes/depois, conjuntos documentados e utilizáveis, cobertura ponderada, proximidade, imperdíveis e categoria por base. Verifique que somente os pares admitidos mudam e que não há perdas. Mantenha auditorias históricas isoladas da evolução dos dados live.
6. Meta de pesquisa: +14 pares (241→255), não requisito de aprovação. Informe ganhos reais e lacunas restantes; não afrouxe critérios para atingi-la. Entregue testes, documentação, PR separado, CI e parecer de merge; não mergear antes de validação.

## Resultado da rodada

Ver manifesto `rec11e_blocked_recovery_2026_11.json`. As duas novas tabelas oficiais da SNCF de 01/12/2026 substituem apenas observações em cache para Annecy→Strasbourg (385 min) e Annecy→Basel SBB (282 min). A amostra até Basel possui conexão publicada curta de quatro minutos; não afirmar robustez operacional. Os registros antigos permanecem na baseline congelada. A promoção é de mínimo publicado datado, não serviço exato corroborado. Nível diagnóstico C, como nas demais referências oficiais de mínimo.

Resultados esperados, sujeitos à pipeline REC11E (REC11D já aprovado e mergeado): 252 documentados (já eram documentados), 243 utilizáveis (+2), de 374. Esta primeira rodada não conclui a meta de 14. Os 20 demais pares passaram por consulta, reabertura ou tentativa de acesso documentada, sem evidência suficiente para promoção. A referência de 14 recuperações não foi atingida. Não se trata de ausência de transporte; faltam dados equivalentes e completos. A distribuição após REC11D foi confirmada: 11 disputados, 9 inconclusivos, 2 parciais. As duas admissões são dos disputados; expectativa de 9 disputados, 9 inconclusivos, 2 parciais e 111 unknown. 

## Review técnico

- Reabertura das fontes oficiais confirmou ambas as tabelas de 01/12/2026, inclusive horários e identidades dos serviços. Não confundir a data da amostra com a data de leitura.
- Não alterar o REC10 ou aliviar a confirmação pendente de mínimos secundários. Kehl→Interlaken Ost exemplifica a diferença entre mínimo genérico e opção datada; Lille→Haut-Koenigsbourg e Mulhouse→Vianden exemplificam endpoints incompletos mesmo quando o título da página nomeia o destino.
- O manifesto registra o tipo de acesso e o motivo por par, sem armazenar os registros antigos duplicados. A baseline DATA39A e a contribuição REC11D permanecem separadas; o teste exige que os 22 bloqueios sejam exatamente os do motor anterior.
- Nenhuma alteração de runtime ou novo módulo; o teste de impacto compara o overlay anterior e live com o motor canônico, inclusive Paris imperdível. CI final necessário para confirmar o ganho e detectar regressões.
