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

A seção proposta `financial_adoptions` pertence ao archive privado, com versão interna e plan_id. Não armazena e-mail ou token da sessão. O archive já suporta weekend_groups e destination_interests como seções opcionais. Propor archive schema 2 com leitor explícito v1/v2 (v1 normalizado para decisões vazias); versões futuras rejeitadas, downgrade para cliente antigo não garantido. Avaliar impactos nos testes de exportação e compatibilidade de fingerprint. O objeto existente é vinculado ao proprietário via private_continuity_store e usa geração GCS; não criar novo objeto ou nova API. O archive local exportado é texto sem criptografia e pode conter referências privadas: consentimento e aviso existentes. Não escrever nada no GitHub público além de código e fixtures.

Formato conceitual, não contrato aprovado:

- Seção com schema_version, plan_id e registros tipados por categoria e destino. Escopo semântico original, incluindo datas/distribuição/grupos; manter hipótese incompatível para revisão. Normalização JSON de listas/tuplas explícita, não comparação ingênua pós-roundtrip.
- Moradia: snapshot mínimo dos campos de entrada validados por FIN02 (referência, unidade, moeda, valor, janela, taxas, utilidades, caução, mensalidades, suplementos, dedução, FX, condições e fingerprint). Não guardar todos os resultados h derivados; recompor através de housing_finance_hypothesis. Referência assistida continua privada, alteração ou ausência de evidência requer revisão; não carregar coleção privada automaticamente.
- Itália: guardar variante, valores originais, remaining allowance, airport allocations, distribuição/visitas, FX, fingerprint do conteúdo e componentes de evidência necessários para validar a decisão. Recomputar por italy_budget_preview; se pesquisa mudou, manter record para revisão, fallback histórico, sem repreçar silenciosamente.
- Alimentação: entradas do FIN06B (consumo, frequência, custo por saída, origem REC08 ou manual, FX), não subtotal.
- Tarifas: observações escolhidas por sentido, condições, unidade original, data, fonte e escopo; revalidar membership atual com LOG01D. Não inventar retorno, nem persistir subtotal.
- Validação estrutural estrita, campos permitidos, números finitos/limites/URLs/datas, categoria e ID, rejeitar tampering/duplicatas, tamanho máximo do archive existente. Validação de compatibilidade é distinta de integridade: fonte antiga ou roteiro alterado -> review, nunca ativação automática.
- Reidratar somente depois de limpar estado financeiro anterior, rebind ao token da conta ativa, vincular ao plano importado, nunca herdar outro plano. A recuperação manual continua explícita e local. A recuperação de outro plano substitui seção inteira, não mescla.
- Toda adoção/remoção altera fingerprint das decisões, dirty state e status; autosave apenas se opt-in existente. Save manual usa geração atual; conflito não sobrescreve e preserva sessão. Preview de restore inclui alterações financeiras, guarda fingerprint da decisão atual e da cópia; rejeita preview obsoleto. Plano puro/exports públicos não recebem hipótese. Não persistir drafts FIN05D/FIN04A, caches nem widget keys. Não aumentar limite de tamanho sem motivo.
- Mecanismo de storage atual é um snapshot por proprietário, não uma biblioteca de múltiplos arquivos; isolamento por plan_id não implica recuperar simultaneamente vários planos arquivados. Importar outro plano exige consentimento e substitui o atual. Sem ampliar armazenamento neste PR.

## C. Integração funcional incremental

1. Expor cards por categoria a partir de dashboard_projection, com estado adotado/review/provisão e CTA. Moradia -> Cotações atual; custos de voo, Itália e alimentação -> Simulações com escopo atual e foco explícito; passeios -> composição canônica, não outro cálculo. Expor valor bruto de grupo e deduções separadas; não chamar gross de líquido. Remoção deve usar FIN06B.
2. Entrada direta em Simulações cria alternativa equivalente ao roteiro, preservando rascunho em navegação de retorno. Manter controles existentes e modo oficial como retorno/reset explícito; investigar compatibilidade de testes e handoffs REC04/FIN05D. Comparação FIN05C acima de inputs; preservar escopos, reserva/caução e alertas. CTAs não adotam nada. Não resetar alternativa de forma silenciosa.
3. Simplificar detalhe por destino e agrupar textos técnicos sem perder fontes/pendências. Não alterar contrato do comparador ou benchmark. Não redesenhar globalmente.
4. Diferenciar utilizar na alternativa/adotar, retornar a dashboard e evidenciar mudança. FIN06B1 não cria novos adaptadores de passagens/seguro/urbano.

## D. Validação e gates

Após aprovação do schema, executar migração v1/v2, round-trip de valores e escopos, restauração e revisão, owner/plan swap, conflito, snapshot inválido, remoção, preview obsoleto, ausência de private/public leakage. AppTest com dados públicos/sintéticos: Metz 60+10, cinco destinos (fixture FIN06A), moradia, alimentação, Itália 15+60, conhecido/desconhecido/ingresso/remover, comparação e reset, Cotações ida e volta. Centavos, reserva única, caução separada, diferenças de premissas, meta independente. Não alegar validação de navegador/produção sem execução real. Revisar telas desktop e estreita se houver navegador; se não, registrar limitação e deixar validação visual para usuário. CI integral e benchmark, sem merge automático.

FIN06C: pesquisa direcionada de lacunas após adoção acessível e persistente, especialmente tarifas/retornos dos destinos reais, custos locais, moradia e Itália; não pesquisa em massa aqui. FIN06D: consolidação visual mais ampla, não bloqueia integração funcional básica. Este documento não é aprovação de schema.
