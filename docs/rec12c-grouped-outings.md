# REC12C — prévia de viagens agrupadas

## Objetivo e limites da primeira etapa
A escolha da base considera destinos individuais. Esta prévia mostra uma
partição editorial alternativa do mesmo escopo, sem alterar REC10/REC12B.
Cada destino mantém prioridade e aparece uma única vez. Somente grupos
com dois ou mais destinos selecionados aparecem; nenhuma visita é adicionada.
A contagem é de unidades hipotéticas de passeio, não fins de semana necessários.
Não há novo plano, persistência, aprovação automática ou segundo organizador.
UX48 continua sendo o organizador canônico.

## Implementação
- Cinco corredores explícitos e disjuntos, sem clusterização ou grafo novo.
- Ordem fixa de estudo; não significa rota ótima.
- Para as mesmas bases selecionadas em REC03A, apresentar ida ao primeiro
  destino, referências direcionais internas, retorno do último, e idas
  individuais para contexto. Reutilizar REC11 selected_provenance e matriz
  qualificada; não usar referência anexada que foi rejeitada.
- Retorno limitado a referências direcionais existentes na matriz atual;
  ausência de referência nesta análise não significa ausência de transporte.
- Estações de evidências REC06 exibidas quando disponíveis, sem inferir
  equivalência Interlaken West/Ost.
- Dois contextos de corredor suíço consultados em 05/12/2026:
  https://wengen.swiss/en/service/latest-news/timetable.html
  (Interlaken Ost a Lauterbrunnen ~20 min; Lauterbrunnen a Wengen ~15 min)
  e https://www.jungfrau.ch/en-gb/corporate/jungfrau-railways/jungfraubahn-holding-ag/wengernalpbahn-ag/
  (Lauterbrunnen a Wengen 12 min). Não são horários datados, nem adicionados
  à cobertura REC06. Divergência de duração explicitada.
- Nenhuma soma de mínimos, economia ou quantidade de noites inferida.
  Não comprova visita, retorno, frequência ou operação de 2027.

## Critérios de aceite
Partição sem perda/duplicação, aliases existentes, sem destinos não selecionados,
sem inverter direções, sem mutar recomendação/plano. Teste real com cesta REC12
de 13 destinos, três agrupamentos potenciais e 10 unidades de estudo.
Painel opcional em Explorar alternativas; não integra no caminho de Minha
comparação nem recalcula recomendações. Validar CI antes de merge.
 
## Próxima etapa
Somente após validar utilidade da prévia, pesquisar trechos direcionais e
compatibilidade temporal, estações, pernoites e retornos. Avaliar se uma
simulação de proximidade por grupo é defensável. Não mudar a classificação
com grupos que ainda sejam apenas hipóteses.

## Revisão final
O painel lista as hipóteses do escopo, mas detalha um grupo por vez para as
mesmas bases selecionadas. Links de evidência possuem identidade estável por
base, grupo e trecho, mesmo quando a URL é compartilhada. AppTest cobre o
painel aberto, duas bases, URLs repetidas e troca de grupo; verifica que o
resultado recebido permanece intacto. As duas fontes suíças foram
reconsultadas e corroboram o contexto de duração registrado. A nova CI
precisa validar a alteração; sem mudança de política ou de dados REC06.
