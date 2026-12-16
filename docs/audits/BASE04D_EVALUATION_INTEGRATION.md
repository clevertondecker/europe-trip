# BASE04D — diagnóstico inicial de integração

Baseline: main 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2.

- REC01 (base_recommendation_evidence_model) recebe o catálogo explicitamente ou carrega o catálogo global. Os consumidores históricos podem fornecer research e projection_options congelados. O caminho padrão passa a usar uma projeção exclusiva de avaliação de 39 perfis; chamadas com research explícito ficam inalteradas.
- BASE04B já possui research_catalog e um registro REC06 revisado em escopo isolado. Reutilizar essas fontes, não carregar amostras preliminares como tempos. O overlay de avaliação mescla apenas by_pair de evidência revisada, sem sobrescrever conflitos e sem modificar load_rec06.
- REC04 candidate_capabilities padrão alimenta handoffs, cenários e perfis. Preservar o contrato e disponibilizar evaluation_capabilities separadamente. Cenários e adoção permanecem bloqueados.
- REC03A render_suggestions fornece research explicitamente; precisa adotar o novo escopo conscientemente. REC13A oculta insufficient/low do grupo automático padrão; a UI precisa mostrar as cinco candidatas nessas categorias sem alterar sua classificação. Há filtros de potencial e tempo, seleção de até cinco, botão BASE04B separado e render_inline_comparison.
- REC03B render_card_actions chama capability_for no catálogo normal; handoffs profile/map também usam o catálogo normal. Não liberar essas ações para candidatas sem adaptar o contrato de leitura ou apresentar somente detalhes de pesquisa. Simulação tem validação própria de scenario_selectable. A revisão oficial usa BASES; manter.
- UX87 projeta comparação a partir do research fornecido; verificar propagação do overlay, FIN/REC08, seleção persistida e actions. Não modificar os catálogos financeiros ou de plano.
- Próximos gates: ligação UI REC03A/UX87 e ações, filtros REC13A, AppTest, replays, QA visual, benchmark, CI e review. Este checkpoint é implementação parcial; não declara promoção, cobertura, testes ou integração visual concluídos.
