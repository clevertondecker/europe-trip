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
