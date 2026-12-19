## Objetivo
Permitir editar manualmente a classificação de qualquer dia do roteiro, inclusive transformar o dia 06 de Roma em deslocamento para outro destino, sem depender da geração de sugestões.

## UX
- No editor existente, adicionar Tipo de dia: chegada, transporte, passeio, dia livre, descanso (preservar outros tipos existentes).
- Permitir título personalizado e observações.
- Para chegada/transporte, exibir destino (seleção de cidades existentes, com opção de informar outro destino), origem sugerida pela etapa atual e meio de transporte: avião, trem, ônibus, carro, barco, outro ou não definido.
- Ícone conforme modal (avião, trem etc.); cor semântica de deslocamento, consistente com a paleta atual. Exibir origem → destino quando conhecidos. Não repetir rótulo no cabeçalho.
- Exemplo: Dia 06 · 🚆 Roma → Florença. Modal trem, destino Florença, cor de transporte.
- Campos condicionais, sem criar nova tela; salvar/cancelar e restaurar classificação automática.

## Prompt de implementação
Inspecionar primeiro o modelo canônico do roteiro, editor diário, organizador de visitas, geração de sugestões e persistência. Reutilizar componentes e enums existentes; adicionar apenas campos opcionais necessários para override manual, destino e modal, com compatibilidade retroativa. Separar classificação manual da sugerida; regeneração não deve apagar overrides. Não criar visitas, reservas, custos ou etapas automaticamente ao editar um dia; não alterar plano oficial ou duração sem ação explícita. Se houver conflito com etapa existente, informar sem modificar silenciosamente. Preservar experiências e observações, inclusive ao trocar tipo; evitar exibir dados de transporte irrelevantes em dias não logísticos. Usar ícones e tokens de tema existentes, com fallback neutro quando modal não definido. Verificar persistência após reload e isolamento por roteiro/dia. Evitar refatorações amplas.

## Critérios de aceite
- Dia livre de Roma pode virar transporte de trem para outro destino, salvar e manter cor/ícone/destino após recarregar.
- Trocar trem por avião altera ícone; outros modais funcionam; modal não definido não assume avião.
- Alterar título, destino e observações funciona; cancelar não persiste; restaurar automático funciona.
- Dias antigos continuam renderizando; sugestões não sobrescrevem alterações manuais; experiências preservadas.
- Sem alteração involuntária de orçamento, reservas, duração ou plano oficial.
- Testes unitários de classificação/renderização/persistência e regressão do editor e geração de sugestões; revisão visual desktop/mobile.

## Estado
PR de planejamento: implementação e testes pendentes.