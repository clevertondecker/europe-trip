# Ajuste integrado — revisão italiana e cobertura financeira

## Objetivo
Follow-up do #499 (mergeado): simplificar o ajuste de duração da Itália e resolver a origem das duas rubricas italianas sem valor na visão financeira. Não construir outro planejador, otimizador, ledger ou fluxo de confirmação.

## 1. Datas e revisão
- Reutilizar italy_starter_preview e as sugestões distintas de datas livres já existentes. Pré-selecionar somente sugestões validadas conjuntamente pelo fluxo existente; se não houver data, manter pendência manual. Permitir editar/manter/retirar data explicitamente.
- Identificar alteração como proposta, sem garantia logística. Não alterar plano oficial, orçamento oficial, datas salvas ou revisão antes da confirmação existente.
- Reaproveitar revisão financeira #499 e gates de grupos/descanso, calendário e identidade; manter cancelamento e persistência.
- Compactar o bloco, mostrar data anterior → proposta, dias antes/depois e destinos remanejados. Mensagens com nome legível, sem ID interno quando possível.
- Testar 15→11 e 15→12 dias em 65 dias totais, sugestões distintas, ausência de data livre, override e cancelamento, grupo incompatível e confirmação; atualizar AppTest anterior que pressupõe "keep".

## 2. Parcelas italianas sem valor
Causa confirmada em italy_financial_projection.py: researched_italy_estimate cria airport_transfer e other com listas vazias deliberadamente; não é somente configuração visual.
- Auditar ledger canônico, aéreo/transição, manual/adotado, catálogo de preços/traslados e bagagem. Atribuir cada trecho necessário uma única vez, com origem/destino, unidade, dois viajantes, premissas, evidência e vigência; não repetir transporte local/intercity ou aéreo. Usar referências já qualificadas antes de pesquisa pontual; não presumir aeroporto ou voo reservado.
- Diferenciar despesas necessárias ainda não cobertas de extras opcionais não selecionados; se uma parcela já estiver contemplada noutra rubrica, explicitar a atribuição e classificar adequadamente, sem somar novamente. Não usar zero ou not_applicable para desconhecido; não converter reserva genérica em preço observado. Se custo necessário carecer de dado, manter pendência explícita com ação simples e motivo; se escolha for necessária, reutilizar configuração existente, sem novos campos salvo necessidade demonstrada.
- Manter subtotal parcial, cobertura, contingência, proveniência e precedência manual/adotada. Alerta compacto e acionável; não ocultar lacunas para aparentar completude. Sem ajuste para caber em teto.
- Validar paridade entre revisão, cotações e visão financeira, troca de duração, no-double-count de traslados/bagagem, opcionais, ausência de referência, escolha manual e atualização da reserva.

## Gates
Revisar contratos canônicos vigentes; implementação em commits pequenos. Testes unitários e AppTest, replay de 65 dias, CI, capturas e review formal. Não mergear sem autorização. Se não for possível quantificar uma rubrica necessária com evidência defensável, documentar o dado faltante em vez de fabricar valor.
