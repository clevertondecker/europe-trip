# UX144 — Despoluição visual e composição compacta das despesas

## Problema e objetivo

A UX143 (#464) melhorou a rastreabilidade e introduziu faixas de hospedagem por cidade, mas as capturas do uso real mostram excesso de parágrafos, valores repetidos, identificadores técnicos e barras muito extensas. A UX144 deve aproximar a interface do esboço aprovado na conversa: primeiro decidir, depois entender, por último auditar. Um único PR, exclusivamente de apresentação.

## O que vai mudar

### 1. Resumo e hospedagem na Itália
- Preservar subtotal parcial, estado de cobertura, contexto salvo/alternativa e valor considerado. Unificar os dois resumos apenas quando valores e estados equivalentes estiverem demonstrados, sem ocultar divergências relevantes.
- Em hospedagem expandida, destacar faixa indicativa de alternativas e diferença assinada para seu limite superior, com nota curta sobre preços/taxas a confirmar. Não chamar a faixa de teto, cotação, intervalo estatístico ou cenário conservador FIN09D.
- Cada cidade em linha compacta: nome, noites, participação no subtotal conhecido, valor considerado; hotel de referência e diária em BRL; faixa com limites monetários e marcador do valor considerado em escala comum. Moeda original, câmbio, períodos, condições e múltiplas tarifas permanecem acessíveis. Não repetir noites ou parcela já mostradas se houver uma única tarifa reconciliada.
- Recolher explicações metodológicas longas em um único “Como interpretar os valores”; legenda curta das barras. Consolidar acessos a detalhes e fontes, preservando cada fonte e premissa. Não ocultar aviso de cobertura parcial, valor fora da faixa ou ausência de faixa.
- Não hardcode de cidades, valores ou duração. Manter os estados automático, agregado, manual/adotado, ausente, parcial e não aplicável.

### 2. Alimentação e demais despesas
- Ao expandir alimentação, apresentar composição visual por refeição (café, almoço, jantar, cafés/lanches/bebidas e outras parcelas somente se comprovadas), quantidades úteis, subtotais em BRL e cafés efetivamente cobertos pela hospedagem quando demonstrável. Usar entradas do ledger; nenhuma dedução nova.
- Aplicar o mesmo padrão compacto a transporte entre hospedagens, transporte local, passeios, taxas e demais categorias, e manter coerência visual com Temporada europeia e Geral. Nas demais etapas, melhorar somente o formato compartilhado de detalhes; preservar agrupamentos, caução, conciliação e reservas existentes.
- Composição quantitativa só quando as entradas são parcelas identificáveis, semanticamente distintas e reconciliadas com a rubrica; se parcial, rotular subtotal explicado sem sugerir cobertura integral. Se agregada ou incompatível, manter valor agregado e evidência, sem inventar distribuição, resíduos ou categorias. Não transformar referências alternativas em parcelas adicionais.
- Evidência técnica deixa de ser texto corrido: apresentar nome/valor e campos estruturados em detalhes recolhíveis, com condições originais, fonte, data, identificadores e caminho interno acessíveis para auditoria. Não expor códigos de tasks ou chaves técnicas na leitura decisória; não apagar dados de origem.

## Como implementar

1. Auditar o HTML produzido por `lodging_city_markup()`, `_row_markup()` e `render_italy_distribution()` em `italy_expense_distribution_ui.py`; verificar os formatos de proveniência reais no ledger e os estados de cobertura existentes.
2. Reorganizar markup de hospedagem com linhas compactas e divisores discretos; alinhar nome/valor/diária; limitar a largura útil do conteúdo e das barras em ultrawide sem perder escala monetária comum. Preservar contraste, legenda, leitura sem cor, números íntegros e comportamento responsivo. Usar HTML nativo e escape existente; evitar novos widgets, CSS global ou layout de cartões excessivo.
3. Construir apresentação de parcelas a partir da proveniência canônica já disponível, usando Decimal e formatação existentes exclusivamente para leitura/reconciliação. Mapear rótulos conhecidos de alimentação e outros componentes sem inferir significado de IDs desconhecidos. Não criar outro modelo financeiro ou catálogo. Reusar `expense_row_markup()`, `expense_details()`, `source_link()`, `expense_bar()` e helpers de formatação quando compatíveis.
4. Refatorar de forma pontual `expense_disclosure_ui.py` para detalhes legíveis, com opção local se necessária para proteger consumidores da UX142. Revisar `stage_expense_distribution_ui.py` somente para evitar repetição e manter a identidade entre etapas. Não modificar os oráculos financeiros ou contratos de projeção.
5. Preservar a sequência de interação e os controles da UX140–143. Não mudar tabela de pesquisa, chaves de sessão, fingerprints, rascunhos, aprovação, aplicação ou adoção de hipóteses. Manter distinção entre roteiro salvo e alternativa.
6. Validar em capturas antes/depois nas mesmas fixtures e resoluções (1440×900, 390×844, 3440×1440); abrir e fechar hospedagem, alimentação, fontes e detalhes e confirmar preservação dos totais. Ajustar seletores apenas quando necessário, sem enfraquecer verificações existentes.

## Critérios de aceite
- [ ] Leitura expandida padrão mais curta, com números e rótulos próximos; sem parágrafos longos de metodologia ou dump técnico de ledger antes dos detalhes de auditoria.
- [ ] Hospedagem preserva faixas completas/parciais/ausentes, marcador dentro/fora da faixa, múltiplas tarifas e participação no subtotal conhecido.
- [ ] Alimentação e demais categorias apresentam decomposição apenas quando suportada pelo ledger; valores agregados, desconhecidos, gratuitos e não aplicáveis continuam distintos.
- [ ] Fontes e condições completas acessíveis, sem duplicação monetária nem perda de informação; links seguros e escape de HTML.
- [ ] Barras compactas e alinhadas, sem overflow, números partidos ou dependência exclusiva de cor; validação visual nas três resoluções.
- [ ] Testes representativos de reconciliação, valores agregados/parciais, quantidades, fontes e comportamento de disclosures; preservar cobertura UX139–143, inclusive tabela de pesquisa aberta.
- [ ] CI completa verde e comparação dos 18 registros de replay FIN07A/FIN08/FIN09C/FIN09D/FIN10 da main de referência e HEAD final.
- [ ] Review formal, inspeção de capturas reais e registro de limitações antes de pedir autorização de merge.

## Fora do escopo
Preços, margens, câmbio, ledger, regras de cálculo, reservas, catálogo, persistência, fluxo de edição e novas páginas. Não expandir a matriz de QA desnecessariamente. Não fazer merge automático.

## Estado
Proposta para revisão. Base inicial: `f4bde87` (UX143 integrada). Nenhum código de produção alterado.

## Revisão integrada UX144/145 — requisitos aprovados
- Manter os dois contextos salvo/alternativa quando a equivalência não estiver demonstrada. Igualdade monetária ou comparabilidade não prova equivalência: considerar cidade, duração, moeda, hipóteses, cobertura, pendências, adoções e caução. Auditar compare_route_estimates(), dashboard_projection() e render_stage_summaries(); não criar comparador na UI. Na ausência de contrato conclusivo, não unificar.
- Hospedagem: faixa documental de substituição distinta do cenário conservador FIN09D; diferença assinada = limite superior documental menos valor considerado; marcador fora da faixa continua visível. Metodologia única recolhida, nota breve de cobertura visível. Manter fontes, períodos, moeda, múltiplas tarifas e hotel aplicado.
- Alimentação: somente parcelas/quantidades canônicas comprovadas. Ausência de entrada de café não prova inclusão; não reconstruir catálogo, inferir resíduos ou deduzir novamente. Preservar cobertura parcial e agregados. Não generalizar regras de uma categoria.
- Validação: comparar mesmas fixtures antes/depois, registrar blocos visíveis, redundâncias, profundidade e interações reais. CI completa, benchmark aplicável, replays e QA real nas três resoluções. Preservar oráculos anteriores.
- Independente de FIN12 quando não houver conflito; não antecipar equivalência financeira, memória ou impacto FIN12A/B. UX145 consome a apresentação da UX144. UX134 permanece backlog. Sem merge automático.
