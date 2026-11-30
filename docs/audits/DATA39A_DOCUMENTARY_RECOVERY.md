# DATA39A — recuperação documental (rodada 1)

Baseline: 247 documentados / 236 utilizáveis de 374. Meta inicial 250 utilizáveis. A primeira entrega é parcial: inventário dos 33 pares DATA38 preservado, 14 com novas reconsultas específicas (incluindo tentativas indisponíveis), 19 aguardam reconsulta. Três pares históricos fora do inventário também reconsultados, sem promoção.

## Incorporação proposta

Luxembourg P+R Bouillon → Freiburg ZOB: **315 min, ônibus direto**, não ferrovia. FlixBus publica mínimo de 5h15 e lista as paradas. A reconsulta efetivamente aberta da [BusMaps](https://busmaps.com/en/luxembourg/public_transit-line-Flixbus-299-1392667281-1079449240) apresenta a linha 299 com data selecionada e atualização de 30/11/2026, saída 10:55, chegada 16:10, paradas intermediárias Saarbrücken e Strasbourg na mesma linha; atribui os horários ao GTFS FlixBus. A [rodoviária de Munique](https://www.muenchen-zob.de/en/carriers/1/connections/299) publica a mesma sequência e horários, sem data específica. O artefato 15386234958 confirma outro serviço direto de 05/12, 09:55–15:10, mesmas paradas e duração. Excerto estruturado, data e metadados preservados no manifesto. A captura anterior Omio não reproduzida fica apenas no histórico, sem papel na corroboração. Rome2Rio apresenta versões conflitantes sobre troca e não é utilizado para promover. A concordância é de duração de uma opção publicada, não confirmação independente ou operacional; a alternativa ferroviária de 284 min permanece pendente.

## Bloqueios e limites

SNCF Connect para Angers, Le Mans, Luxembourg e Thionville → Belfort publica opções para Belfort-Montbéliard TGV; não substituem Belfort-Ville. Outros pares apresentam datas antigas, endpoints não equivalentes, modalidade diferente ou páginas indisponíveis. O manifesto registra cada fonte consultada e distingue inventário de revisão nova.

## Integração e medição

Reutiliza exatamente o contrato multimodal REC06 de duração de opção integral (como Besançon–Freiburg DATA36). Não muda validadores, política REC10, coletores, workflows ou UI. O novo teste usa a mesma projeção canônica; preserva histórico e protege todos os pares não alterados. Expectativa: 248 documentados, 237 utilizáveis (+1), 63,4%, sujeita à CI. Ainda não alcança a meta 250; não contar a opção ferroviária nem candidatos não corroborados.

## Correções do review

Teste DATA38 histórico simplificado para uma projeção. Teste DATA39 verifica conjuntos exatos de ganhos e perdas documentais e utilizáveis, identidade e unicidade do inventário, paridade e bloqueio de opção pendente. Flags de validade e retorno verificadas no objeto REC06 correto (não no nível superior da célula multimodal). A CI anterior falhou nesse acesso, após as asserções de totais; nova CI necessária. Mantido o ganho esperado de um par, sem alteração nos validadores ou REC10.

## Rodada 2 — fechamento do inventário DATA38

Reconsultados os 19 pares restantes, com URL e decisão individual no manifesto. Total de 33/33 pares examinados nas duas rodadas, 2 opções rodoviárias propostas, 31 casos sem evidência elegível. **Kehl → Belfort: 170 min, linha N1326**, tabela oficial vigente desde 09/11/2026 (PDF p. 1, conferência visual). A coluna quarta-feira refere-se à saída de Warsaw em 02/12, embarque em Kehl quinta-feira 03/12, 05:20, chegada 08:10. Kavolu reproduz a opção em 03/12 sem troca, atribuição FlixMobility Tech GmbH. Paradas normalizadas conforme operadora. Não inferir frequência, retorno ou 2027. Karlsruhe–Belfort tem opção oficial de 245 min, mas falta segunda amostra contemporânea do embarque em Karlsruhe; Kavolu publica 300 min para outra linha. Saint-Louis–Freiburg 51 min, Dijon–Interlaken 201 min e Baden-Baden–Obernai 99 min continuam promissores, mas não atendem integralmente aos contratos atuais. Expectativa 249 documentados / 238 utilizáveis de 374 (+2 sobre main), sujeita à CI. Meta 250 não alcançada. Sem mudanças em motor ou workflow.
