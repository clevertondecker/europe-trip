# ITA05E — Custos básicos, continuidade e validação ponta a ponta

## Contexto e regras comuns

Atue como Staff Software Engineer (Python/Streamlit), especialista em UX de planejamento de viagens e arquitetura pragmática. Este é um aplicativo pessoal, não uma agência, motor comercial de reservas ou plataforma de otimização de transportes. Referência da auditoria: main `885eb0a`. Antes de implementar, atualizar a branch com main, reler os contratos reais e as decisões dos PRs predecessores; não assumir que o código permanecerá igual.

Lua de mel: viagem turística itinerante de 10–15 dias, duas pessoas, Roma e Costa Amalfitana como referências de partida, sem base costeira fixa obrigatória, sem trabalho remoto. A temporada europeia é distinta: moradia temporária e trabalho durante a semana. Priorizar sequência de visitas, descanso, deslocamentos, bagagens e noites de hospedagem; custo de hospedagem apenas em faixas básicas ou valores manuais; sem pesquisa de coworking/internet, contratos de aluguel ou busca de hotéis individuais. Não impor trocas de hotel: oferecer alternativas quando a economia de deslocamento justificar o esforço.

Preservar ITA01–04, UX502 (wishlist única), TripPlan (autoridade), calendário existente, continuidade privada e orçamento oficial. Não inventar preços, disponibilidade, reservas, horários ou tempos de deslocamento para 2027. Separar fatos documentados, estimativas editoriais, premissas manuais e desconhecidos. Nunca converter seleção da wishlist ou geração de sugestão em visita confirmada, data ou despesa oficial. Adoção explícita e revisão dos impactos. Reaproveitar código antes de criar módulos, schemas, dependências ou abstrações. Não criar segundo planejador/calendário, lista persistida paralela ou motor financeiro. Manter contexto da Itália fora de REC03/REC08, cobertura e ranking de bases europeias. O PR inicial é apenas documentação e deve ficar draft; não implementar ou mergear sem autorização. A implementação futura deve incluir revisão rigorosa, testes adequados, CI e evidências visuais quando houver alteração de interface.

## Dependências e limite da entrega

A–D integrados. E pode revisar contratos de C desde o início, mas validação conjunta somente após integração; nenhuma aprovação antecipada.

## Objetivo

Dar visão financeira suficiente para decidir se o roteiro cabe no orçamento, sem transformar a lua de mel em pesquisa de moradia. Usar ITA03 como referência, não aprofundar levantamento de imóveis, trabalho remoto ou hotéis específicos. Auditar `italy_budget_ui.py` FIN03B, `italy_housing_model.py`, `italy_housing_ui.py`, `italy_honeymoon_model.py` (ticket_sample, priced_visit_scope, manual_italy_cost, italy_budget_preview, fingerprint), `official_budget_model.py`, `continuity_archive_model.py`, `trip_plan_model.py`, `continuity_ui.py` e calendário.

## Implementação proposta

1. Adaptar cálculos existentes à lista ordenada de hospedagens de C, preservando compatibilidade das propostas legadas (uma base costeira). Diária de casal por estadia, noites, taxa quando conhecida; referências históricas simples de ITA03 ou hipótese manual rotulada, sem fingir cotação para data. Total = noites × diária com unidade clara, somar taxas conhecidas; não comparar estadias incompatíveis como se fossem equivalentes. Falta de valor é desconhecido, zero só se explícito. Se preço incompleto, exibir subtotal conhecido e pendência, não total fictício. Não exigir seleção de hotel para sugerir roteiro.
2. Separar hospedagens, alimentação aproximada, ingressos/experiências, deslocamentos/transferências e demais provisões. Reutilizar preços ITA02 por casal/unidade e escopo de visitas; evitar duplicar atividade compartilhada, traslado aeroporto, bilhetes já cobertos ou provisão global. Não somar automaticamente o custo italiano por fora da verba italiana existente; preservar FIN03B, confirmação de substituição explícita e fingerprint vinculado à proposta, valores, câmbio e escopo. Custo de 2027 não confirmado.
3. Mostrar na comparação e timeline D resumo simples de custo (faixa se sustentada, subtotal parcial, lacunas), impactos da alteração de dias e custo de trocas de hotel quando documentado. Nenhum ranking financeiro complexo, nem pesquisa de coworking. Detalhes avançados ITA03 permanecem opcionais em Simulações.
4. Testar adoção/recuperação/concorrência e continuidade do modelo C, incluindo backup legado e novo, revisão privada, troca de conta e mudança de roteiro, limpar estado financeiro apenas quando devido. Importar wishlist isolada não deve apagar hipótese financeira independente; alterar noites/estadia ou visita que afete custo exige reconfirmação, sem apagar escolhas oficiais. Se proposta nova ainda não for suportada por cálculo legado, impedir adoção financeira até validação, nunca fallback incorreto. Validar total de dias da viagem e impacto explícito da etapa europeia.
5. Revisão final integrada: fluxo Descobrir → Minha lista → Planejar Itália → preferências → alternativas → timeline → revisão → adoção → Organizar → salvar → orçamento. Usar dados reais do catálogo e conta fictícia, comparar baseline europeu e italiano antes/depois. Medir tempo de projeção, geração e interação sem rede; olhar distribuição/mediana e quantidade de candidatos, não impor thresholds arbitrários. Consolidar auditoria, testes e screenshots; corrigir regressões ou documentar limitações não bloqueantes com autorização.

## Critérios de aceite

- Testes de 2–4 hospedagens, mesma cidade em estadias distintas se permitido, noites corretas, preço parcial, taxas, zero manual, unidade casal/pessoa, atividade compartilhada, alocação de aeroporto, moeda, alteração de duração, confirmação stale e idempotência. Paridade das propostas legadas e orçamento oficial não alterado até confirmação.
- AppTest e teste de fluxo completo com wishlist mista (Roma, Maiori, Interlaken, Strasbourg, Freiburg), destinos descartados e restrições manuais; isolamento REC03/REC08/UX132, recomendações/34 bases e calendário europeu. Testes de restore/conta e erro de gravação.
- Screenshots dos estados e revisão UX D em navegador real; se impossível, declarar pendência e não marcar como feita. CI completa no HEAD atualizado, benchmark registrado, review de arquitetura e valor. Não mergear automaticamente; entregar relatório do que foi implementado, o que é referência e o que continua pendente para 2027.

## Execução

Antes de começar, apresentar diagnóstico do código atual e plano de alterações/testes. Implementar somente após aprovação deste prompt. Ao final, review independente, correções, evidências e atualização do checklist; não fazer merge automático.
