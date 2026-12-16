# UX152 — Gate A: diagnóstico e baseline da comparação de bases

## Autorização e ponto de partida
Implementação incremental autorizada pelo mantenedor após os ajustes P1/P2. Main sincronizada em `1f33c7260b920e6577ce8fe364ab1e57ca7d975b`, incluindo UX150. A branch continha somente o prompt; ele foi reaplicado byte a byte (blob a80180364e18a02135b92d209c758351b7f54d84) sobre a main. O histórico anterior foi preservado em `ux152-before-main-sync-59b1055`; o ref foi atualizado com lease do HEAD anterior. UX151 continua independente. Nenhuma alteração produtiva.

## Diagnóstico estático inicial
- `ux87_inline_base_comparison_ui.py`: único fluxo ativo por assunto, 2–5 bases, projeção canônica, reconciliação DATA47E, fallback documental e slot UX114. Não reestruturar a navegação.
- `ux113_comparison_panorama_ui.py::_render_summary`: já fornece a projeção econômica, preview, origens, amostras, logística prática e contexto de trabalho remoto ao consumidor. Preservar falhas independentes e o carregamento por área.
- `rec09_base_fit_ui.py::render_decision_summary`: composição real de Resumo (cards → seleção de par e trade-offs → pendências → detalhes). É o melhor ponto de reorganização; não é necessário novo produtor.
- `ux136d_summary_presentation.py`: helpers puros para cards, fatos logísticos, comparações de pares e pendências. Há CSS responsivo e semântica `data-base`/`data-field` existentes. Cards têm distribuição logística, faixa de moradia, subtotal equivalente e rotina; repetição de informações e alinhamento entre 2–5 cidades devem ser julgados nas capturas. Preservar UX138A, UX139A e os limites visíveis.
- `comparison_cost_presentation.py`: `equivalent_amounts`, `scope_label`, `housing_range_text`, `housing_track_html`. O subtotal DATA47E pode ser parcial; faixa de aluguel de 30 noites pró-rata é contextual. Não é reserva FIN13, caixa ou custo integral. Não incluir esses últimos em cards se não forem fornecidos por produtor equivalente já utilizado no fluxo.
- Logística: `logistics_facts` contém universo e contagens, mas um denominador comum não garante cobertura ou semântica equivalente. `contrast_rows` é a fonte de comparações válidas; `_indicative_candidates` não autoriza delta/ganhador. Preservar as pendências de imperdíveis e distinção ida/retorno. Não usar volume de anúncios para premiar bases.
- Proposta refinada **preliminar**: concentrar B1/B2 no resumo existente, aproveitar o mesmo HTML e helpers (não criar segunda comparação). Avaliar cabeçalhos e alinhamento por linha de métricas, limitar conteúdo repetido, preservar trade-offs por par e detalhes acessíveis. Manter Custos/Logística/Rotina sem mudança se satisfatórias. Não adicionar reserva/caixa nem novos cálculos apenas para completar o esboço.

## Baseline em execução
Workflow específico `ux152-comparison-baseline.yml` na branch, checkout fixo da main acima, harness original sem overlay, fixtures públicas. Capturar Resumo de 2/3/5 bases, seleção densa e parcial, Logística/Custos/Rotina e cenários densos representativos. Cinco perfis: desktop, notebook, mobile, ultrawide, dark. Rede isolada durante captura, sem credenciais privadas. Reutilizar inventário e gates existentes; guardar manifest, logs e proveniência. O workflow não implementa redesign e não comprova resultado até conclusão e inspeção manual das imagens.

## Gate A
- [x] Autorização e sincronização da branch.
- [x] Mapa estático inicial de produtores e consumidores.
- [ ] Capturas e inspeção real, inclusive distância até indicadores úteis, densidade, clareza e acessibilidade.
- [ ] Refinar layout e mapa de critérios comparáveis após inspeção.
- [ ] B1/B2/B3/B4, testes e review final.
Nenhuma aprovação visual reivindicada. Não iniciar alteração produtiva antes de inspecionar baseline. Sem merge automático.
