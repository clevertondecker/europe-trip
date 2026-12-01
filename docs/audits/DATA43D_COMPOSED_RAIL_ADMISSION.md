# DATA43D — contrato REC06 para amostras ferroviárias compostas (piloto)

Base: DATA43C #320, merge b4fb0cb5820a2e8e2c6a42fb185a986877f8b9e9. Escopo: dois pares prioritários ausentes, Luxemburgo e Thionville → Belfort-Ville, via Mulhouse, dia 02/12/2026. Reobservação em 01/12: SNCF tabelas oficiais com serviço 9877 e TER 30412, 30 min de espera nominal. Partidas 07:13 e 07:41; chegada 10:56. Durações 223 e 195 min, respectivamente. A tabela de Luxemburgo mostra chegada intermediária 07:38 a Thionville; não confundir com partida 07:41.

## Decisão de contrato
- Novo tipo `official_composed_rail_schedule`, semântica `composed_schedule_elapsed`, apenas rail, 2–4 serviços diurnos, mesma data e estações nominais, sem interstation ou last mile inventada. Primeiro incremento suporta apenas tabelas SNCF datadas, serviços TGV INOUI/TER.
- Evidência versionada em `data/rec06_composed_rail_evidence_2026_12.json`: linhas factuais normalizadas da página aberta, data textual e localizador por serviço, associação de estações, revisão manual. Não são bytes brutos de HTML, assinatura do operador ou corroboração independente. Verificações automáticas conferem consistência do trecho com observação retida, data, identidade, endpoints, cronologia, espera mínima editorial (15 min), duração e amostra. Não prometem que o operador executará o serviço. A identidade da estação Luxembourg é apoiada pela tabela nomeada; página CFL indexada, abertura direta indisponível. Mulhouse e Belfort têm página oficial de estação.
- REC06 carrega e valida a evidência referenciada; não há outro motor. Não reutilizar por alias de cidade. Sem substituir referências existentes ou resolver divergências silenciosamente.
- Projeção indica amostra composta, sem `fastest_min`, sem média, preço, retorno, calendário futuro ou confirmação cruzada. Excluir das comparações aritméticas de mínimos via predicado comum; REC10 pode considerar a duração indicativa e REC11 mantém nível C, não A/B nem amostra direta qualificada. As comparações de mínimos permanecem intocadas.
- Dois registros propostos no catálogo deste PR, não na main até merge. Teste de integração mede cobertura real antes/depois removendo só os dois registros no baseline, verifica delta e nenhum outro par alterado. Expectativa 245→247/374 e 836→838/2006, não resultado confirmado até CI. Nenhum dos outros 17 pares é promovido automaticamente.

## Próximo incremento
Revisar o piloto e obter confirmação de CI, checar UX de comparação/minutos e os limites documentais. Demais candidatos exigem novas observações retidas e estações compatíveis; conexões urbanas, Meroux, ônibus e conflitos de data não pertencem a este contrato inicial.

## Correções do review

Presença indicativa e comparabilidade de mínimos separadas no REC02. Schema 2 exige partida/chegada explícitas de opção direta, direção e data da página, paradas intermediárias com papel indefinido e registro editorial restrito de estações. Primeiras duas tabelas de 02/12 recuperadas no índice com colunas explícitas; abertura direta retornou 23/11 e 02/11. Terceira tabela aberta em 02/12. Não afirmar captura bruta nem garantia operacional. Detalhe da interface derivado da evidência, fontes por trecho e espera nominal. Testes de mutação coordenada, integração e paridade de pares. Expansão requer revisão de novas estações/direções. CI pendente.

CI do HEAD inicial confirmou +2 utilizáveis (245→247 prioritários; 836→838 global), porém falhou no teste DATA41A, que pressupunha que o catálogo live jamais teria adições posteriores. A regressão histórica agora mede apenas DATA40C + admissões DATA41A e continua verificando preservação exata dos registros originais. Nova CI deve confirmar as correções e a medição novamente.
