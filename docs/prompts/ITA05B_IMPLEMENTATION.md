# ITA05B — Logística turística, combinações de visitas e evidências

## Contexto e regras comuns

Atue como Staff Software Engineer (Python/Streamlit), especialista em UX de planejamento de viagens e arquitetura pragmática. Este é um aplicativo pessoal, não uma agência, motor comercial de reservas ou plataforma de otimização de transportes. Referência da auditoria: main `885eb0a`. Antes de implementar, atualizar a branch com main, reler os contratos reais e as decisões dos PRs predecessores; não assumir que o código permanecerá igual.

Lua de mel: viagem turística itinerante de 10–15 dias, duas pessoas, Roma e Costa Amalfitana como referências de partida, sem base costeira fixa obrigatória, sem trabalho remoto. A temporada europeia é distinta: moradia temporária e trabalho durante a semana. Priorizar sequência de visitas, descanso, deslocamentos, bagagens e noites de hospedagem; custo de hospedagem apenas em faixas básicas ou valores manuais; sem pesquisa de coworking/internet, contratos de aluguel ou busca de hotéis individuais. Não impor trocas de hotel: oferecer alternativas quando a economia de deslocamento justificar o esforço.

Preservar ITA01–04, UX502 (wishlist única), TripPlan (autoridade), calendário existente, continuidade privada e orçamento oficial. Não inventar preços, disponibilidade, reservas, horários ou tempos de deslocamento para 2027. Separar fatos documentados, estimativas editoriais, premissas manuais e desconhecidos. Nunca converter seleção da wishlist ou geração de sugestão em visita confirmada, data ou despesa oficial. Adoção explícita e revisão dos impactos. Reaproveitar código antes de criar módulos, schemas, dependências ou abstrações. Não criar segundo planejador/calendário, lista persistida paralela ou motor financeiro. Manter contexto da Itália fora de REC03/REC08, cobertura e ranking de bases europeias. O PR inicial é apenas documentação e deve ficar draft; não implementar ou mergear sem autorização. A implementação futura deve incluir revisão rigorosa, testes adequados, CI e evidências visuais quando houver alteração de interface.

## Dependências e limite da entrega

Após A ou em paralelo apenas após alinhar o contrato de entrada. Entrega um modelo de leitura consumido por C e D; não persistir outro catálogo.

## Problema e contrato

Os três programas atuais em `data/italy_honeymoon_research_2027.json` são editoriais. `italy_honeymoon_model.py` já expõe `load_honeymoon`, `load_italy_transfers`, `related_italy_experiences`, `capri_base_reference` e referências de preços; `data/italy_transfer_risks_2027.json` e sugestões combinadas ITA02 são a primeira fonte. Auditar também dados de mapa, calendário e transporte existentes. Não transportar para Itália a matriz ferroviária de fins de semana da França.

## Implementação proposta

1. Inventariar os 10 destinos italianos, 39 experiências únicas (validar contagens atuais), grupos editoriais, tempos de visita (operador vs estimativa), esforço, localização, pontos de embarque, preços e fontes. Reutilizar IDs de atividades compartilhadas: visibilidade em várias cidades não significa visita repetida. Identificar transferências e trechos turísticos relevantes entre Roma, Salerno, Maiori, Minori, Amalfi, Ravello, Positano, Capri, Pompeia e Nápoles. A origem deve ser hospedagem/ponto de acesso real; duração porta a porta não é igual ao tempo do veículo.
2. Projetar insumos de leitura com origem, destino, modo, direção, duração/faixa quando sustentada, espera/última milha, temporada, fonte/data, confiança, condição de retorno e bagagens. Distinguir ida/volta, transferência de hotel de passeio, ferry/ônibus/trem, tempo parcial/total e custos por pessoa/casal/trecho. Não transformar ausência em zero, simetria ou impossibilidade; não afirmar horário/reserva para 2027. Somente complementar pesquisa quando uma lacuna afetar comparação concreta; evitar coleta de matriz quadrática completa ou arquitetura de ETL pesada.
3. Produzir combinações candidatas com justificativa e esforço: exemplos Amalfi+Ravello, Maiori+Minori, Pompeia como passeio separado, Capri condicionado a travessia e retorno; usar evidência real, não hardcode como regra universal. Respeitar visita mínima, atividades compartilhadas, chegada/saída, bagagens e pausas. Um grupo editorial não prova viabilidade diária; distinguir deslocamento conhecido, estimativa explícita e combinação a verificar.
4. Entregar funções puras, com fixtures pequenas e casos reais, capazes de avaliar trechos e grupos para uma sequência de hospedagens candidata. Contrato simples para C/D: stops/activities IDs, duração de visita e transporte separadas, status de completude, riscos/alternativas e referências rastreáveis. Não gerar calendário nem sugerir datas nesta fase. Não pesquisar hotel individual; apenas a localização da hospedagem influencia logística.
5. Painel compacto de evidências somente quando necessário para explicar alternativas; sem nova página de pesquisa paralela. Mostrar quais lacunas bloqueiam comparação, quais permitem sugestão condicionada e qual fonte precisaria ser consultada. Auditabilidade com contagens de cobertura, não meta arbitrária de 100% de pares.

## Critérios de aceite

- Testes de direção, conexão parcial, ferry sazonal, retorno não comprovado, bagagens, preços em unidades distintas, duração de visita sem deslocamento, grupos com atividade compartilhada e desconhecidos.
- Casos reais Maiori/Minori/Amalfi/Ravello e Salerno/Pompeia/Capri; validar fontes, datas e limites de comparabilidade; nenhum tempo inventado. Documentar pelo menos um caso em que não é possível afirmar a alternativa melhor.
- Funções determinísticas, sem rede no render, sem mutação de TripPlan/wishlist/orçamento. Medir custo de projeção e reutilizar cache somente se justificado. Cobertura europeia e recomendação intactas.
- Review de valor: há evidência suficiente para um piloto C? Se não, delimitar trajetos prioritários e não construir otimizador complexo sobre dados ausentes.

## Execução

Antes de começar, apresentar diagnóstico do código atual e plano de alterações/testes. Implementar somente após aprovação deste prompt. Ao final, review independente, correções, evidências e atualização do checklist; não fazer merge automático.
