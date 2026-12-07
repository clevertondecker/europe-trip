## FIN05C — Prompt revisado

**Status:** planejamento em draft, aguardar autorização. Depende de FIN05A e FIN05D integrados. Não depende de FIN05B/E. Atualizar main antes de implementar.

### Objetivo e limite de responsabilidade
Atue como Staff Software Engineer/UX Designer. Permitir comparar o roteiro salvo com uma alternativa transitória da viagem completa, sem memorizar números ou repetir pesquisa. REC08 continua sendo o comparador de cidades-base; não duplicar comparação de 34 cidades nem implementar múltiplos TripPlans/UX134. FIN05D já entrega handoff de imóvel ao simulador existente e consulta Cotações.

### Interface
- Comparação protagonista: lado a lado roteiro atual e alternativa com base, dias Itália/base, duração total, subtotal parcial, reserva e origem/limitações pertinentes. Roteiro salvo somente leitura. Alternativa editável e ação clara para restaurar.
- Diferenças por categoria (atual, alternativa, delta quando justificável, estado/proveniência). Distinguir parcela comparável, diferença aritmética das parcelas consideradas, custo desconhecido, provisão herdada e hipóteses não equivalentes. Quando custos ausentes ou escopos distintos, não exibir economia nem ranking; se mostrar delta aritmético, explicitar o que está faltando e não misturar com uma comparação equivalente. Igualdade de provisões não comprova custo de vida igual.
- Priorizar cidade-base, duração da temporada, moradia, alimentação e passeios; ajustes raros, câmbio, reserva, taxa/caução e hipótese italiana em personalização. Não preencher tela com campos desabilitados; oferecer ação de iniciar/restaurar alternativa. Meta financeira opcional, sem afetar subtotal.
- CTAs para Cotações e volta preservando o imóvel e hipóteses válidas de FIN05D/REC08. Duração italiana: aproveitar FIN03B/ITA03; somente permitir mudança com escopo consistente e aviso inequívoco quando provisão histórica não acompanha a duração. Não ratear silenciosamente 10 dias para 15, não criar nova hipótese automática.
- Memória de cálculo e referências históricas secundárias, preservar controles funcionais. Não usar números do exemplo como dados reais.

### Arquitetura
- `route_budget_model.py` e `budget_composition_model.py` são autoridade; `app.py` já calcula alternativa via scenario_total, compõe e chama render_route_budget. `current_itinerary_projection` permite leitura do roteiro sem widgets. Compartilhar agrupamentos do FIN05A; função pura de comparação apenas se necessária, diferenças por chave semântica e centavos.
- Risco confirmado: `route_budget_ui.py` usa um único fin04a_scope, remove chaves fin04a_ quando muda o escopo e monta widgets de faixa. Não montar esse editor duas vezes. Preferir projeção read-only do roteiro e única alternativa com widgets existentes; não tocar no escopo ativo ao ler baseline. Se faixa opcional não comparável, mostrar separadamente e sem dupla soma. Sem novo simulador/persistência de cenários.
- Reutilizar REC04/REC08, UX state, FIN02/FIN03B e handoff FIN05D. Preservar identidade, plano, janela, FX, retorno, estado de sessão e restauração; invalidação específica quando contexto incompatível. Garantir que origem de cidade, duração e hipóteses recebidas não sejam sobrescritas ao entrar.
- Se mesmo contexto/premissas, delta zero. Usar projeções reconciliadas e não uma terceira fórmula. Se indisponível, informar; não preencher com zero. Caução fora do subtotal. Respeitar limites do TripPlan salvo (65–75 dias, Itália 8–15) versus alternativa exploratória (base 40–80 atualmente); nunca adotar alternativa fora do domínio automaticamente.

### Testes e aceite
- Strasbourg 15+60, Mulhouse e Colmar, casal, moradia e passeios parciais; usar dados reais e hipóteses explícitas. Executar jornada dashboard → cotações → seleção/adoção FIN02 → comparação → alterar base/duração → identificar deltas e lacunas → retornar → revisar Itália → restaurar. Sem copiar valores, selecionar imóvel novamente ou mutar plano salvo.
- Testes de mesmos valores/delta zero, soma dos deltas de parcelas alinhadas, desconhecido, cobertura desigual, provisão herdada, dedução/centavos, fonte incompleta, janela, FX, meta opcional, hipótese italiana, restauração/conta e faixa. AppTest de navegação e consumidores reais, sem widgets duplicados ou perda de escopo. Regressões FIN01–05, UX94/127, REC03/04/08 e CONS01; CI completa e review.
- Validação visual desktop/estreita e estados vazios/parciais, capturas reais quando ambiente permitir. Registrar antes/depois e limitações. Ao final fazer validação da jornada inteira e decidir se B/E possuem lacunas concretas que justifiquem trabalho extra. Nenhum merge sem autorização.
