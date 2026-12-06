# DATA49B — Piloto Strasbourg + Obernai
Pesquisa documental consultada em 05/12/2026 (horário Brasil). Data da tabela: domingo 06/12/2026. Não são horários de 2027, mínimos globais, média ou confirmação de circulação. Fonte SNCF Connect; usar nomes de estações exatamente como exibidos nas linhas de itinerário, não equiparar a outras paradas. 

## Amostras verificadas nesta rodada
Cada linha corresponde a um itinerário ferroviário completo publicado para a direção indicada, não à soma manual de segmentos. Todas são TER; as durações incluem a troca quando existente. URLs dinâmicas podem mudar de data; não confundir data da busca com data do cabeçalho. As consultas na mesma página também mostraram capturas de dias distintos; foram excluídas do conjunto dominical.

| Origem | Destino | Partida | Chegada | Min | Serviço | Troca | Fonte |
|---|---|---|---|---:|---|---|---|
| Strasbourg | Obernai | 07:00 | 07:29 | 29 | 31770 | direta | https://www.sncf-connect.com/train/horaires/strasbourg/obernai |
| Obernai | Strasbourg | 15:54 | 16:24 | 30 | 31781 | direta | https://www.sncf-connect.com/train/horaires/obernai/strasbourg |
| Mulhouse | Strasbourg | 06:45 | 07:39 | 54 | 96206 | direta | https://www.sncf-connect.com/fr-be/train/horaires/mulhouse/strasbourg |
| Strasbourg | Mulhouse | 07:51 | 08:44 | 53 | 96209 | direta | https://www.sncf-connect.com/fr-lu/train/horaires/strasbourg/mulhouse |
| Mulhouse | Obernai | 06:45 | 07:53 | 68 | 96206 / 31771 | Sélestat 5 min | https://www.sncf-connect.com/train/trajet/mulhouse/obernai |
| Colmar | Strasbourg | 07:06 | 07:39 | 33 | 96206 | direta | https://www.sncf-connect.com/fr-lu/train/horaires/colmar/strasbourg |
| Strasbourg | Colmar | 07:51 | 08:21 | 30 | 96209 | direta | https://www.sncf-connect.com/fr-lu/train/horaires/strasbourg/colmar |
| Colmar | Obernai | 07:06 | 07:53 | 47 | 96206 / 31771 | Sélestat 5 min | https://www.sncf-connect.com/train/horaires/colmar/obernai |

Localizadores: Strasbourg→Obernai L21–34; Obernai→Strasbourg L21–24 e L94–102; Mulhouse→Strasbourg L21–31; Strasbourg→Mulhouse L21–24 e L47–52; Mulhouse→Obernai cabeçalho e primeira linha da captura de busca (6h45–7h53; consulta aberta anterior devolveu 24/11, não misturar); Colmar→Strasbourg L21–30; Strasbourg→Colmar L21–24 e L41–45; Colmar→Obernai L21–38. São oito pares, não oito observações independentes: compartilham trens 96206, 96209 e 31771.

## Referências já registradas em DATA49A
Obernai→Mulhouse 19:31–20:44 (73 min), Obernai→Colmar 19:31–20:21 (50 min), TER 31786/96239, conexão 7 min Sélestat, domingo 06/12. Ver docs/audits/DATA49A_DIRECTED_RETURNS.md. **Não revalidadas para a mesma data nesta rodada**: as páginas abertas exibiram segunda-feira 07/12, embora resultados da busca mencionassem domingo. Não tratar como novas admissões.

## Gate por base
| Base | Pares não locais necessários | Verificados nesta rodada | Contexto anterior não revalidado | Comparação admitida |
|---|---:|---:|---:|---|
| Mulhouse | 6 | 5 | 1 | Não |
| Colmar | 6 | 5 | 1 | Não |
| Strasbourg | 2 | 2 | 0 | Não; mobilidade local não modelada |

Para Mulhouse e Colmar, comparar duas saídas individuais com uma saída agrupada (4 vs 3 trechos direcionais, mesmos dois destinos); testar ordem inversa separadamente. Para Strasbourg, a própria base integra o grupo; não supor zero no acesso local e não anunciar duas saídas intermunicipais. Não escolher vencedor ou somar valores destas amostras: não foi comprovada compatibilidade das janelas de visita, dos endpoints com referências selecionadas da matriz, nem contrato de duração indicativa. As amostras de manhã do retorno Strasbourg→base não representam um retorno após a visita. As trocas de cinco minutos são publicadas, mas requerem validação de transferência antes de qualquer afirmação operacional.

