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
