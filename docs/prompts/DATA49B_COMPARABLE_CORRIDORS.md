# DATA49B — Corredores comparáveis para decisão de base

## Objetivo
Destravar uma primeira comparação indicativa defensável para REC12D2 (#365), não maximizar cobertura. Baseline DATA49A (#368): 34 bases, 13 destinos, 55/204 hipóteses sem lacuna documental, 0/204 com todos os trechos selecionados/recuperados. Contexto não é qualificação.

## Método
1. Leia REC12D1, DATA49A, rec12c_grouped_outings_model.py, contratos REC11/REC06 e rail_temporal_contract/rail_transfer_contract. Reuse seleção existente e auditoria; não crie roteador, nova escala de confiança nem novo armazenamento preventivo. Use cesta pública e mantenha plano privado intacto.
2. Primeiro corredor Strasbourg–Obernai, depois Colmar–Riquewihr, depois Interlaken–Lauterbrunnen. Piloto Mulhouse, Colmar, Strasbourg; Sélestat se ajudar. Para base B e destinos A,C, pesquisar B→A, A→B, B→C, C→B, A→C, C→A. Quando base coincide com destino, separar mobilidade local desconhecida; nunca assumir zero. Comparar mesmo grupo e denominador.
3. Priorize operador e tabelas oficiais; registre URL, data consultada, data/validade, estação/parada exata, sentido, tipo de duração, serviço, partida/chegada, transferências e restrições. Use tabelas da mesma natureza; não misture mínimo, média, viagem datada, prefixo parcial, trem/ônibus incompatíveis. Fonte dinâmica sem data reproduzível continua pista/contexto. Não inferir simetria, equivalência de estação ou operação 2027. Não somar mínimos como cronograma.
4. Audite o contrato real para cada par. Só admitir no modelo quando a evidência cumprir contrato já existente. Se houver incompatibilidade, registre motivo e mantenha lacuna; não afrouxe REC11/REC06 nem promova contexto por conveniência. Comparação indicativa de esforço não implica viabilidade, economia real ou retorno confirmado. Operacional requer amostra inteira datada com janelas compatíveis.
5. Relatório por grupo/base com pares requeridos, evidência admitida ou rejeitada, cobertura comum e decisão de avançar D2 ou pesquisar. Stop após primeira fatia defensável; se nenhum grupo, declarar o bloqueio. Sem ranking novo, orçamento, persistência, TripPlan, REC12B, UX48 ou mudanças no formato compartilhado.

## Aceite
Testes de direção, estação, ausência, mistura semântica e não mutação; auditoria real e benchmark se houver código. Verifique HEAD antes de escrever, sincronize main preservando alterações concorrentes, review do diff e CI integral. Draft até review; sem merge automático. D2–D4 permanecem separados.
