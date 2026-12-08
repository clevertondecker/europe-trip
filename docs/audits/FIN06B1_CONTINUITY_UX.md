# FIN06B1 — Diagnóstico e decisão de continuidade

Base: `971038fd60a19c6022e7f796c211d0b1447f8f67` (FIN06B mergeado). Documento de trabalho, PR draft. Alteração de schema **não autorizada nesta etapa**. Nenhuma leitura de objeto GCS privado, planilha privada ou roteiro privado.

## A. Diagnóstico antes de alterar

A captura fornecida apresenta subtotal histórico/parcial e categorias sem evidência de adoção. Não é possível deduzir quais destinos privados foram selecionados nem confirmar que a implantação executa o commit da main. O GitHub confirma o merge, não a versão do deployment. O checkout local falhou por resolução DNS; não foram executados navegador nem screenshots de antes/depois. A CI do FIN06B foi verde (48064237624, benchmark 48064237662), 2.371 testes, 12 FIN06B, paridade de quatro consumidores R$69.297,58 e Cotações aluguel R$12.600,00 em fixture sintético. Isso não valida a nova UX nem a continuidade entre sessões.

| Capacidade | Existe | Acesso atual | Continuidade | Diagnóstico estático |
|---|---|---|---|---|
| Moradia | FIN02 + FIN06B | Cotações -> encaminhar -> editor -> confirmação da simulação -> adoção | Sessão | Elegibilidade e escopo corretos; ações pouco descobertas |
| Itália | FIN03B + FIN06B | Simulações, Personalizar gastos, editor e consentimento | Sessão | Provisão histórica não é recalculada sem hipótese compatível |
| Alimentação | FIN01 + FIN06B | Controles avançados de consumo, botão de adoção | Sessão | Revisão não é entrada contextual do dashboard |
| Tarifas | LOG01D + FIN06B | Expansor de origem/substituição dos passeios | Sessão | Pendências preservadas, ação escondida |
| Alternativas | FIN05C + FIN06B | Checkbox de personalização, controles inicialmente desabilitados | Rascunho de sessão FIN05D | Navegação direta não inicializa modo de simulação |
| Revisão | resolve_adoptions/resolve_fares | Mensagens e link genérico para Simulações; remoção em expansor | Sessão | Revisão não aponta para o editor específico |

Bugs/limitações confirmados: arquivo privado não inclui decisões; restore limpa fin06b_; navegação não inicializa modo de simulação; dashboard não tem CTA por rubrica, e instruções mandam ativar checkbox. Não foi comprovado defeito de soma. O relatório FIN06B contém exemplo documental Paris que não é selecionável no catálogo; a validação final utilizou Colmar e retorno sintético exclusivamente em teste.

Contratos inspecionados: financial_adoption_model, route_budget_model/ui, financial_dashboard_model/ui, financial_quotes_ui, financial_quote_handoff, housing_finance_ui, italy_budget_ui, financial_comparison_model/ui, budget_composition_model, budget_sections_ui, rec03a_session, trip_plan_model, app e continuidade. Reutilizar FIN02/03B/04A/05C/05D/06B, não criar motor paralelo.

## B. ADR — proposta, aguarda aprovação explícita

| Opção | Integração e concorrência | Compatibilidade/privacidade | Decisão |
|---|---|---|---|
| A — seção no archive existente | Um snapshot, mesma gravação com ifGenerationMatch, preview e fingerprint | Importar v1 sem seção como vazio, validar nova versão; dados não entram no TripPlan público | Recomendada |
| B — campo no TripPlan | Exige revisar schema, validadores, revisões, otimização e exportações públicas | Risco de colocar referência privada no caminho legado de GitHub | Rejeitada |
| C — objeto GCS separado | Gera duas gravações e recuperação parcial/conflito entre objetos | Novo ACL/lifecycle/portabilidade; mais complexidade | Rejeitada |

