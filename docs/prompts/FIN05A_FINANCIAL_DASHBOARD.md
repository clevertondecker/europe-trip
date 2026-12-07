# FIN05A — Dashboard financeiro visual e orientado à decisão

**Status:** proposta para avaliação do proprietário. Não implementar, marcar ready ou mergear antes de autorização explícita. Base analisada: main `7b9503d` (FIN04B + CONS01).

## Prompt de implementação
Atue como Staff Software Engineer Python/Streamlit e UX Designer especializado em planejamento de viagens pessoais. Implemente a primeira etapa FIN05 para o casal que viajará em 2027: lua de mel na Itália e estadia prolongada em uma cidade-base europeia, com passeios. O usuário precisa entender o orçamento em poucos segundos, sem um teto artificial de R$60/70 mil. As capturas atuais revelam excesso de legendas de mesmo peso, grandes espaços vazios, números sem contexto e seções recolhidas que escondem informação decisória.

## Objetivo e experiência
Na Visão financeira, antes dos detalhes técnicos, apresentar:
1. Cabeçalho compacto integrado ao design system atual: nome da base real, dias totais, duração italiana e na base, dois adultos, fonte/atualidade da estimativa.
2. Hero financeiro com **subtotal das despesas consideradas (inclui reserva)**, valor sem reserva e reserva já incluída. Estado parcial/indisponível inequívoco; nunca chamar de preço final, mínimo garantido, economia ou saldo. Faixa adicional válida do FIN04A aparece junto ao subtotal, separada e não duplicada.
3. Distribuição de recursos legível sem expandir nada. Gráfico de barras horizontais com valores em BRL e participação quando denominador válido; ordenar por impacto e destacar as categorias relevantes. Gráfico de rosca somente se todos os grupos forem não negativos e proporções fizerem sentido; preferir um gráfico único em vez de redundância. Acessibilidade: valores/labels legíveis, não depender de cor, responsivo.
4. Contexto das duas etapas: Itália (dias, provisão/hipótese existente, divergência de duração), cidade-base (dias/noites do housing_window, moradia, destinos escolhidos, referências parciais dos passeios). Não atribuir despesas transversais (voos, seguro, instalação, reserva) a etapas sem evidência.
5. CTA claro para Simulações e para custos pendentes/cotações existentes; manter composição, faixa manual e fontes acessíveis sem dominar o primeiro viewport. Usar títulos humanos, evitar siglas internas na UI.

Os valores R$66.609,06, R$5.000 de reserva, R$425,88 de passeios e Metz/60+10 dias das capturas são apenas exemplos de aceitação visual, nunca constantes de produção.

## Arquitetura e reaproveitamento
- Inspecionar a main atualizada, `route_budget_model.py` (current_itinerary_projection, itinerary_projection_inputs, route_budget_projection), `route_budget_ui.py`, `budget_sections_ui.py`, `budget_composition_model.py`, `ux_shared_ui_presentation.py`, estilos e componentes existentes. Usar o contrato FIN04A/CONS01.
- Criar inicialmente `financial_dashboard_model.py` (funções puras de apresentação) e `financial_dashboard_ui.py` (renderização). Reutilizar estilos, money_units/money_brl e componentes do projeto; sem nova dependência gráfica se Streamlit/stack atual satisfizer.
- A UI recebe a mesma projeção reconciliada que alimenta o detalhamento, inclusive faixa opcional quando ativa. Refatorar o mínimo necessário para preparar uma única projeção por render/contexto e renderizar resumo, detalhes e faixa sem montar widgets FIN04A duplicados. Preservar chaves e escopo de sessão/REC03A.
- Agrupar cada linha da composição exatamente uma vez, usando chaves semânticas existentes; referências indexadas exigem mapeamento explícito de rótulos canônicos, não posição fixa ou busca vaga. Passagens, Itália, moradia (taxas/utilidades/deduções quando inequivocamente relacionadas), alimentação, transporte urbano, passeios, instalação/seguro/taxas, reserva e conciliação explícita/outros. Não esconder resíduos ou rubricas não classificadas; manter linhas assinadas e explicação das deduções. Não fabricar detalhamento da planilha snapshot.
- Usar Decimal/centavos para reconciliação. Soma dos grupos = subtotal; total sem reserva = subtotal - reserva; caução nunca incluída como despesa. Percentuais somente sobre denominador coerente, sem distorcer o gráfico por valores negativos, custo desconhecido ou ausência de passeios.
- Se indisponível, composição inválida ou fonte incompleta, apresentar estado claro e referência histórica separada, não construir dashboard com zero artificial.
- Preservar links, navegação, simulações e detalhamento FIN04B; não alterar fórmulas, fontes, plano salvo, persistência ou lógica de adoção.

## Critérios de aceitação
- Primeira leitura mostra subtotal, reserva, etapas, distribuição e estado parcial; números históricos e advertências técnicas ficam em área secundária.
- Valores reconciliados em todas as telas atuais; gráfico e tabela provêm do mesmo ledger. Sem dupla contabilização, sem perda de rubricas ou de centavos.
- Dados reais, não hardcode das capturas; casos de base fora da França, 10/15 dias italianos, nenhum passeio, passeio sem preço, dedução negativa, caução, fonte snapshot/Drive e projeção indisponível.
- Faixa opcional mantém persistência de sessão, desaparece quando inválida/desativada e não muda subtotal. Navegação para Simulações preservada.
- Componentes visuais coerentes com o app, contraste, hierarquia e layout em desktop e largura reduzida; nada de excesso de cartões/expansores.

## Testes e entrega
Criar testes unitários do modelo de agrupamento (cada linha uma vez, centavos, origem, zero/None, negativos, reserva, snapshot/live e imutabilidade) e AppTest para Visão financeira, paridade com Planejar/Simulações/Detalhamento, faixa e CTAs. Atualizar contratos UX84/UX127/CONS01/FIN04A somente quando necessário, sem enfraquecer invariantes. Executar CI completa e inspeção visual em navegador (capturas desktop/mobile se disponível); registrar o que não foi possível validar. Review rigoroso antes do merge.

## Fora do escopo
Insights sofisticados e classificação de evidência (FIN05B); redesign comparativo (FIN05C); adoção de pesquisa (FIN05D); reorganização de navegação (FIN05E). Não coletar preços nem alterar o orçamento histórico. Este PR começa somente com autorização e deve permanecer draft durante desenvolvimento/review.
