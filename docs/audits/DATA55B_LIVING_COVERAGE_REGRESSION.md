# DATA55B — Investigação de cobertura de moradia

## Reprodução e limite
A combinação controlada do validador de `city_research_round2.py` do commit `6cbd766b4f432ee3824f035c9d61128d73309f62` com o catálogo atualizado reproduziu `ValueError: Invalid DATA52 coworking alternative`. O validador atualizado aceitou o catálogo. Isso demonstra incompatibilidade entre versões, **não** confirma hot reload ou essa exceção no processo de produção. Sem traceback do servidor, a causa de produção permanece não confirmada. Não houve alteração na lógica produtiva.

## Evidência histórica preservada
- [Investigação inicial 48783616139](https://github.com/clevertondecker/europe-trip/actions/runs/48783616139): três testes passaram.
- [Investigação após revisão dos testes 48790045669](https://github.com/clevertondecker/europe-trip/actions/runs/48790045669): sucesso em `83c99ace44d0fea058c766f28034998261778362`.
- [Validate 48790051900](https://github.com/clevertondecker/europe-trip/actions/runs/48790051900) e [Visual QA 48790051896](https://github.com/clevertondecker/europe-trip/actions/runs/48790051896): sucesso no mesmo HEAD.
- Snapshot inicial: 34 bases, recorte de Sélestat/Saverne; quatro e cinco candidatos preliminares respectivamente, sem oferta mensal qualificada no recorte; uma alternativa de coworking em Sélestat sem compatibilidade tardia. Esses números descrevem a fotografia inicial, não constituem invariantes de catálogos futuros.

## Regressão permanente
`tests/test_data55b_living_coverage.py` preserva os três testes: navegação pública e recuperação do recorte, consistência do catálogo e falha parcial controlada com recuperação, sem alteração do planejamento. A revisão substitui contagens históricas por reconciliação de registros, grupos de ofertas e denominadores. Workflow temporário removido após reprodução documentada.

Se o aviso reaparecer: reiniciar o processo Streamlit e coletar traceback `Coverage projection unavailable: Morar e trabalhar` no servidor, antes de atribuir causa ou modificar produção.