A seção proposta `financial_adoptions` pertence ao archive privado, com versão interna e plan_id. Não armazena e-mail ou token da sessão. O archive já suporta weekend_groups e destination_interests como seções opcionais. Propor archive schema 2 com leitor explícito v1/v2 (v1 normalizado para decisões vazias); versões futuras rejeitadas, downgrade para cliente antigo não garantido. Normalizar antes de calcular fingerprints e manter a prévia e a confirmação sobre a mesma representação canônica. A política de migração, proteção contra downgrade e perda de decisões está detalhada na seção E. O objeto existente é vinculado ao proprietário via private_continuity_store e usa geração GCS; não criar novo objeto ou nova API. O archive local exportado é texto sem criptografia e pode conter referências privadas: consentimento e aviso existentes. Não escrever nada no GitHub público além de código e fixtures.

Formato conceitual, não contrato aprovado:

- Seção com schema_version, plan_id e registros tipados por categoria e destino. Escopo semântico original, incluindo datas/distribuição/grupos; manter hipótese incompatível para revisão. Normalização JSON de listas/tuplas explícita, não comparação ingênua pós-roundtrip.
- Moradia: snapshot mínimo dos campos de entrada validados por FIN02 (referência, unidade, moeda, valor, janela, taxas, utilidades, caução, mensalidades, suplementos, dedução, FX, condições e fingerprint). Não guardar todos os resultados h derivados; recompor através de housing_finance_hypothesis. Referência assistida continua privada, alteração ou ausência de evidência requer revisão; não carregar coleção privada automaticamente.
- Itália: guardar variante, valores originais, remaining allowance, airport allocations, distribuição/visitas, FX, fingerprint do conteúdo e componentes de evidência necessários para validar a decisão. Recomputar por italy_budget_preview; se pesquisa mudou, manter record para revisão, fallback histórico, sem repreçar silenciosamente.
- Alimentação: entradas do FIN06B (consumo, frequência, custo por saída, origem REC08 ou manual, FX), não subtotal.
- Tarifas: observações escolhidas por sentido, condições, unidade original, data, fonte e escopo; revalidar membership atual com LOG01D. Não inventar retorno, nem persistir subtotal.
- Validação estrutural estrita, campos permitidos, números finitos/limites/URLs/datas, categoria e ID, rejeitar alterações estruturalmente inválidas e duplicatas, tamanho máximo do archive existente. Validação de compatibilidade é distinta de integridade: fonte antiga ou roteiro alterado -> review, nunca ativação automática.
- Reidratar somente depois de limpar estado financeiro anterior, rebind ao token da conta ativa, vincular ao plano importado, nunca herdar outro plano. A recuperação manual continua explícita e local. A recuperação de outro plano substitui seção inteira, não mescla.
- Toda adoção/remoção altera fingerprint das decisões, dirty state e status; autosave apenas se opt-in existente. Save manual usa geração atual; conflito não sobrescreve e preserva sessão. Preview de restore inclui alterações financeiras, guarda fingerprint da decisão atual e da cópia; rejeita preview obsoleto. Plano puro/exports públicos não recebem hipótese. Não persistir drafts FIN05D/FIN04A, caches nem widget keys. Não aumentar limite de tamanho sem motivo.
- Mecanismo de storage atual é um snapshot por proprietário, não uma biblioteca de múltiplos arquivos; isolamento por plan_id não implica recuperar simultaneamente vários planos arquivados. Importar outro plano exige consentimento e substitui o atual. Sem ampliar armazenamento neste PR.

## C. Integração funcional incremental

1. Expor cards por categoria a partir de dashboard_projection, com estado adotado/review/provisão e CTA. Moradia -> Cotações atual; custos de voo, Itália e alimentação -> Simulações com escopo atual e foco explícito; passeios -> composição canônica, não outro cálculo. Expor valor bruto de grupo e deduções separadas; não chamar gross de líquido. Remoção deve usar FIN06B.
2. Entrada direta em Simulações cria alternativa equivalente ao roteiro, preservando rascunho em navegação de retorno. Manter controles existentes e modo oficial como retorno/reset explícito; preservar a precedência de handoffs REC04/FIN05D e os rascunhos válidos conforme a seção E. Comparação FIN05C acima de inputs; preservar escopos, reserva/caução e alertas. CTAs não adotam nada. Não resetar alternativa de forma silenciosa.
3. Simplificar detalhe por destino e agrupar textos técnicos sem perder fontes/pendências. Não alterar contrato do comparador ou benchmark. Não redesenhar globalmente.
4. Diferenciar utilizar na alternativa/adotar, retornar a dashboard e evidenciar mudança. FIN06B1 não cria novos adaptadores de passagens/seguro/urbano.

