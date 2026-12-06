# DATA50B1 — Qualificação ferroviária dirigida

Objetivo: reduzir incerteza decisória nas 34 cidades, na mesma cesta REC12/DATA50A (13 destinos, 3 imperdíveis), sem criar outro motor ou alterar política.

## Etapas
1. Reproduzir baseline pós-merge DATA50A e recuperar artefatos dos runs 47680277158 e 47680610459. Separar pares, amostras, candidatos e admissões. Conservar identidade de estações e sentido, arquivos, hashes e data de serviço.
2. Priorizar os 14 pares obrigatórios pendentes, em especial Kehl, Baden-Baden e Dijon conforme limites de sensibilidade existentes; nunca descartar as outras cidades por falta de dados. Tratar cada lacuna como pesquisa pendente, não ausência de transporte.
3. Reaproveitar REC06/REC11, DATA37/49B e contratos de transferência existentes. Corroborar horários completos e serviços em operadores ou arquivos revisados; não equiparar mínimo, composição de horários e média. Não substituir mínimo pendente por uma composição menos representativa apenas para aumentar cobertura. Não misturar Ost/West, datas, horários de partida/chegada, nem período excepcional de obras com serviço normal. Se pesquisar data posterior, usar edição GTFS própria e documentar mudança de calendário.
4. Admitir apenas evidência elegível nos contratos atuais. Preservar anterior em auditoria. Testar deltas com o mesmo universo e regras; não alterar TripPlan, orçamento, classificação por política ou ranking. Eventual mudança de categoria deve decorrer apenas de evidência validada.
5. Medir pares efetivamente qualificados, efeito na análise de sensibilidade e incerteza que resta. Gate REC12D2 separado: DATA49B_PILOT_DECISION recomenda não implementar D2–D4 na forma original sem impacto decisório demonstrado. Não confundir fechar um par base-destino com comparabilidade de visitas agrupadas. Reavaliar piloto apenas se houver benefício concreto.
6. Parar a rodada quando a fonte não permitir confirmação ou houver rendimentos decrescentes; registrar bloqueios e próxima fonte, sem repetir indefinidamente. CI completa, revisão de dados e autorização de merge.

## Aceite desta primeira entrega
- Preservar os resultados efetivamente retornados dos seis feeds, inclusive sem candidatos.
- Verificar integridade estrutural, aritmética dos horários, conexões, identidade de estação de chegada, cobertura do calendário e ausência de promoção automática.
- Revisar os cinco pares com candidatos e registrar motivos para não admitir prematuramente.
- Próximas rodadas: buscar amostras representativas em fontes oficiais, aplicar gate vigente e medir impacto real.
