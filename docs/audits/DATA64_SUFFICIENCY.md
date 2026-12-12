# DATA64 — Diagnóstico inicial pós-DATA63

Fonte: artefato DATA63 16641192041, after.json SHA256 0f406046f3d0cb4b5e0df1e63263f84ae956b6771d5389b74c03620d390736ae (verificado no ZIP recuperado). A reprodução na main pós-UX139 é gate do novo workflow. Nenhuma nova coleta ou admissão.

| Base | Bilateral | <=60 | <=90 | <=120 | <=180 | Paris ida/retorno (min) |
|---|---:|---:|---:|---:|---:|---|
| Strasbourg | 42/58 | 9 | 14 | 22 | 26 | 103/105 |
| Colmar | 33/58 | 6 | 12 | 18 | 24 | 139/145 |
| Sélestat | 32/58 | 8 | 13 | 16 | 22 | 134/166 |
| Metz | 37/58 | 3 | 9 | 17 | 22 | 83/90 |
| Mulhouse | 37/58 | 6 | 11 | 14 | 23 | 162/179 |
| Saverne | 30/58 | 3 | 7 | 12 | 16 | 137/165 |
| Saint-Louis | 28/58 | 6 | 8 | 13 | 23 | 185/217 |

Cada faixa exige referências utilizáveis independentes em ambas as direções, com ambos os tempos <= limite. Isso não confirma um bate-volta no mesmo dia; amostras, mínimos e opções integrais têm semânticas diferentes.

Sensibilidade inicial <=90 min: Strasbourg 14–16; Colmar 12–18; Sélestat 13–35; Metz 9–15; Mulhouse 11–14; Saverne 7–32; Saint-Louis 8–31. Extremo superior é apenas cenário matemático (todos os sentidos faltantes qualificam, tempos existentes fixos), não previsão. Assim, não afirmar ranking robusto nem completar todas as lacunas. Três hipóteses com direção oposta conhecida <=90 min no recorte: Colmar→Riquewihr 28 min (retorno faltante), Strasbourg→Stuttgart 87 min (retorno faltante), Arlon→Metz 76 min (ida Metz→Arlon faltante). Avaliar <=120, Paris e cesta comum pelo relatório automatizado antes de indicar pesquisa focal. Saint-Louis↔Paris não atende três horas nas referências atuais; decisão DATA63 preservada. O resultado final depende da reprodução, revisão e análise dos alvos do workflow.

Política: sem consultas externas nesta fase; nenhum dado de transporte ou recomendador alterado. A auditoria usa cenário público de bases, não a lista privada selecionada, e não confirma disponibilidade 2027.

## Parecer de suficiência e decisões sobre lacunas

A execução 49035373192 (HEAD 19c5181, artefato 16643230798, ZIP SHA256 db46b64f3f46e849ee5f75286acf39ca3fef115b762b8646e63eb67cb7b21de0) reproduziu 2.006 pares, dos quais 1.972 não locais; 1.027 idas, 712 retornos e 586 bilaterais. Seis testes passaram. O relatório current.json tem SHA256 0f406046f3d0cb4b5e0df1e63263f84ae956b6771d5389b74c03620d390736ae; sufficiency.json inicial tem SHA256 2549a86c56a2b64d667b8f8433444880b5471b1d38514375f76b2e10192eeed1. Este snapshot precede o reforço da proveniência das janelas; não usar suas janelas como parecer final.

### Comparações de sensibilidade e cesta comum

São 21 duplas. Os intervalos condicionais se sobrepõem em 21/21 a 90 e 180 min, 20/21 a 60 e 120 min. As únicas separações são Strasbourg (9–10) vs Metz (3–8) a 60 min e Strasbourg (22–24) vs Mulhouse (14–19) a 120 min, condicionadas a tempos selecionados fixos. A tabela usa somente a interseção de destinos não locais com ambas as direções qualificadas em ambas as bases; os denominadores variam por dupla. Os valores são contagens documentais esquerda:direita, não posições no ranking.