## D. Validação e gates

Após aprovação do schema, executar migração v1/v2, round-trip de valores e escopos, restauração e revisão, owner/plan swap, conflito, snapshot inválido, remoção, preview obsoleto, ausência de private/public leakage. AppTest com dados públicos/sintéticos: Metz 60+10, cinco destinos (fixture FIN06A), moradia, alimentação, Itália 15+60, conhecido/desconhecido/ingresso/remover, comparação e reset, Cotações ida e volta. Centavos, reserva única, caução separada, diferenças de premissas, meta independente. Não alegar validação de navegador/produção sem execução real. Revisar telas desktop e estreita se houver navegador; se não, registrar limitação e deixar validação visual para usuário. CI integral e benchmark, sem merge automático.

FIN06C: pesquisa direcionada de lacunas após adoção acessível e persistente, especialmente tarifas/retornos dos destinos reais, custos locais, moradia e Itália; não pesquisa em massa aqui. FIN06D: consolidação visual mais ampla, não bloqueia integração funcional básica. Este documento não é aprovação de schema.

## E. Revisão arquitetural — correções obrigatórias antes de implementar

Revisão sobre `ed9bb2f` e contratos da main `971038f`. São requisitos de implementação, não resultados de testes novos. Aprovação técnica da alternativa A não substitui autorização do proprietário para alterar o schema. Continuam proibidos novo motor, escrita de dados privados no GitHub e merge sem autorização.

### P1.1 — Contrato de decisão reconstruível

Separar explicitamente entrada original (persistível) de resultado derivado (somente runtime). Estender as funções de adoção FIN06B, preservando as interfaces de consumo existentes; não serializar diretamente `fin06b_adoptions` nem aceitar um total arbitrário como prova de decisão. Usar uma representação JSON canônica de escopos (datas ISO, IDs, listas e objetos tipados, ordenação apenas onde a semântica não depende da ordem). Não persistir o token de identidade, widget keys, rascunhos, total da viagem, saldo, subtotal ou ledger. Cada categoria tem um único contrato de entrada; valores derivados vêm de FIN02/FIN03B/scenario_total/LOG01D.

| Categoria | Entradas mínimas a conservar | Reconstrução |
|---|---|---|
| Moradia | ID/tipo da referência, campos FIN02 realmente usados, unidade, moeda, valor e componentes originais, elegibilidade de unidade inteira/dois adultos, janela original, meses cobrados, suplementos, taxas/dedução, caução, FX EUR/CHF, fonte/data/condições/fingerprint | housing_finance_hypothesis e housing_reconciliation_limit, sem recomputar com janela diferente |
| Itália | Variante, valores do editor por componente na moeda original, remaining allowance, airport allocations, distribuição aprovada, escopo das visitas e seus bilhetes, dias, FX, versão/fingerprint da evidência | italy_budget_preview com contrato original, sem usar uma variante atual diferente |
| Alimentação | Consumo diário, origem manual/REC08 e referência original, frequência, custo por saída, uso da verba histórica de restaurantes, FX, janela/cidade/cenário | adopt_food e scenario_total; manter componentes não personalizados como provisão |
| Tarifas | Destino canônico e cada direção explicitamente escolhida, registro original e condições, moeda/unidade/quantidade, fonte/data/fingerprint, janela, cidade, agrupamento e FX conforme contrato FIN06B | resolve_fares e projeção de passeios; retorno desconhecido permanece desconhecido |

O resultado runtime existente pode permanecer durante a transição, mas não deve possuir autoridade independente das entradas. Adotar e restaurar devem passar pela mesma validação e cálculo canônico, com teste de equivalência em centavos. Verificar se os contratos atuais têm todos os campos necessários (inclusive entradas italianas que hoje não são mantidas explicitamente). Não inventar campos ausentes para converter decisões legadas de sessão: preservar a sessão e informar necessidade de reconfirmação, sem exportar decisão não reconstruível como válida. Se houver migração de sessão durante atualização do app, testar ou documentar o limite; não confundir com migração dos arquivos v1, que não contêm decisões.

### P1.2 — Integridade, recuperação e compatibilidade são operações distintas

