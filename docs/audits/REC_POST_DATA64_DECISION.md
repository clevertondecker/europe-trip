# Auditoria de decisão pós-DATA64 — REC / LOG / FIN

Base imutável da inspeção: 54cf7a476ac9e177013a95db9828198d68e53f2c. Objetivo: identificar resíduos que influenciam escolha da base, sem recriar motores, coletar dados, mudar pesos, orçamento ou plano oficial. Cesta pública REC12 de 13 destinos, cenário original e Paris imperdível. Não representa o plano privado nem a seleção ativa. Foco comparativo explícito: Colmar, Sélestat, Strasbourg, Mulhouse, Saint-Louis, Saverne e Metz; as 34 bases permanecem no diagnóstico de descoberta. AGENTS.md e política habitual respeitados.

## Inventário e reuso

| Contrato | PR | Parecer inicial |
|---|---|---|
| REC10 / REC12B / REC13A | #295 / #361 / #423 | Qualificação estrita, proximidade gradual, descoberta com lacunas e escopo confirmado já existem. |
| REC11A/B/C | #308 / #309 | Elegibilidade por finalidade e diagnóstico; não substituir evidência por pontuação. |
| DATA46B / DATA50A / DATA51A | #327 / #373 / #396 | Viés de cobertura e suficiência integrada já auditados; rerodar sobre main, não criar nova matriz. |
| LOG01A/B / DATA51C3 / DATA64 | #343 / #344 / #399 / #445 | Resolução compartilhada, comparação direcional e sensibilidade já existem; revisar consumo, não pesquisar indiscriminadamente. |
| REC08/09 / LOG01D / UX135A/B / UX136BC | #290 / #291 / #349 / #350 / #351 / #405 | Economia e comparação orientada à decisão; não criar ranking composto. |
| FIN06C2 / FIN07A/B/C | #412 / #429 / #433 / #435 | Referências, estimativas fundamentadas e diagnóstico de rubricas faltantes; não confundir custo comparável de bases com orçamento adotado. |
| REC12D3 / REC12D4 | #366 / #367 | D3 mergeado; D4 ainda aberto, sem merge. Revisar necessidade e implementação real antes de abrir substituto. |

## Achados estáticos e hipóteses

1. **Restrição de Paris (requisito funcional a validar, não defeito do contrato atual).** REC10 qualify usa must_pending = must - assessed; must_long é diagnóstico; classify_signals não veta um destino obrigatório acima de 180 min isoladamente. REC13A é descoberta, nem mesmo lacuna obrigatória veta candidata forte. Paris imperdível não equivale a Paris em <=180 min. Preservar a categoria canônica e distinguir limite explícito de tempo (ida e retorno? critério a aprovar) e desconhecido de incompatível. DATA64 registra Saint-Louis 185/217, sem evidência nova. Medir impacto na cesta pública, não alterar prioridades ou filtros implicitamente.
2. **Granularidade da proximidade (trade-off).** proximity_units satura em 120 min; 30/60/90/120 têm crédito igual. A prioridade pondera cobertura e REC02 médias comparáveis, não a contribuição gradual REC10. REC13A ordena grupos por proximity_scope, assessed e assessed_weighted; lacunas não são imputadas, mas reduzem numerador de escopo. O grupo de descoberta não é ranking global. Comparar contagens cumulativas de ida e bilateral nas mesmas cestas e os dois denominadores de proximidade; não inferir motivo exato da escolha privada de Colmar.
3. **Detalhes de amostra ferroviária limitados a prefixo (bug de apresentação candidato a correção isolada).** practical_trip_comparison_model.direction, linha 121, só chama composed_rail_detail e emite sample_departure/arrival para IDs data53-gtfs-. Catálogo REC06 tem 295 composições ferroviárias, oito nesse prefixo; demais não necessariamente são selecionadas. Não declarar 287 regressões de runtime: medir apenas composições realmente selecionadas, usando o mesmo vínculo origem/destino/fonte/duração/semântica e qualificação. Alerta morning_return_sample também requer papel de retorno para não rotular ida matinal como retorno. Reutilizar contrato COMPOSED_KIND e validação compartilhada se confirmada necessidade; não duplicar parsing ou validar por prefixos. Testes de composição DATA63 selecionada, histórico anexado, amostra matinal de ida vs retorno, e efeito em fontes/UI.
4. **Fronteira econômica (não defeito demonstrado).** REC10 economics_included_in_qualification=false por contrato; REC08/UX136BC comparam rubricas equivalentes, hipóteses de moradia separadas das cotações. FIN07 compõe o orçamento efetivo com regras de adoção. Maior cobertura não autoriza escolha automática, subtotal parcial não é economia. Medir rubricas faltantes e escopo; não somar provisões ou criar score global.
5. **Capacidade e decisão (verificar antes de implementar).** DATA51C3 fornece aproximações, não prova de ida/volta operacional. DATA64 separa janelas nominais curtas. D3/D4 devem ser revistos em relação aos produtores e UI atuais; evitar duplicação de organizador ou comparação.

## Execução

Workflow dedicado somente diagnóstico: reutiliza tools.audit_rec13a_discovery e tools.audit_data51a_decision_readiness nos dois cenários. Um probe estreito usa recommend_bases + project_discovery + project_selected_logistics + project_economics sobre o mesmo escopo, em lotes de até cinco bases com Colmar em comum. Exporta parâmetros e denominadores, faixas cumulativas, Paris, cobertura e proveniência de composições realmente selecionadas e rubricas econômicas. Sem nova política. Resultados pendentes de CI; não declarar resultado privado, ranking robusto, suficiência econômica ou validação de 2027.

## Gate e proposta de sequência

Após execução, classificar achados por materialidade e verificar D3/D4; registrar resultados e review formal antes de qualquer merge. Se confirmado, primeiro corrigir exposição das composições no consumidor existente (sem alteração de qualificação). Em seguida, propor restrição de Paris explicitamente configurável, com estados atende/não atende/indeterminado, e teste de sensibilidade da proximidade sem mudança automática. Só alterar UX/economia se o diagnóstico demonstrar falha concreta de integração. Não aprovar mudança de pesos, adoção de base ou pesquisa externa por esta auditoria.
