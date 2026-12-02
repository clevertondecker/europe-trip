# DATA44A — lote de admissões de lacunas prioritárias

Base: DATA43D #321, HEAD 07826965ec8714e6cc36f1d1405b3fcf25ba134a. Objetivo: +15 pares efetivamente utilizáveis (não somente pesquisados). 15 registros propostos no REC06; nenhum dado existente substituído. 12 pares reaproveitam fila DATA43C, 3 adicionais da fila DATA43B (Thionville→Obernai, Le Mans→Obernai, Karlsruhe→Belfort). Todos pertencem às lacunas do baseline DATA43B. DATA43D já propõe outros 2 pares; não contá-los novamente.

Amostras de 02/12/2026 (dia útil), via estações nominalmente identificadas e opções diretas de trechos SNCF, espera editorial >=15 min. Estações revisadas em páginas oficiais SNCF Gares & Connexions/DB, sem UIC inventados. Prefixos TRAIN NOMAD e DB SNCF Voyageurs en coopération referem-se aos serviços ferroviários identificados nos trechos retidos; não interpretar ônibus ou transferências urbanas como rail. Sem alteração de critérios de comparação/qualificação, somente expansão do registro de direções/estações e famílias ferroviárias revisadas. Reutilização dos mesmos captures por ID. Parte das páginas abertas retornou 29/11 ou 03/12 em vez de 02/12; nesses casos a opção datada indexada e a observação complementar de 02/12 (quando disponível) permanecem separadas. Transcrição factual não é HTML arquivado nem confirmação independente. As alternativas não são mínimos, nem necessariamente as mais curtas. Sem retorno ou 2027.

| Base | Destino | Saída | Chegada | min | trocas | esperas |
|---|---|---|---|---:|---:|---|
| luxembourg_city | obernai | 07:13 | 09:53 | 160 | 1 | 25 |
| thionville | obernai | 07:41 | 09:53 | 132 | 1 | 25 |
| saarbrucken | obernai | 05:40 | 08:52 | 192 | 2 | 22/18 |
| saarbrucken | colmar | 05:40 | 09:21 | 221 | 2 | 22/56 |
| saarbrucken | belfort | 05:40 | 10:56 | 316 | 3 | 22/69/30 |
| annecy | obernai | 05:59 | 13:23 | 444 | 2 | 40/29 |
| annecy | belfort | 05:59 | 12:56 | 417 | 2 | 40/59 |
| angers | belfort | 08:48 | 16:01 | 433 | 2 | 39/50 |
| le_mans | belfort | 09:30 | 16:01 | 391 | 2 | 39/50 |
| le_mans | obernai | 09:30 | 15:30 | 360 | 1 | 104 |
| rennes | belfort | 07:48 | 16:01 | 493 | 3 | 45/39/50 |
| rennes | obernai | 07:48 | 15:30 | 462 | 2 | 45/104 |
| baden_baden | belfort | 15:35 | 18:31 | 176 | 2 | 16/37 |
| baden_baden | obernai | 15:35 | 17:14 | 99 | 1 | 29 |
| karlsruhe | belfort | 07:32 | 10:56 | 204 | 2 | 48/30 |

## Medição
DATA43D CI anterior confirmou 247/374 utilizáveis e 838/2006 global. Projeção se todos os registros qualificarem: 262/374 (70,05%) e 853/2006 (42,52%). Teste de integração remove exclusivamente o lote para baseline, exige delta exato, nível C e paridade de todos os demais registros do relatório. CI ainda necessária para comprovar ganho. Não promover as outras lacunas sem evidência compatível. PR inicialmente empilhado sobre DATA43D enquanto #321 permanece aberto; não fazer merge sem autorização.

## Review após merge do DATA43D (01/12/2026)

Revisão estática do lote e reconsulta de fontes: 15 pares propostos, 25 observações únicas referenciadas (inclui TER 30412 do piloto), aritmética de todos os trechos/esperas/tempos integrais consistente, nenhum registro REC06 anterior alterado. Reproduzi 15 observações em tabelas de 02/12, inclusive variantes /train/trajet e /fr-be; 10 tiveram horários coincidentes em outra data ou apoio parcial, não reconsulta integral do mesmo dia nesta rodada. Isso não contradiz automaticamente a observação indexada anterior. Apenas 4 composições tiveram todos os extremos reproduzidos em opções diretas da data-alvo nesta revisão: luxembourg_city/obernai, thionville/obernai, annecy/obernai, le_mans/obernai.