1. Validar estrutura/versionamento/plan_id, tipos exatos (bool não é número), limites de valores e tamanho, números finitos, campos permitidos, URLs e datas, IDs e cardinalidade; rejeitar conteúdo corrompido antes de alterar qualquer estado. Fingerprint detecta mudanças e protege a prévia, não autentica uma fonte nem prova autenticidade de um arquivo editável.
2. Restaurar as decisões originais e o roteiro atomicamente após validação, sem exigir que o escopo da decisão ainda coincida com o roteiro atual. Vincular à identidade ativa somente no runtime. Não exigir que o destino ainda esteja selecionado para aceitar um registro antigo estruturalmente válido: ele não participa da projeção e deve aparecer como órfão/revisável/removível.
3. Resolver compatibilidade semântica antes de calcular a projeção. Se a decisão for compatível e as evidências necessárias estiverem disponíveis e verificáveis, reconstruir com as entradas e o FX aprovados. Caso contrário, preservar as entradas, expor motivo específico e utilizar fallback histórico identificado ou custo pendente. Não calcular hipótese incompatível com a cidade, datas ou evidência atuais, nem bloquear recuperação de um plano válido por uma fonte indisponível.
4. Se a decisão antiga não puder produzir um subtotal reconstituível, mostrar suas premissas originais, sem inventar valor histórico ou exigir um resultado derivado para apresentar estado de revisão. Reutilizar os status existentes e adaptar os consumidores que pressupõem `record["value"]`. Testar fonte retirada, versão modificada, moradia incompatível, Itália redistribuída, tarifa removida e retorno à configuração original. Uma decisão volta a ser elegível somente após revalidação das condições originais; se a fonte mudou, requer confirmação explícita.
5. Moradia assistida privada: preservar snapshot mínimo aprovado sem consultar coleção privada automaticamente. Se a fonte necessária não puder ser revalidada na recuperação, manter decisão e sinalizar revisão, oferecendo o editor existente para reconfirmar; não descartá-la nem adotá-la silenciosamente. Distinguir ausência de confirmação de preço em 2027 (normal para toda hipótese) de ausência de evidência necessária para reconstrução.

### P1.3 — Migração, downgrade e recuperação explícita

- Leitor v1: validar o contrato antigo; ausência de decisões significa que a cópia não as contém, não que o usuário nunca as tenha adotado. Normalizar para v2 com seção vazia. Leitor v2: exigir seção financeira válida (mesmo vazia); não interpretar campo ausente/inválido como vazio. Rejeitar versão futura e combinação inválida de versão e campos. Uma recuperação de v1 na sessão nova sem decisões é transparente; não gravar a migração apenas pela leitura.
- Prévia de importação: indicar versão original, decisões adicionadas/substituídas/removidas por categoria e contagem de tarifas, incluindo comparação com as decisões atuais quando o TripPlan for idêntico. Se a cópia v1 substituir decisões existentes, apresentar alerta explícito e exigir confirmação pelo fluxo UX36 existente; não mesclar automaticamente. O cancelamento, falha estrutural ou prévia obsoleta não altera roteiro, decisões, status ou geração. Fingerprint canônico da cópia e das decisões atuais deve vincular confirmação à prévia, inclusive após remoção/adoção com revisão do TripPlan igual.
- Proteção de downgrade: preservar CAS `ifGenerationMatch`. A versão anterior que já leu v1 possui geração antiga e não pode sobrescrever v2 depois de sua gravação; a versão anterior que não leu o objeto não tem geração e só pode criar com precondição zero. Testar esses dois cenários com store simulado. Para o cliente novo, se uma leitura falhar por schema desconhecido, corrupção ou erro de acesso, bloquear escrita automática/manual sobre o objeto não recuperado; não marcar snapshot como salvo, não reutilizar geração obsoleta, não implementar overwrite forçado. Permitir backup local e recuperação explícita conforme o contrato atual. Não prometer que um cliente antigo conseguirá ler v2; eventual rollback operacional exige exportação segura, não downgrade destrutivo.
- Validar toda a cópia e reconstruir o estado em memória antes de publicar mudanças; recuperar sem gravar e sem ativar autosave, como no fluxo manual existente. Em conflito preservar a decisão local e oferecer os caminhos atuais de recuperação/salvamento após revisão. Não alterar ACL, namespace ou objeto GCS. Backup local continua explícito e sem criptografia; nunca publicar a seção financeira via planejamento legado.