## Revisão de integração
Na main 41cc991, _directed_reference prioriza _candidate_reference/REC11, não sobrepõe célula rejeitada; recover_directed_references exige selected_duration.qualified, minutos positivos e URL HTTPS, sem atribuir REC11. CORRIDOR_SAMPLES não é evidência qualificada, e o retorno contextual não autoriza novo total. Portanto, esta rodada publica documentação, não modifica modelo, dados ou testes. Próximo passo: obter retornos de domingo e amostras de fim de visita de ambos sentidos, conferir identidades/escopo nos contratos de projeção e transferência. Se houver incompatibilidade persistente, procurar uma fonte estável e comparável, não ampliar CORRIDOR_SAMPLES indiscriminadamente. D2 segue condicionada ao gate; zero novas hipóteses qualificadas demonstradas.

## Rodada 2 — Revalidação de retornos e contrato de transferência (05/12/2026)
- As páginas diretas SNCF Connect Obernai→Colmar e Obernai→Mulhouse abriram com cabeçalho de segunda-feira 07/12/2026 (L21–24); o índice ainda exibia domingo 06/12. Rejeitada a mistura de capturas. Não declarar os dois itinerários completos revalidados.
- Fonte oficial alternativa https://www.sncf-connect.com/fr-be/train/horaires/strasbourg/selestat (cabeçalho domingo 06/12, L21–24, L365–380, L397–400) confirma TER 31786 com passagem em Obernai 19:29 e chegada Sélestat 20:04; TER 96239 chega Sélestat 20:09. Fonte https://www.sncf-connect.com/fr-lu/train/horaires/strasbourg/mulhouse (mesma data L21–24, L178–183) confirma 96239 com passagem Sélestat 20:09, chegada Colmar 20:21 e Mulhouse 20:44. A passagem em Obernai não confirma sua partida 19:31; a diferença entre os dois horários exibidos em Sélestat é 5 min, não a conexão publicada de 7 min no registro anterior. Pode ser distinção chegada/partida, mas não há evidência suficiente para resolver. Não corrigir por inferência nem promover contexto. O serviço completo anterior permanece histórico, sujeito à revalidação.
- A mesma tabela dominical Strasbourg→Mulhouse confirma retorno após visita: 18:51→19:44 (96235, Colmar 19:21) e 19:51→20:44 (96239, Colmar 20:21); ambas diretas. A tabela Strasbourg→Obernai https://www.sncf-connect.com/train/horaires/strasbourg/obernai (domingo 06/12, L21–24, L60–85) confirma alternativas diretas 11:00→11:29 e 12:00→12:29. Colmar→Obernai https://www.sncf-connect.com/train/horaires/colmar/obernai (domingo, L21–38, L65–76) confirma 07:06→07:53 com troca publicada 5 min em Sélestat e 10:06→11:29 com troca 21 min em Strasbourg. São amostras adicionais, não um calendário nem novas admissões.
- Pistas oficiais para fonte estável: TER Grand Est A07 (https://www.ter.sncf.com/grand-est/trajet-strasbourg-obernai) e A02a (https://www.ter.sncf.com/grand-est/trajet-strasbourg-selestat). Links para fichas redirecionaram a página móvel indisponível no ambiente; nenhuma grade PDF foi admitida nesta rodada.

### Gate de contrato
Na main, rail_temporal_contract.normalize_service_instants exige offsets explícitos para instantes operacionais; rail_transfer_contract.normalize_transfers(require_details=True) exige identidade de estação, URL e instantes detalhados para cada conexão. validate_transfer_chain verifica ordenação temporal e identidade, mas não certifica por si só tempo mínimo de conexão nem acesso às visitas. As tabelas coletadas fornecem relógios locais; não inventar offset, station_id ou horário de partida da conexão. A amostra de 5/7 min permanece não resolvida. Ausência de qualificação REC11/selected_duration também impede reaproveitar como referência comparável por conveniência. Nenhuma alteração em modelo, testes, ranking ou orçamento. Próximo piloto: obter ficha estável A07/A02a ou itinerário oficial datado completo com horários distintos de chegada/partida; testar alternativa com conexão mais longa. Se indisponível, avançar a Colmar–Riquewihr como pesquisa paralela sem afrouxar o gate.


## Rodada 5 — Reconsulta dirigida de domingo (06/12/2026)
A captura textual indexada da própria SNCF Connect https://www.sncf-connect.com/train/horaires/obernai/mulhouse contém cabeçalho explícito domingo 06/12/2026 e o detalhe integral das conexões abaixo. A abertura direta da URL nesta mesma consulta retornou segunda-feira 07/12/2026; portanto é uma corroboração da captura dominical, não revalidação direta reproduzível do horário de domingo. Não confundir chegada e partida em Sélestat: a captura dominical explicita 20:04 chegada e 20:11 partida, conexão 7 min, coerente com a diferença em relação ao horário intermediário 20:09 exibido em outra tabela. Essa divergência de evento entre tabelas ainda exige confirmação; não substituir os valores por inferência.

| Itinerário publicado | Saída | Chegada | Minutos | Conexão publicada | Serviços |
|---|---|---|---:|---|---|
| Obernai → Mulhouse | 19:31 | 20:44 | 73 | Sélestat 20:04–20:11 (7 min) | TER 31786 / 96239 |
| Obernai → Mulhouse | 19:59 | 22:25 | 146 | Strasbourg 20:30–21:20 (50 min) | TER 31787 / 32327 |
| Obernai → Mulhouse | 21:32 | 23:20 | 108 | Sélestat 22:05–22:42 (37 min) | TER 31790 / 32321 |
| Mulhouse → Obernai | 09:45 | 11:29 | 104 | Strasbourg 10:39–11:00 (21 min) | TER 96218 / 31672 |

Obernai→Colmar aparece como prefixo dos itinerários acima (19:31→20:21 = 50 min; 19:59→21:56 = 117 min; 21:32→22:53 = 81 min). São paradas intermediárias, não três novas consultas diretas. A captura de Mulhouse→Obernai vem da URL https://www.sncf-connect.com/train/horaires/mulhouse/obernai, com cabeçalho dominical no resultado indexado, porém a abertura direta retornou terça 24/11. A captura https://www.sncf-connect.com/train/horaires/colmar/molsheim com data domingo mostra Colmar 07:06, Sélestat chegada 07:17, partida 07:22, Obernai 07:53 (prefixo de 47 min); abertura direta retornou sexta 04/12. Não promover esses prefixos ou capturas a itinerários qualificados.

### Controle negativo de datas
Páginas abertas diretamente, com cabeçalho segunda 07/12: Obernai→Colmar https://www.sncf-connect.com/train/horaires/obernai/colmar L54–66 e Obernai→Mulhouse https://www.sncf-connect.com/train/horaires/obernai/mulhouse L57–70 mostram 06:48→07:51/08:14, TER 31700/96207, conexão publicada de 20 min em Sélestat. Colmar→Obernai https://www.sncf-connect.com/train/horaires/colmar/obernai L64–76 mostra 07:06→08:01, 55 min, conexão 13 min. Não misturar estas amostras de segunda-feira com domingo. Quatro variantes regionais de URLs diretas (fr-be/fr-lu/fr-ch) indisponíveis. O PDF A07 indexado encontrado é de 2023/2025 ou aviso temporário de novembro de 2026; não corresponde à data do piloto, não analisado como grade vigente.

### Decisão do gate
Progresso: corroboradas duas alternativas noturnas já registradas e localizada alternativa de entrada Mulhouse→Obernai com 21 min de conexão; alternativa noturna via Strasbourg tem 50 min de espera. A fonte dinâmica e diferenças de cabeçalhos impedem elevar a qualificação. Janelas de visita, identidade canônica e contrato de transferência continuam pendentes. Zero novas admissões REC11 ou comparações operacionais. Nenhuma mudança de código. Próximo passo com maior rendimento: investigar uso dos arquivos GTFS oficiais arquivados e do coletor existente para reproduzir uma mesma data e direção, sem montar um novo roteador nem somar mínimos. Se a fonte não permitir reprodução, manter o piloto documental e reduzir escopo de D2. Não iniciar D2 automaticamente.
