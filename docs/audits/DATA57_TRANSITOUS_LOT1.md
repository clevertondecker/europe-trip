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
