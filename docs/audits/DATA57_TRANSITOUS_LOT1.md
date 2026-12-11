# DATA57 — lote Transitous 1 (11/12/2026)
 
ZIP externo do usuário: `data57-transitous-lote1-20261211-111334-69080.zip`, SHA256 `d165d8ab7a40c591364fc850b5aa0bac49f520edccef4105b7251bef331698fb`. 20/20 HTTP 200, 100 itinerários, hashes dos corpos conferidos. Data da amostra 20/12/2026, relógios Europe/Paris. 17 pares com opção ferroviária e 3 multimodais; tempo entre primeiro embarque e último desembarque, não mínimo publicado. JSON adjacente preserva índice zero-based, hash e pernas selecionadas; não reproduz o ZIP integral.

## Reconciliação
- DATA56 PR #434, HEAD 23c6b301: Arlon→Esch, Saint-Louis→Lucerna e Freiburg→Lörrach já possuem composições revisadas distintas. Excluir de novas admissões DATA57, mesmo antes do merge DATA56.
- Angers→Arras (206 min) e Angers→Dijon (257 min) têm referências anteriores no REC06; novas amostras não as substituem. Reims→Épernay tem referência no catálogo de exploração: precisa verificar projeção canônica. SNCF Connect mostra tabela de 11/12 ou 12/12, não o serviço específico de 20/12; não combinar datas.
- 14 restantes são candidatos preliminares, não ganhos confirmados. O exportador UX139 deve ser usado para eliminar duplicidade adicional.
- Sélestat→Lörrach, Saverne→Lörrach, Thionville→Esch e Thionville→Arlon têm embarque selecionado após 12h. Não reclassificar automaticamente como saída matinal. Preservar evidência do sentido sem inferir viabilidade de passeio.
- Basel SBB e Basel Bad Bf são estações distintas. Alias de busca e número encontrado em trip_id não são identidade de estação ou serviço verificada. Clock-only é candidato, não confirmação.
- Scanner compara pernas ferroviárias e retém linhas GTFS, calendários, estações, transferências e caminhos em seis arquivos fixados; não promove automaticamente. Para modos mistos, revisar itinerário completo, inclusive trechos urbanos; nenhum ônibus vira ferrovia.
- Sem confirmação de frequência, operação, preço, mínimo geral, conexão protegida, retorno pós-passeio ou validade em 2027.

Estado: coleta oficial e baseline pendentes de execução e revisão. Zero promoções. Acesso de rede local indisponível; execução em GitHub Actions, sem consulta Transitous adicional. Não mergear antes de revisão individual, comparação de cobertura e CI.

## Rodada de admissão proposta após baseline e coleta
Baseline efetivamente exportada no artefato 16535102373: 926/1972 idas, 595/1972 retornos, 450 bilaterais. Run 48808258285 concluído com sucesso (seis arquivos e baseline).
- Sete pares propostos: Saint-Louis→Lörrach 56, Lörrach→Saint-Louis 57, Thionville→Esch 59, Metz→Esch 84 (somente estações, não a opção de 111 min com ônibus), Thionville→Arlon 61, Lörrach→Lucerna 123 e Lucerna→Saint-Louis 95 min.
- Vinculações revisadas: Basel SBB SNCF 85000109 e GTFS regional dn0x (mesmo nome e coordenadas ~1,5 m); Swiss plataforma 3:6 a ~53 m do ponto regional; Bettembourg SNCF 82006030 e CFL 000220102018 (~61 m, nome ferroviário); Basel plataforma 3:5→21:31 mesmo parent station no arquivo suíço, regra específica genérica 360 s. Luxembourg CFL mesma parada, mínimo publicado 300 s. Não fundir Basel Bad Bf.
- No GTFS alemão regional, S6 tem ID de trip e linha, não número comercial. As composições são amostras dos arquivos originais, não confirmação de que o identificador comercial do Transitous é o mesmo. Campos vazios pickup/drop-off normalizados somente nesse feed conforme semântica GTFS.
- 7 direções já utilizáveis na baseline: Esch→Thionville, Trier→Arlon, Namur→Liège, Reims→Épernay, Angers→Arras, Angers→Dijon, Lörrach→Freiburg. Mais 3 sobreposições DATA56. Não contar novamente.
- Pendente: Sélestat→Lörrach e Saverne→Lörrach (falta fonte da última perna S6 16:35→16:57); Liège→Namur (um serviço direto com correspondência oficial SNCB, mas falta segunda publicação específica, não contornar o gate de direto).
- CI e comparação efetiva antes/depois ainda pendentes. Não confundir 7 registros propostos com 7 idas novas. Verificar também os snapshots históricos e o conflito potencial com DATA56 #434.

## Segunda rodada: resultado observado e alternativa matinal
- Run [48817202344](https://github.com/clevertondecker/europe-trip/actions/runs/48817202344), artefato 16540151267: baseline 926/595/450 → 932/601/456 (idas/retornos/bilaterais), universo 1.972, nenhuma regressão. As sete composições adicionadas não equivalem a sete novas idas.
- Sélestat→Lörrach: alternativa índice 0 do ZIP original, 08:11→09:08 TER 96209; S6 lse9 09:35→09:57. 106 min, espera 27 min. Retenção SNCF 16540247446, reuso da captura c02. Adicionada oitava composição sem modificar as sete anteriores.
- Saverne→Lörrach: 832013 09:19→10:50 e 96217 11:11→12:08 encontrados, mas nenhuma das alternativas S6 de 12:35, 14:35, 17:35 coincidiu com os arquivos suíço e regional consultados. Não inventar última perna, nem inferir ausência de serviço. Manter pendência de evidência completa.
- Liège→Namur: IC 3830 07:33→08:31 retido no arquivo SNCB; a busca de corroboração externa retornou horários de outra estação/data ou antes da mudança anual anunciada em 13/12/2026 (https://www.belgiantrain.be/fr/news/new-offer-dec-2026). Não usar como corroboração exata nem relaxar gate de serviço direto. Mantido candidato.
- Encerrar a rodada limitada de fontes, com 2 pares pendentes; não confundir lacuna documental com ausência de transporte. Próxima comparação mede o oitavo registro; execução de coleta focada não precisa ser repetida.

## Integração com DATA56
DATA56 mergeado em 7691a468c019d910bceff6e9c7d1bb6621618679. Catálogo da main preservado integralmente (464 registros); adicionados 8 registros DATA57, sem colisão de chave canônica. Total 472. Dispatcher mantém os validadores DATA56 e DATA57. Fixtures históricas DATA50B2/DATA51 isolam somente as novas admissões registradas, sem alteração de metas ou regras produtivas. A comparação reproduz baseline anterior aos dois PRs e baseline após DATA56. Não reexecutar coleta Transitous. Resultado combinado e CI pendentes.

## Revisão integrada: IDs de capturas
Run 48820667451: 956/623/478 → 963/630/485; acumulado 926/595/450 → 963/630/485, sem regressões. Run 48820679817 revelou colisão dos IDs locais c01–c14 com DATA56 em tools/research_opportunities.py. Namespacing data57-cXX em registro e referências de cadeias; preservados todos os valores, ordem e vínculos. Regressão exercita o consumidor real de todos os blocos de evidências. CI do novo HEAD pendente.