### P1.4 — CTAs com intenção, escopo e editor definido

| Ação da Visão financeira | Destino funcional | Consequência permitida |
|---|---|---|
| Revisar passagens | Simulações, ajustes aéreos visíveis | Testar custo; não existe adoção persistível de passagens neste PR |
| Revisar Itália | Simulações, editor FIN03B da distribuição atual | Revisar/confirmar hipótese compatível |
| Personalizar alimentação | Simulações, controles de supermercado/refeições visíveis | Simular e, separadamente, adotar |
| Consultar imóveis | Cotações, roteiro atual/cidade/janela | Pesquisar e encaminhar via FIN05D |
| Revisar moradia adotada | Editor FIN02 da referência original, se disponível; caso contrário Cotações com aviso | Revisão sem remover/adotar automaticamente |
| Consultar passeios | Custos por destino na própria visão financeira ou detalhamento existente, aberto com contexto | Ver pendências, fontes e editar direção elegível |

Aproveitar `select_public_task`, `open_financial_quotes`, `request_reference` e o handoff existente. Se for necessário um campo de intenção adicional, deve ser efêmero, consumido uma vez antes dos widgets, validado por identidade, plano e escopo. Não apenas abrir uma tela com mensagem para procurar controle; o editor correspondente deve estar visível, inclusive após rerun, sem recorrer a JS/scroll frágil. A revisão de uma categoria já adotada deve permitir editar a partir de suas entradas sem remover adoção principal. Se o editor ou fonte estiver indisponível, informar e oferecer caminho de recuperação. Nenhum CTA altera o TripPlan ou a hipótese por si só.

### P1.5 — Entrada em Simulações, prioridade de contextos e reset

Usar a infraestrutura FIN05D/REC04, não introduzir outro modelo de alternativa. Resolver intenções antes da instanciação de widgets, com a seguinte precedência: reset explícito ou revisão contextual solicitada > handoff explícito de imóvel/cidade > rascunho compatível > inicialização pelo roteiro atual. Um reset não pode modificar adoções, rota ou lista; não usar limpeza de identidade para resetar simulação.

| Entrada | Comportamento |
|---|---|
| Primeira visita sem intenção | Base, dias Europa/Itália, cenário, FX e hipóteses compatíveis do plano atual; comparação FIN05C imediatamente visível e controles principais habilitados; diferença zero se mesmas premissas/cobertura |
| Retorno de Cotações ou navegação normal | Preservar rascunho FIN05D, inclusive editor/inputs compatíveis; não reinicializar automaticamente |
| Handoff REC04/FIN05D | Respeitar cidade/referência/duração encaminhada; invalidar apenas hipóteses locais afetadas conforme contrato existente |
| CTA de revisão do orçamento atual | Abrir editor correto no escopo atual, preservar alternativa anterior durante a revisão ou exigir confirmação antes de substituí-la; não herdar outra cidade |
| Alteração de cidade, dias ou período | Reutilizar invalidate_local_assumptions e resolve_adoptions; manter hipóteses independentes e indicar fallback |
| Restaurar alternativa | Descartar apenas rascunhos e ajustes exploratórios, reconstruir alternativa equivalente ao orçamento adotado atual; preservar decisões, plano e fontes |

Não definir `custom=True` indiscriminadamente em cada rerun nem manter dois estados de modo concorrentes. Avaliar e adaptar as suítes que interagem com `ux127_custom_simulation`; trocar a ação de habilitação por entrada direta e reset claro, preservando rotas legadas necessárias. A comparação atual já usa FIN05C e um slot antes dos controles; aproveitar esse componente e tornar a distinção roteiro/alternativa explícita, não duplicar o subtotal. Simulações que partem de outra referência histórica devem manter suas diferenças de premissas identificadas. Não alterar comportamento de outras áreas só para habilitar esta tela.

### P1.6 — Salvamento, remoção e status honestos

