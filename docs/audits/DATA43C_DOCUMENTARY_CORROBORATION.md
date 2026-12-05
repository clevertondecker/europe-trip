# DATA43C — corroboração documental e preparação para admissão (incremento 1)

Base: DATA43B #319, HEAD 144d9a0a98aba8d397fd4ed8ea23695f1790b67e. Escopo inicial: 19 lacunas distintas. Reutilizar REC06/REC10/REC11 e DATA40A; não alterar o motor nem introduzir uma política concorrente.

## Plano e critérios
- Buscar opções completas publicadas ou serviços diretos com estações compatíveis, data, ID de serviço, horário, duração e trocas. Guardar proveniência e distinguir confirmação de mesmo feed de fonte independente.
- Não reclassificar uma composição como mínimo publicado. REC06 já distingue published_day_minimum, service_duration e published_option_duration. Para multimodal, preservar contrato REC11D e evidências retidas de calendário, serviço e transferência.
- Resolver transferências urbanas, Meroux/TGV, datas divergentes e os dois pares parciais. Não inferir ausência de serviço a partir de erro HTTP.
- DATA43D: somente após review e validação real do contrato, admitir dados em catálogo e medir delta live DATA40A. Meta +55 permanece posterior.

## Pesquisa inicial
[Registro](data43c_documentary_corroboration_2026_12.json): nove pares revisados, dez ainda sem nova consulta neste incremento. Baden-Baden→Interlaken West: fonte secundária com calendários declarados de SBB/DELFI/DB indica ICE 101 09:20–13:22 em 05/12 (242 min), sem trocas; ICE 107 mais rápido explicitamente não opera 05/12. É alternativa promissora, não confirmação exata do Transitous. PDF oficial DB inacessível; não afirmar revisão visual. Luxemburgo→Obernai: Trainline publica 11:15–13:54 em 01/12 (159 min, uma troca), diferente da composição de 02/12; manter amostras separadas.

Três páginas oficiais SNCF confirmam trechos até Belfort-Montbéliard TGV, não Belfort Ville. Duas páginas secundárias abertas retornaram datas antigas, apesar de snippets recentes; não qualificam como confirmação do dia. Duas consultas diretas inacessíveis. Nenhum dado promovido.

Critério de encerramento do DATA43C: cada candidato recebe decisão rastreável (elegível para submissão ao contrato existente ou pendente/descartado com motivo), não apenas URL localizada. Exigir CI e revisão; zero admissões neste incremento.

## Incremento 2 — revisão dos dez pares restantes

Todos os 19 pares foram revisitados e têm decisão explícita de elegibilidade. A pesquisa encontrou novas confirmações parciais, não novas admissões:
- Annecy, Le Mans, Rennes e Baden-Baden → Belfort: serviços datados reencontrados até a estação TGV, não Belfort Ville. Saarbrücken → Belfort: trechos confirmados separadamente, sem opção integral publicada.
- Saarbrücken e Rennes → Obernai: as páginas Trainline abertas mostram março de 2026 e setembro de 2025, respectivamente. As tabelas SNCF datadas confirmam apenas os corredores intermediários; o agregador de GTFS de Strasbourg–Obernai confirma frequência, não serviço exato.
- Saarbrücken → Interlaken West: opção secundária de 342 min em 10/11, não a amostra de 02/12. Novo aviso oficial SBB de obras West–Ost entre 19/10 e 12/12; não concluir cancelamento de todos os serviços até West. Aplicar a necessidade de verificar a operação programada aos três pares Interlaken.
- Baden-Baden → Haut-Koenigsbourg: resultado de 126 min termina em Sélestat; não inclui ônibus até o castelo. Baden-Baden → Vianden: opção secundária de 346 min via Ettelbruck, sem data e com destino castelo não reconciliado; não tratar como confirmação integral de 05/12.

Resultado: 19/19 revisitados; 0 elegíveis agora; 0 promoções. A CI verifica consistência, não veracidade independente dos horários. Fontes e localizadores preservados em JSON; sem snapshots brutos, sem novos requests Transitous. As datas de páginas abertas prevalecem sobre snippets. Não modificar REC06/REC10/REC11 nem o catálogo.

## Incremento 3 — Belfort Ville

[Registro de evidências](data43c_belfort_connections_2026_12.json). O escopo contém oito lacunas para Belfort: sete opções que terminavam na estação TGV e o corredor de Saarbrücken. O Cantão do Jura documenta a transferência física por escada/elevador entre os cais; SNCF TER confirma a proximidade do guichê (50 m, não distância entre plataformas) e alerta sobre acessibilidade. O PDF Mobigo 2026 foi conferido visualmente nas páginas 1–2: horários dos quatro serviços finais coincidem com DATA43B, com calendário diário e ressalva de obras. A fonte do Jura descreve a configuração desde 2018; não há mínimo oficial atual de transferência nem garantia operacional.

Oito novas composições de 02/12/2026 chegam à estação central via Mulhouse, com conexões na mesma estação nominal e espera de pelo menos 15 min. Não são opções integralmente publicadas nem mínimos; não substituir amostra mais rápida automaticamente. 
| Base | Alternativa | Minutos | Original (amostra anterior) |
|---|---:|---:|---:|
| angers | 08:48–16:01 | 433 | 331 |
| le_mans | 09:30–16:01 | 391 | 289 |
| annecy | 05:59–12:56 | 417 | 376 |
| rennes | 12:00–21:00 | 540 | 340 |
| luxembourg_city | 07:13–10:56 | 223 | 242 |
| thionville | 07:41–10:56 | 195 | 214 |
| saarbrucken | 06:10–10:56 | 286 | 305 |
| baden_baden | 15:35–18:31 | 176 | 160 |

Quatro opções completas publicadas foram localizadas em páginas oficiais de datas anteriores (Angers 15/09, Le Mans 10/09, Luxemburgo 01/09, Rennes 02/01). Luxemburgo coincide em horários e serviços com a composição de 02/12, mas não é confirmação da mesma data; Rennes tem numeração TER divergente. Mantidas separadamente. Não atribuir +8 à cobertura: são os mesmos pares. Sem admissão ou alteração no recomendador. 
