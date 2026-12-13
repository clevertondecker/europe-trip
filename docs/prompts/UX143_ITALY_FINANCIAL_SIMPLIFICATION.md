# UX143 — Simplificação financeira da Itália

Único PR. Base: UX142 (74968a4). Objetivo: apresentar o orçamento, comparar hospedagens e editar hipóteses sem expor IDs técnicos. Preservar ledger, margens, regras de adoção e chaves de sessão.

## Implementação
- Faixas por cidade: ler exclusivamente parcelas de hospedagem reconciliadas com o ledger e associar ao identificador da oferta existente. Usar planning_range do catálogo, não escolher novos hotéis ou atualizar preços. Faixas são cenários indicativos de substituição (podem ter inclusões diferentes), não teto; taxas permanecem em rubrica própria. Não inventar faixa ausente; não somar faixa parcial como total completo.
- Visualização comum em reais, noites e diária do casal, valor considerado, participação, diferença de alta e fontes. Detalhes técnicos recolhíveis.
- Pesquisa: cidades do roteiro em primeiro lugar, comparação com preços e condições acessíveis, preparar valores explicitamente e revisar antes de aplicar; demais cidades continuam acessíveis. Preservar seleção, escopo, rascunhos, confirmação e adoção; não migrar estado sem evidência.
- Editor: linguagem de produto, instruções compactas, nenhuma aplicação automática. Manter condições relevantes e distinção entre simulação e roteiro salvo.
- Testes: casos com faixas completas/parciais, manual/agregado, múltiplas tarifas por cidade, reconciliação, renderização segura, navegação e regressão. CI, QA visual e replays FIN07A/08/09C/09D/10 antes de review final. Não mergear sem autorização.

## Limites
Não ampliar catálogo, motor financeiro ou persistência. Se faltar evidência, declarar limitação. A comparação de referências não é cotação.
