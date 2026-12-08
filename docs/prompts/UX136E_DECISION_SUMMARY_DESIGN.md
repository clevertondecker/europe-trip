# UX136E — Refinamento visual orientado à decisão

## Objetivo e fluxo
Corrigir a experiência visual da síntese do Resumo, sem repetir UX136D. Aprovação do protótipo estático em [ux136e-summary.html](../prototypes/ux136e-summary.html) antes da implementação; evidência real via QA01 antes do merge. Baseline QA01 #409 deve estar mergeada e branch atualizada antes de alterar código produtivo. Este primeiro commit é só design.

## Design
- Cabeçalho compacto e contexto comum; cards por cidade com proximidade e retornos como foco principal, aluguel e subtotal como indicadores secundários. Grid responsivo: 2 colunas quando há espaço, última célula de 3/5 mantém largura, 1 coluna em mobile; não ocultar informações.
- Síntese por par: Logística em primeiro plano com evidências materiais (até os grupos já selecionados), sem converter contagens em viabilidade de viagem, sem somar tempos ou favorecer base com lacunas. Moradia e despesas em dois blocos menores, trabalho remoto discreto. Evitar tabela de rótulos/descrições longas.
- Não duplicar integralmente os números dos cards: na síntese, destacar diferenças concretas, limitações e escopo. Escopo do par diferente do grupo exige os subtotais e rubricas correspondentes.
- Pendências em linhas acionáveis curtas, detalhes existentes recolhidos, ressalvas essenciais próximas ao indicador e conclusão insuficiente explícita.
- Ações compactas e preservação dos widgets/callbacks, elegibilidade e guardas UX114/REC03B. Não recomendar cidade globalmente.

## Implementação após aceite
Alterar prioritariamente ux136d_summary_presentation.py e composição de rec09_base_fit_ui.py; rec03a_suggestions_ui.py apenas se necessário para compactar os widgets sem mudar seus contratos. CSS escopado e compatível com tema ativo. Preservar dados, modelos, orçamento oficial, TripPlan, seleção, persistência, navegação e outras abas. Não criar score, pesquisa ou cálculo financeiro novo. Manter as associações data-base/data-field e chaves dos controles exigidas pelo QA01; quando útil usar data-qa-section sem ocultar conteúdo. Asserções de benchmark devem validar os contratos efetivamente renderizados, sem normalização ampla ou supressão de testes.

## Aceite
1. Protótipo aprovado; números estáticos são somente referência do cenário UX136D (5+2=7 anúncios).
2. QA01 com baseline main atualizada e candidato; 11 cenários por versão, incluindo 2/3/5 cidades, sidebar expandida/recolhida, mobile, tema escuro falha financeira parcial e cenário ferroviário Wengen/Interlaken em desktop e mobile. Abrir visual-report/index.html e confrontar capturas reais com este protótipo. Se as fontes estiverem em fallback, registrar a limitação.
3. Comparar alturas das seções com baseline controlada; reduzir densidade e repetição, sem meta de altura obtida por ocultar ressalvas ou reduzir legibilidade. Verificar que a logística domina a síntese e que as diferenças são compreensíveis rapidamente; não declarar tempo de leitura sem teste humano.
4. Preservar evidência por sentido, denominadores, escopo financeiro, amostras, estados ausentes, zero legítimo e todas as ações oficiais. Sem overflow novo, clipping, erro de renderização ou associação incorreta.
5. CI convencional e benchmark aprovados; revisão técnica e visual. Sem merge somente por CI verde.

O protótipo não é screenshot real nem implementação Streamlit; os dados são os exemplos registrados no contrato UX136D, não leitura do plano privado.