**Reconsulta na mesma data**: lux-str-9877, str-ob-31612, thion-str-9877, str-ob-31608, str-col-96213, str-mul-9877, annecy-lyon-17940, lyon-str-9898, str-ob-31620, ang-str-5482, str-mul-96221, lem-str-5482, str-ob-31622, str-mul-96227, str-ob-31716. Exemplos: https://www.sncf-connect.com/train/horaires/luxembourg/strasbourg (44–48); https://www.sncf-connect.com/train/trajet/thionville/strasbourg (512–533); https://www.sncf-connect.com/train/horaires/strasbourg/obernai (96–253); https://www.sncf-connect.com/train/horaires/strasbourg/colmar (72–75); https://www.sncf-connect.com/fr-ch/train/horaires/strasbourg/mulhouse; https://www.sncf-connect.com/train/horaires/annecy/lyon (26–33); https://www.sncf-connect.com/train/trajet/lyon/strasbourg (750–786); https://www.sncf-connect.com/train/horaires/angers/strasbourg (39–47); https://www.sncf-connect.com/fr-be/train/horaires/le-mans/strasbourg (62–70).

**Reconsulta com data diferente/apoio parcial**: saar-sar-87159, sar-str-30919, mul-30412, lyon-mul-9898, mul-belf-30414, mul-belf-39556, ren-lem-8052, bad-str-9580, mul-belf-30426, kar-str-9578. Mulhouse–Belfort, Lyon–Mulhouse, Baden-Baden–Strasbourg, Karlsruhe–Strasbourg, Rennes–Le Mans e Sarreguemines–Strasbourg retornaram 03/12; Sarrebruck–Sarreguemines 29/11, ligação 87159/30919 reproduzida no itinerário completo de 03/12. Não declarar confirmação do dia 02/12 a partir dessas páginas. Os dados retidos e as evidências anteriores permanecem inalterados neste commit de revisão.

**Pendências antes de aprovação do lote**:
- P1: modalidade/estação de conexão Saarbrücken: a página https://www.sncf-connect.com/train/trajet/sarrebruck/strasbourg (561–563) descreve a ligação a Sarreguemines como tram-train. Confirmar identidade exata da parada Saarbahn Hbf (não apenas estação DB Hbf) e explicitar modalidade; prefixo TER não garante trem convencional (a própria página Annecy–Lyon lista TER para gare routière). Não promover os três pares Saarbrücken sem comprovar a ligação física e adequação do contrato.
- P1: supporting_observations novas são metadados livres, ignorados pelo validador; validar estrutura, data, URL, alcance e identidade, não usar automaticamente como prova de horário extremo. Registrar fonte efetivamente aberta/versão indexada distinta e resultado de reconsulta com datas diferentes, sem atribuir independência.
- P2: teste do lote prova delta de cobertura, não preservação de todos os campos de projeção e aritmética REC02 no fluxo real. Preservar a medição e adicionar teste de comparação de mínimos com candidatos reais e invariantes de proveniência; verificar que referências preexistentes permanecem intactas.
- P2: revisar duração indicativa longa das alternativas (ex.: Rennes→Belfort 493 min), explicitar que não é mínimo e não substituir opções mais curtas por conveniência de pesquisa.

Não aprovar merge antes do tratamento dos achados e CI. Nenhum novo par foi acrescentado nesta revisão; a projeção 262/374 segue condicionada à qualificação do lote.

## Correção do review e da CI

A primeira CI confirmou +15 utilizáveis (247→262/374, 838→853/2006) mas falhou no teste DATA43D i=16, que mutava a última estação por posição. Agora o teste seleciona Belfort-Ville por identidade. Os três candidatos com tram-train foram retirados do catálogo ativo e substituídos por composições com RE19/TER 86381 direto Saarbrücken Hbf→Strasbourg (09:39–11:25). O Kursbuch 2026 da DB, tabela 684, página 1, identifica RE19 e horários; a tabela SNCF aberta de 03/12 confirma a opção direta, o índice de 02/12 e outras páginas indexadas da mesma data corroboram os extremos; não afirmar abertura de 02/12 quando retornou 03/12. Os registros substituídos ficam no manifesto de auditoria, não utilizáveis. Novos valores: Obernai 154 min (11:43–12:13), Colmar 162 min (11:51–12:21), Belfort 244 min (11:51–12:44, 13:10–13:43). Todos os intervalos >=15 min. Não se trata de confirmação operacional ou de fonte independente para a composição.

Evidências complementares têm relação, data, serviço, domínio, direção contextual e escopo limitados pelo validador; não são comprovação dos extremos e não substituem a captura principal. A reconsulta distingue reprodução na data-alvo de apoio parcial/outro dia. O contrato restringe serviços por direção explicitamente revisada, sem considerar prefixo TER prova de modalidade. Nenhuma regra de qualificação foi afrouxada. Rennes: conservar amostra sem transferência urbana e assinalar alternativas menores com troca de estação em Paris; nenhum mínimo ou tempo típico inferido. Teste adicional verifica comparações aritméticas e células do fluxo real antes/depois. Nova CI necessária.
