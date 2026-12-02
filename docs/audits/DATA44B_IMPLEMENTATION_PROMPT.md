# DATA44B — prompt de implementação

Atue como Staff Software Engineer no repositório Nossa Europa 2027. Parta da main 8ef3eb97b7eece69bb515d21924550324139f20e (DATA44A #322). O objetivo é obter **20 novos pares prioritários realmente utilizáveis**, passando de 262/374 para 282/374 (75,40%), sem alterar a semântica das métricas.

## Análise do código atual
- REC06 é a fonte direcional; `rec06_composed_rail.py` valida amostras por estação, data, trechos, continuidade, identidade de serviço e conexão editorial >=15 min.
- `rail_reference_projection_model.py`, REC02, REC10 e REC11 já distinguem amostras indicativas de mínimos publicados. Reutilize esse fluxo: nível C, fastest_min=None, comparação de mínimos inelegível, nunca confiança operacional automática.
- A captura composta DATA43D/44A aceita somente tabelas SNCF datadas. Interlaken e os destinos com último trecho rodoviário exigem outras fontes. Não confunda reconhecimento de domínio com prova do serviço.
- `tools/audit_data40a_catalog.py` mede o catálogo real. Use o delta antes/depois removendo apenas a nova coorte; preserve as linhas antigas e compare todos os demais pares e as comparações REC02.

## Executar em lotes
1. Levantar lacunas reais dos 11 destinos e das bases de menor cobertura; cruzar com REC06 e evidências antigas. Não contar pesquisas ou substituir registros existentes silenciosamente.
2. Reusar corredores compartilhados. Primeiro lote: Basel SBB/Interlaken West, Lörrach–Basel e conexões SNCF na mesma data. Admitir tabela anual suíça apenas com páginas/células identificadas, validade, calendário do dia, serviço e horários, continuidade da mesma numeração entre seções (Bern), estação física, caveats de obras e evidência oficial. Não inventar UIC ou datas de abertura; preservar o contrato SNCF e não declarar arquivo bruto, confirmação independente ou operação.
3. Segundo lote: priorizar as demais lacunas de Vianden, Riquewihr, Château du Haut-Koenigsbourg e Interlaken. Pesquisar fontes oficiais CFL/RGTR, Fluo e operadores suíços/alemães. Para transporte multimodal, usar o contrato integral já existente quando a fonte publicar uma opção integral; se houver apenas trechos, não somar como se fosse mínimo ou operação garantida. Se for necessário ampliar composição multimodal, propor contrato delimitado com calendário, parada física, transferência e proveniência por trecho, preservando as métricas; não introduzir outro motor, ranking ou score.
4. Calcular ida nominal pela diferença entre partida/chegada, conferir todos os intervalos (>=15 min na mesma estação para composições ferroviárias, sem extrapolar para outros modos). Marcar amostras longas como alternativas, não mínimo ou ausência de itinerário mais rápido. Não afirmar retorno, preço, 2027 ou conexão operacional confirmados.
5. Expor as fontes e restrições na UI existente. Testar mutações negativas de calendário, estação, serviço, página, continuidade, mudança indevida de modalidade e proveniência; testar delta exato, paridade de mínimos e células não alteradas. Rodar a CI e fazer review dos dados antes de mergear.
6. Meta só atingida com medição real de >=20 novos pares utilizáveis, nenhum retrocesso e CI aprovada. Se faltar evidência, declarar quantos pares permanecem bloqueados, fontes e motivo; não relaxar critérios. Continuar em lotes até a meta.

## Critério de conclusão
Relatório antes/depois (374 prioritários, 2.006 totais), pares efetivamente admitidos, categoria de evidência, testes, lacunas restantes e limitações. DATA44B não altera o escopo da viagem, métricas financeiras nem pesos de recomendação.