| Dupla | Cesta comum | <=60 | <=90 | <=120 | <=180 |
|---|---:|---:|---:|---:|---:|
| Sélestat / Saverne | 27 | 7:2 | 12:6 | 15:11 | 19:15 |
| Sélestat / Saint-Louis | 25 | 7:5 | 11:7 | 14:12 | 20:21 |
| Sélestat / Colmar | 25 | 6:5 | 10:11 | 13:17 | 18:20 |
| Sélestat / Strasbourg | 29 | 7:8 | 12:12 | 15:17 | 20:21 |
| Sélestat / Mulhouse | 29 | 7:5 | 12:10 | 15:13 | 20:21 |
| Sélestat / Metz | 23 | 7:1 | 11:5 | 13:11 | 17:15 |
| Saverne / Saint-Louis | 23 | 3:6 | 7:8 | 11:12 | 14:19 |
| Saverne / Colmar | 25 | 3:6 | 6:11 | 11:17 | 14:19 |
| Saverne / Strasbourg | 28 | 2:8 | 6:12 | 11:18 | 15:21 |
| Saverne / Mulhouse | 27 | 3:6 | 6:10 | 11:13 | 15:21 |
| Saverne / Metz | 23 | 3:1 | 6:5 | 11:11 | 13:15 |
| Saint-Louis / Colmar | 24 | 5:5 | 7:11 | 11:17 | 19:21 |
| Saint-Louis / Strasbourg | 25 | 6:9 | 7:12 | 12:17 | 20:21 |
| Saint-Louis / Mulhouse | 25 | 5:5 | 7:10 | 12:13 | 20:20 |
| Saint-Louis / Metz | 22 | 5:1 | 7:5 | 10:12 | 17:15 |
| Colmar / Strasbourg | 31 | 5:8 | 11:13 | 17:20 | 23:23 |
| Colmar / Mulhouse | 27 | 5:5 | 11:10 | 17:13 | 21:20 |
| Colmar / Metz | 30 | 6:3 | 10:7 | 15:14 | 21:19 |
| Strasbourg / Mulhouse | 35 | 9:6 | 12:10 | 19:13 | 22:22 |
| Strasbourg / Metz | 34 | 8:3 | 13:9 | 19:15 | 21:20 |
| Mulhouse / Metz | 28 | 6:2 | 11:6 | 13:12 | 18:16 |

Não confundir ausência de separação com igualdade das cidades. Sélestat/Strasbourg empatam em 90 min na cesta comum, embora a cobertura total seja desigual. Colmar tem vantagem documental em 120 min sobre Sélestat, mas não se estabelece superioridade pessoal. Resultados não incorporam moradia, custo, prioridades ou acessos porta a porta.

### Seis decisões focalizadas

| Direção | Estado | Contraparte | Revisão do acervo | Decisão |
|---|---|---:|---|---|
| Riquewihr → Colmar | gap | 28 min | DATA63 residual registra Fluo 816, 12/12, Riquewihr Poste 15:19 → Colmar Gare SNCF 15:51, 32 min. É candidato documental sem calendário regular preservado, não registro admitido. | Prioridade se Colmar e Riquewihr estiverem na cesta: recuperar tabela oficial, dia regular e permissão de embarque/desembarque; não inferir retorno da ida. |
| Metz → Arlon | inconclusivo | 76 min | DATA26C preserva resumo 81/95 min e índice 79/93 min; reprodução divergente, sem pernas, estações reconciliadas ou calendário. Não há REC06 para o par. | Reconciliar observação ferroviária datada com estações exatas se Arlon for desejada; não admitir um resumo conflitante nem repetir índices. |
| Stuttgart → Strasbourg | gap | 87 min | Ida SNCF Connect de 15/11, 87 min; retorno não tem referência selecionada nem REC06, nem trecho Stuttgart→Karlsruhe retido no REC06. | Adiar até Stuttgart entrar na cesta; então procurar serviço completo no sentido correto, sem inverter a ida. |
| Beaune → Mulhouse | gap | 94 min | Ida SNCF Connect de 18/11 por cidade; DATA62 retém Beaune→Dijon 16:56–17:14 em 20/12, sem continuação Dijon→Mulhouse no REC06. | Adiar até Beaune ser desejada; reusar trecho apenas com continuação da mesma data, estação e margem verificadas, ou opção integral. |
| Haut-Koenigsbourg → Colmar | gap | 101 min | Ida integral Rome2Rio de 28/11, L500 sazonal. Retorno Château→Sélestat 15:35–16:05 em 20/12 retido, mais composição a Saint-Louis; não há Sélestat→Colmar no REC06 para ligar os dois. | Prioridade se castelo e Colmar estiverem na cesta: verificar parada, calendário sazonal e continuidade TER com margem; não somar referências independentes. |
| Besançon → Mulhouse | gap | 115 min | Ida SNCF Connect de 18/11 por cidade; Besançon Viotte→Belfort-Ville 07:14–08:24 em 30/11 (segunda), sem Belfort→Mulhouse no REC06. | Adiar até Besançon entrar na cesta; investigar fim de semana, estação Viotte/TGV e opção completa, sem colar dias diferentes. |

