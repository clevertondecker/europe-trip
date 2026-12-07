# FIN05B — Insights financeiros e maturidade das estimativas

**Status:** proposta para avaliação. Não implementar nem mergear sem autorização explícita. Depende do FIN05A integrado à main. Base analisada: 7b9503d.

## Prompt de implementação
Atue como Staff Software Engineer Python/Streamlit, UX Designer e especialista em modelagem financeira pragmática. Evolua o dashboard FIN05A para interpretar os dados da viagem: o casal deve entender quais despesas merecem atenção, o que ainda não conhece e onde uma pesquisa pode alterar a decisão. O orçamento é uma estimativa parcial, não uma cotação fechada nem um limite de R$60/70 mil.

## Experiência e prioridades
- Seção compacta "O que merece sua atenção", com até 3–4 insights relevantes, ordenados por impacto e necessidade de validação. Exemplos: maior rubrica e participação no subtotal; moradia de longa duração ainda provisionada; Itália com duração diferente da provisão; passeios com referências parciais; base fora da França; caução desconhecida (caixa, não despesa).
- Para cada insight, explicar fato, implicação e ação possível. Mostrar economia apenas como sensibilidade explicitamente hipotética (ex.: 10% da rubrica), nunca como desconto disponível ou promessa. Não sugerir uma cidade mais barata sem evidência comparável.
- Estado de maturidade por categoria, com valor considerado, origem, escopo e lacunas relevantes. Distinguir provisão histórica, referência parcial/documental, hipótese manual, cotação pesquisada/adotada, contratado/confirmado somente quando houver prova explícita, e desconhecido. Reserva é recurso protegido, não preço pesquisado; caução é necessidade de caixa separada. Se uma rubrica tiver múltiplas origens, exibir a composição mista, não promover toda a rubrica para o melhor estado.
- CTA contextual para Simulações, pesquisas de hospedagem, transporte, Itália ou cotações, reutilizando handoffs existentes e evitando links mortos. Se não existir rota apropriada, mostrar ação informativa até FIN05D/E.
- Não criar score de confiança ou porcentagem de cobertura arbitrária. Contagens só quando o denominador e o universo forem explícitos (categorias, nunca mistura de mensagens com despesas).

## Arquitetura
- Aproveitar financial_dashboard_model/UI definidos no FIN05A, route_budget_model.py, budget_composition_model.py e seus campos origin/detail, pending, conditional, other_pending, price_state, italy_reference_days, italy_hypothesis_adopted, deposit_brl, confirmed_2027.
- Antes de implementar, auditar tipos de origem efetivamente disponíveis: provisão, reprecificação, ajuste manual, hipóteses FIN02/FIN03B, referências parciais, conciliação, valores desconhecidos. Não inferir confirmação pela existência de número ou texto genérico "cotação". Preferir metadados semânticos estruturados e retrocompatíveis quando origem textual não permitir distinção segura; documentar fallback conservador. Não duplicar o modelo financeiro, não classificar pelo valor monetário ou por substring ambígua.
- Gerar regras determinísticas, funções puras e teste por regra; preferir extensão pequena dos módulos FIN05A ou módulo específico apenas se responsabilidade justificar. Ordenação estável por relevância, com deduplicação semântica. Separar avisos de disponibilidade de preços, limitações logísticas, diferenças de duração e validação de fonte.
- Limitar insights ao contexto do roteiro e hipóteses que efetivamente compõem o subtotal. Evidência disponível mas não adotada deve ser oportunidade de pesquisa, não gasto confirmado. Não buscar preços nem usar LLM.

## Critérios de aceitação
- Leitura rápida das prioridades, sem repetir todo o ledger e sem falsos alertas em plano sem passeios.
- Valores e percentuais derivados da projeção reconciliada; denominador válido e rótulo correto quando houver deduções/zero. Sensibilidade explicitamente hipotética e calculada em centavos.
- Indisponibilidade, plano sem destinos, preço desconhecido, seleção antiga, base estrangeira, duração italiana alterada, fonte snapshot/live, origem mista, hipóteses manuais e caução tratados com segurança.
- Maturidade não confunde valor pesquisado, adotado e contratado; não altera o subtotal nem o estado salvo.
- Ações direcionam ao contexto relevante, respeitando conta, roteiro e filtros; não expor cotações privadas nem carregar dados privados automaticamente.

## Testes e entrega
Testes unitários das regras, precedência, deduplicação, proveniência, estados mistos, sensibilidade e ranking; AppTest com dashboard real, CTA, estados parciais/indisponíveis e paridade com FIN04A. Reexecutar testes FIN05A, CONS01, FIN04A e CI completa. Verificar visualmente densidade, linguagem e contraste em navegador quando disponível; documentar limitações. Review antes do merge.

## Fora do escopo
Simulador comparativo (FIN05C), adoção de evidências/cotações (FIN05D), nova navegação (FIN05E), coleta externa, previsão probabilística, alterações financeiras ou persistência. Atualizar branch com a main após FIN05A antes de iniciar; manter draft até autorização e validação.
