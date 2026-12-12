# DATA63 — conectividade das bases prioritárias

Baseline main pós-DATA62 e744c0cdf650b850d97d14bcc1970a538f2f6bdd; artifact 16596719906, after.json SHA256 70e8fd9984a0aecf5fe4a15df5e6e754df2ac44439d7ce150b8100d1d5a35662. 999/683/557, 1972 elegíveis, 530 registros. Sélestat 31/29/28; Saverne 28/25/25; Saint-Louis 29/23/22 (58 não locais cada). Consulta à projeção real confirmou Kehl, Offenburg, Baden-Baden e Karlsruhe com ambos sentidos em gap nas três bases; Saverne/Lörrach e Saint-Louis/Haguenau idem. Saint-Louis tem ida integral para Riquewihr e Haut-Koenigsbourg, retorno gap. Paris 134/166, 137/165, 185/217 min respectivamente (referências documentais, não garantia de ida/volta). Não alterar recomendador ou orçamento.

## Plano
[Prompt de execução](DATA63_EXECUTION_PROMPT.md) e [plano físico](data63_priority_plan.json). 28 lacunas ferroviárias, duas oportunidades de melhorar Paris e dois retornos integrais. Priorizar corredores, não repetir busca Transitous. Releitura do ledger DATA62: Saverne→Lörrach sem composição completa, investigação nova explicitamente por Basel SBB, Basel Bad Bf distintos. SNCF, Swiss SKI, DELFI regional/longa distância em arquivos fixados; primeira rodada 20/12/2026, horários nominais, janelas ida 06–12/retorno 15–22. Coletor guarda todos os trechos diretos dos corredores explícitos, não apenas o mínimo; resultados candidatos somente. A validação de transferências exige IDs e regras, não nome de cidade. Outras datas apenas se necessário e cobertas.

## Pesquisa documental inicial
- https://vm.baden-wuerttemberg.de/de/mobilitaet-verkehr/bahn-und-bus/oepnv-angebot-fuer-reisende/bahnnetze-in-baden-wuerttemberg/netz-8b-europabahn confirma operação conjunta SWEG/SNCF no corredor Offenburg–Kehl–Strasbourg.
- https://services.fluo.grandest.fr/fr/schedules/line/42491 apresenta linha C25; não inferir data/número comercial de horários sem verificação.
- https://transport.data.gouv.fr/resources/79220 fonte CTS para tram; tram Kehl e estação ferroviária não equivalentes; eventual alternativa deve ser integral.
- https://www.haut-koenigsbourg.fr/infos-pratiques/la-navette-du-haut-koenigsbourg-l500/ e https://www.fluo.grandest.fr/actualites/ligne-500-selestat-chateau-du-haut-koenigsbourg/ confirmam navette regional sazonal. Não interpretar ausência em dezembro como inexistência durante temporada. Fonte 2026 não garante 2027.
- https://www.ortenaulinie.de/startseite/fahrplan/europabahn.html tabela anterior válida até 12/12/2026, não usar como corroboração exata de 20/12. Política DATA61A ignora veto estrutural de obras pontuais, não confirma circulação real.

Coleta iniciada, sem novas chamadas Transitous. Integração, replay, medição, pesquisa local sazonal e review pendentes.
