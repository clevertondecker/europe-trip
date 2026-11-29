# Minha lista — fotografias e densidade visual

## Diagnóstico
A tela UX502 renderizava nome, país, disponibilidade, prioridade e remoção,
mas não chamava o mecanismo de fotos de UX501. A versão inicial (#100,
579eb8e), REC01B (9e266ee), UX82 (6deeb0f) e UX91 (8f7dd9a) consultadas
já utilizavam a linha textual. UX91 previa miniatura opcional; não foi
confirmado um commit que tenha removido fotografias da wishlist.

## Solução
- Uma única função de resolução de imagens utilizada por ambas as telas:
  recursos locais, editoriais, curadoria e cache de consultas existentes.
- Cartões em duas colunas com miniatura, crédito, prioridade e status;
  sem novos contratos de domínio, widgets de estado ou fontes de fotos.
- CTA contextual e comparação lado a lado; erros/backup preservados.
- Lotes de até 25 consultas para listas grandes. A resolução dinâmica
  continua sujeita à política de identidade e cache existente.
- A importação local evita o ciclo de inicialização com a navegação UX501.

## Validação
Testes de resolução compartilhada, fallback, imagem real local, chaves de
widgets, prioridade, navegação, remoção e invariância do plano. A suíte
existente cobre persistência e handoff. Validação responsiva em navegador
real e screenshots não foram executados no ambiente de edição remota.