- Usar a mesma função de montagem da seção financeira para `_private_archive` (save/restore/dirty/preview) e exportação em `render_continuity_panel`; incluir decisões sempre, independentemente de incluir estudos ou rascunhos. O fingerprint persistido muda em adoções e remoções sem incrementar revisão global do TripPlan. A seção financeira não é contexto de navegação.
- Marcar alteração local após confirmação de adoção/remoção. Autosave usa opt-in existente e fingerprint; distinguir preparação, falha, conflito e geração confirmada. Não registrar sucesso de nuvem antes do retorno da geração; não confundir download, simulação ou exportação com save privado. Em falha, manter decisão na sessão e permitir retry explícito.
- Exibir estados separados de compatibilidade (adotada/parcial/revisão) e durabilidade (somente sessão/salva). Derivar confirmação de salvamento do snapshot reconhecido e identidade/plan_id atuais, não de um booleano permanente ou do status genérico do TripPlan. Se só houver fingerprint de archive completo, apresentar estado de salvamento do conjunto, sem afirmar que uma decisão específica foi salva quando não é demonstrável.
- Reidratação somente após limpeza do estado antigo em recuperação privada/local; trocar identidade ou planejamento não pode reutilizar registros, drafts, geração ou flags de salvamento indevidamente. Guardar fontes privadas apenas no archive privado ou backup local explícito, sem logs com valores pessoais.

### P2 — Refinamentos proporcionais ao escopo

| ID | Decisão |
|---|---|
| P2.1 | Preferir fingerprint semântico por referência usada quando o FIN02/FIN03B disponibilizar identificação confiável; mudança alheia no catálogo não deve invalidar decisão. Manter fallback conservador de versão geral se não houver identificação segura; fonte removida/alterada exige revisão. Não criar catálogo ou resolver disponibilidade futura. |
| P2.2 | Mostrar cobertura parcial por componente, especialmente supermercado adotado e restaurantes históricos; distinguir referência, hipótese, incompatibilidade e desconhecido. Não usar score/confiança nem tratar adoção como reserva. |
| P2.3 | Mostrar diferença aritmética da hipótese em relação ao fallback do mesmo roteiro e premissas de comparação, calculada pelo produtor/comparador existente (não valores hardcoded). Taxas/deduções reconciliadas, caução fora da despesa. Quando cobertura divergir, identificar diferença de parcelas conhecidas, nunca chamar economia. |
| P2.4 | Custos por destino em resumo direto: nome, ida/retorno, ingressos, pernoite e estado de preço, com detalhamento secundário de fonte/data/condições. Reusar destination_details e editor direcional; não inferir retorno, pernoite ou preço zero; viagens agrupadas continuam pendentes de percurso específico. |
| P2.5 | Validar/normalizar no limite da adoção/restore e reutilizar projeção por render quando possível. Medir benchmark existente; evitar trabalho repetido e I/O de fontes em cada widget sem comprometer invalidação. Sem cache global de dados privados, sem chave que misture conta/plano e sem abstração preventiva. |

## F. Plano de entrega revisado e matriz de aceite

Manter um único PR draft com commits independentes. Depois da autorização explícita para schema: (1) entradas reconstruíveis FIN06B; (2) archive v2 + leitor v1 e validação; (3) integração de save/restore/export/remoção e conflito; (4) cartões/CTAs; (5) simulações e custos por destino; (6) testes integrados, documentação e revisão. Os ajustes UX independentes podem ser desenvolvidos sem alterar o schema; não declarar continuidade pronta antes de concluir o contrato aprovado.

