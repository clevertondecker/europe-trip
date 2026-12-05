# UX135C — Performance mensurada e acabamento da comparação

## Prompt versionado
Atue como Staff Software Engineer especializado em Python, Streamlit, profiling, testes e arquitetura pragmática. Partir de UX135B (#351, 85a57a1) enquanto aberta; retarget para main após integração, reconciliar novas mudanças sem duplicá-las.

1. Medir primeiro. Usar o fluxo público REC03A (não apenas render_inline_comparison) com AppTest e dados sintéticos de sessão, fixtures de 2/3/5 bases, escopo confirmado. Medir primeira abertura da comparação e reruns: áreas, aluguel, perfil e par. Registrar tempos de parede, mediana, dispersão, contagens e tempos inclusivos das funções. P95 apenas com amostra suficiente; nenhum SLA inferido de CI.
2. Investigar recomendação global, projeção UX87, fontes REC08/REC06/round2, opções imobiliárias DATA47E, cálculo dos três perfis, REC09. Distinguir chamadas repetidas de gargalos comprovados.
3. Após baseline, escolher otimizações proporcionais. Priorizar reutilização no rerun e paridade, não cache entre sessões. Não remover validações nem alterar semântica, dados, modelos, seleção, TripPlan, wishlist, orçamento ou persistência. Não reintroduzir cache ARCH14 removido por ausência de consumidor.
4. Medir antes/depois com mesmo ambiente e fixtures. Testar chamadas determinísticas, resultados completos, fontes, elegibilidade, nulidade, referências imobiliárias, identidade, período e escopo. Proteger UX114, fallback, DATA47E e LOG01D. Não usar limite rígido de tempo em CI.
5. QA visual quando houver navegador: 1440/768/390 px, 2–5 bases, matriz, gráfico, controles, rolagem e revisão. Não afirmar responsividade sem inspeção.
6. Documentar ambiente, SHA, comandos, amostras, limitações e mudanças. Review e CI existentes antes de merge autorizado. Manter UX135C pequena; adiar refatorações sem benefício.

## Etapa 1 — diagnóstico
O código atual chama recommend_bases antes da seleção da área. UX87 recompõe comparação; REC08 carrega fontes; DATA47E reconstrói opções de moradia várias vezes. São hipóteses de gargalo, não medições. A ARCH14 é referência histórica, não benchmark válido desta tela.

O benchmark em tools/benchmark_ux135_comparison.py usa a entrada pública, confirma destinos via widget e abre Minha comparação com CHOICE canônica. Primeira abertura por sessão é medida separadamente: processo já importado e atividade de pesquisa já montada (não cold start do servidor). Cada ciclo alterna áreas, aluguel, perfil e par. Cinco amostras por interação na CI; p95 somente com pelo menos 20 amostras. Tempo inclusivo de funções aninhadas não deve ser somado. Instrumentação adiciona overhead. Sem rede externa, browser, login, persistência ou observações privadas. O relatório JSON contém apenas nomes de operações, contagens, tempos e versão/ambiente; nenhum valor de hipótese ou identidade.

Executar: `python tools/benchmark_ux135_comparison.py --repeats 5 --output /tmp/ux135c.json`. Para maior precisão descritiva: --repeats 20. --repo permite comparar outro checkout com o mesmo harness. Manter versões de dependências e runner iguais. Workflow dedicado a PR com este benchmark, incluindo a base temporária ux135b-decision-clarity. Após integrar UX135B, retarget para main e remover a referência temporária da base no workflow.

Nenhuma otimização produtiva nesta etapa: aguardar resultados mensurados para justificar mudanças. Nenhuma inspeção visual realizada. A validação completa de validate.yml continua obrigatória depois de retarget para main.
