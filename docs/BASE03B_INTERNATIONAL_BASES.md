# BASE03B — Temporada europeia nas 34 bases

Draft dependente do BASE03A (#341, HEAD d433311). Admite as 14 bases já pesquisadas da Alemanha (9), Bélgica (3) e Luxemburgo (2). A política explícita coincide com o catálogo vigente de 34 cidades; novas candidatas futuras não ganham acesso implicitamente.

O identificador persistido de etapa "França", seus períodos e a estrutura v1 permanecem por compatibilidade. A interface usa rótulos de temporada europeia ou cidade-base. País vem do catálogo da base. A planilha histórica continua francesa: preservamos a paridade oficial/simulação e indicamos que provisões não substituídas não constituem preços locais, nem margem confirmada. FIN01 permanece explícito; não há nova tarifa, preço ou motor de país. Todos os países contemplados usam EUR; destinos CHF preservados. Luxemburgo é resolvido pela identidade canônica já existente sem alteração de IDs armazenados; passeio local ainda tem transporte urbano desconhecido. Pontos geográficos de origem não encontrados permanecem nulos; não se adicionam coordenadas sem fonte.

Testes de modelo percorrem as 14 novas bases: confirmação, identidade, guias/listagem, calendário, orçamento parcial e arquivo v1. Regressões de BASE01–03A continuam cobrindo França, pesquisa e fronteiras; teste específico do alias Luxemburgo. Revisar consumidores de rótulos e executar AppTest representativo dos três países antes de merge. Sem execução local ou teste GCS real. A CI do BASE03A permanece pré-requisito; atualizar este PR para main somente após a integração da dependência e executar a suíte completa.

## Revisão crítica

Separadas pendências de passeios (`missing`, `has_unknown_outing_costs`) das provisões locais (`local_budget_pending`); `has_unknown_costs` agora agrega ambas, inclusive roteiro estrangeiro vazio. Aviso de país é compartilhado pelo orçamento oficial, resumo compacto, simulação e consultor, sem reprecificação. Adicionadas 11 coordenadas GeoNames (registro individual, data 2026-12-04, ponto urbano aproximado), completando as origens internacionais, sem alterar datasets históricos. Rótulos reutilizam a formatação existente e preservam períodos serializados. Testes adicionais: referência financeira sem passeios, proveniência geográfica, alias Luxemburgo no recomendador/otimizador/calendário inteligente/consultor, períodos e AppTest dos três países com persistência simulada. Não executados ainda. O BASE03A falhou na CI 47392200794, e precisa ser corrigido na branch própria antes de validar este PR; não mascarar essas regressões alterando a dependência neste diff. Sem acesso ao GCS real.


## Validação antecipada sobre main

Incorporadas as correções de escopo histórico e de testes da branch BASE03A (cacdf75) preservando os 30 registros nas auditorias e 34 no catálogo atual. O PR permanece draft e será temporariamente direcionado a main para disparar o workflow existente sem modificar a infraestrutura. O diff inclui o BASE03A até a integração da dependência; não deve ser mergeado antes dela. Reconciliar com main após o squash de BASE03A e reexecutar a CI.

## Correção da CI 47396006979

A execução de 1.938 testes registrou 6 falhas, 7 erros de subtestes e 3 skips. Integra a correção compartilhada do BASE03A (4c16c0d) sem sobrescrever as regressões específicas internacionais: identidade do diálogo pelo catálogo de bases, estudos de troca com o catálogo completo, paridade da descoberta atual e preservação do denominador DATA11 histórico. No otimizador, somente modo explicitamente local dispensa a validação de tempo positivo; ausência do campo mode não causa KeyError em entradas inválidas. Teste ampliado para modos ausente, rail e unknown, sem retirar os casos inválidos existentes. Nenhuma alteração nos dados ou nas tarifas. CI integral do novo HEAD pendente; sem merge antes do #341.
