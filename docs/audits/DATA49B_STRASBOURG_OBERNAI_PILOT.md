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