Reuso limitado às referências efetivamente localizadas no catálogo REC06 e no snapshot canônico; não é inventário exaustivo de todas as fontes externas. Nenhum dos seis pares está pronto para admissão. Cada direção pode acrescentar no máximo um destino bilateral à base indicada no cenário; em <=90 min os três primeiros podem acrescentar até 1 cada, enquanto os demais já têm contraparte >90. A <=120 min o ganho máximo conjunto seria Colmar +2, Strasbourg +1, Mulhouse +2 e Metz +1, mantendo tempos existentes fixos. Não resolve os grandes intervalos de Sélestat, Saverne e Saint-Louis e não altera as duas separações demonstradas acima. Por isso não iniciar consultas externas sem uma cesta explícita de destinos relevantes. As lacunas de duas direções desconhecidas não estão cobertas por esse filtro e ainda podem alterar a decisão.

### Parecer condicional

**Encerrar coleta ampla e manter pesquisa focal condicionada à cesta real.** Dados suficientes para triagem comparativa inicial e exclusão de hipóteses incompatíveis com referências atuais, não para afirmar ranking pessoal robusto ou completude de bate-voltas. Paris: seis das sete bases têm ambas as referências <=180; Saint-Louis (185/217) não atende e não houve hipótese nova para reabrir o DATA63. Recomendar comparação na cesta efetivamente desejada e nos custos, sem alterar pesos. Se uma lacuna de destino desejado mudar a comparação ou condição obrigatória, executar investigação única delimitada. Horários reais, calendário, conexões, acessos e custos deverão ser verificados nas datas de 2027. O critério de janela nominal de 4 h é editorial, não garantia de passeio, e deve ser separado de duração curta (<=120 min por sentido). Nenhuma nova coleta ou promoção foi realizada.

### Reprodução durável

O baseline DATA63 foi recuperado e conferido, incluindo hash do ZIP e do after.json. A assinatura canônica de todos os pares (ordenados por base/destino, estado de ida/retorno e minutos selecionados, JSON compacto) é SHA256 95a942f360a29cb0baa6c0500286920c8651ff7e3c4a0ff7e9a4faaf836c58d6. A CI passa a reproduzir o snapshot a partir do commit imutável 0517025379f99930e20cefb725204c672c4dc870, comparar as duas projeções e exigir esse hash. Não depende da disponibilidade futura do ZIP. Reprodução offline com as dependências instaladas e os dois checkouts: `python -m ux132_research_coverage_model > current.json` no checkout atual e o mesmo comando no checkout DATA63 gerando reference.json, depois `python -m tools.data64_sufficiency current.json --reference reference.json --expected-signature 95a942f360a29cb0baa6c0500286920c8651ff7e3c4a0ff7e9a4faaf836c58d6 --live-provenance`. Uma alteração de assinatura exige reconciliação explícita, não atualização automática do hash. Preservar relatórios originais como snapshots históricos. O reforço de proveniência usa selected_duration da projeção canônica, não simples igualdade entre URL e duração.