| Gate | Evidência exigida |
|---|---|
| P1.1 | Round-trip das quatro categorias; projeção original/recuperada igual em centavos; arquivo não inclui totais derivados; FX original preservado |
| P1.2 | Fonte ausente/modificada, janela/destino alterado, decisão órfã, fallback sem dupla contagem; plano válido recuperado mesmo com hipótese antiga |
| P1.3 | v1 sem/ com decisões atuais; alerta de perda, cancelamento/confirmar, v2 estrito, versão futura rejeitada; preview obsoleto com mesmo TripPlan; CAS concorrente e downgrade |
| P1.4 | AppTest de CTAs de moradia/Itália/alimentação/passagens/passeios, contexto e editor visível, nenhum efeito de adoção por navegação |
| P1.5 | AppTest primeira entrada com diferença zero em premissas equivalentes, troca de cidade e duração, handoff REC04/FIN05D, rascunho preservado, reset sem mutação |
| P1.6 | Store simulado: adoção e remoção mudam fingerprint sem alterar revisão do plano; save manual/opt-in, restart em nova sessão, conflito, export/import com e sem drafts, outra identidade/plano sem vazamento |
| P2.1–P2.5 | Evidência de fonte relevante alterada versus irrelevante conforme contrato; cobertura mista; diferenças reconciliadas; destinos pendentes; benchmark sem regressão injustificada |
| Jornada integral | Fixture pública Metz 10+60, cinco destinos válidos do FIN06A; moradia e alimentação adotadas explicitamente; Itália 15+60, revisão e adoção; destino conhecido, desconhecido, ingresso pago e remoção; comparação/reset; retorno de Cotações; paridade entre consumidores e restart quando aprovado |
| Segurança e regressão | Nenhum dado privado real, nenhum write de schema antes de aprovação, TripPlan e caminhos públicos inalterados; testes FIN02/03B/04A/05/06B e CI integral; sem enfraquecer testes, reserva única, caução separada, meta independente |
| UX visual | Capturas reais desktop e viewport estreito se houver navegador; verificar ações, clareza de estados, resultado comparativo e detalhes; caso indisponível, registrar limitação e não apresentar protótipo como evidência de execução |

Registrar resultados realmente executados, commits e links de CI, separando valores esperados de observados. Não confundir CI verde de documentação ou do FIN06B anterior com validação funcional do FIN06B1. FIN06C/FIN06D permanecem fora deste PR. Nenhuma alteração de schema ou código produtivo nesta revisão.

## G. Implementação incremental autorizada — estado da validação

A autorização subsequente do usuário permite evoluir o archive privado. A implementação inicial contém o contrato de entradas, seção financeira v1 dentro do archive v2, leitura retrocompatível, bloqueio de gravação após falha de recuperação, integração de backup/save/restore e prévia de remoção de decisões; TripPlan permanece na versão original. Moradia pública restaurada exige correspondência com a referência atual, além da verificação conservadora da versão do inventário; assistida privada recuperada exige reconfirmação, sem leitura privada automática. Itália é reconstruída somente com fonte e escopo compatíveis. Decisões órfãs de passeio podem ser removidas. Nenhum dado privado real foi utilizado.

Cartões e CTAs iniciais reutilizam os grupos da projeção e os editores existentes. A revisão de uma categoria exige consentimento antes de substituir uma alternativa em andamento. Reset é explícito e não remove adoções. A entrada direta genérica em Simulações ainda preserva o comportamento legado de habilitar personalização; a transição universal, revisão preselecionada de referência adotada, diferenças por categoria, resumo de destino e refinamento de desempenho ainda devem ser concluídos/validados. Os cartões não representam ainda o layout final. A versão original v1 é normalizada no import; a prévia identifica perda de decisões, mas ainda não exibe a versão de origem.

Foram adicionados testes de round-trip, incompatibilidade, migração, corrupção, fonte ausente, persistência simulada e handoff. A execução integral e a jornada completa em navegador continuam pendentes. Não declarar gates da seção F satisfeitos antes da CI e revisão. Manter draft e sem merge.

## H. Correções após review da implementação

A CI de c8aba3c executou 2.380 testes, com uma falha LOG02B3 de comparação de cartões entre modos distintos; os nove testes FIN06B1 passaram. Sincronizada a main antes das correções. A adoção agora valida o mesmo contrato input-only usado na exportação, antes de publicar a nova categoria ou referência direcional. A revisão italiana apresenta câmbio próprio e a moradia encaminhada, quando a referência original e a janela são equivalentes, apresenta câmbios, mensalidades, complementos e dedução anteriores sem restaurar consentimento. A alternativa é reinicializada quando o escopo muda e não existe rascunho ou handoff compatível. A comparação LOG02B3 usa o mesmo modo antes e depois da indisponibilidade do painel, mantendo as verificações anteriores. O dashboard apresenta impacto líquido de taxas de moradia e estado do salvamento do conjunto. Testes adicionais de rejeição antes da adoção e mudança de escopo foram incluídos. CI nova e testes dos editores completos ainda pendentes. Reconstrução repetida e fingerprint global italiano mantidos conservadoramente; não introduzir cache ou reinterpretação de fontes sem validação. Validação visual real continua pendente.
