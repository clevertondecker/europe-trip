# DATA47C — Integração e primeira rodada de pesquisa (03/12/2026)

## Baseline
Main 409be7b, após DATA47B e UX133A. Inventário público: 28 anúncios em 19 cidades; 18 qualificados em 12, 10 preliminares, 1 cidade com três no mesmo grupo, 25 agregados, 15 candidatos, 0 cotações. CI 47219712124: 5/34 triagem mínima completa; 92 tarefas (35 trajetos, 25 preço, 25 trabalho remoto, 7 custo diário).

## Entrega inicial
REC08 carrega a projeção DATA26A mensal, expõe registros e grupos separados, calcula compatibilidade dos limites com a janela via política FIN02. DATA46B aceita referência mensal qualificada aplicável à janela, sem duplicar aliases conhecidos ou contornar REC06 incompatível. Nenhum total extrapolado; não muda as hipóteses adotáveis, orçamento, cotações ou critérios REC10. Internet incluída não encerra por si só requisito de trabalho remoto. Testes sintéticos e auditoria integrada antes/depois isolando a nova projeção. Resultado numérico depende da CI.

## Pesquisa inicial — fontes abertas / candidatos não admitidos
- Le Mans: https://www.morningcroissant.fr/appartement/charmant-2-pieces-centre-ville-39489 — descrição permite 1 pessoa, ficha 2; permanece preliminar. https://www.morningcroissant.fr/appartement/studio-proche-centre-ville-35740 — capacidade 1. https://www.morningcroissant.fr/appartement/studio-le-mans-32702 — abertura retornou snapshot antigo e categoria de residência de 101 unidades, sem unidade inequívoca. https://www.morningcroissant.fr/appartement/studio-lit-twin-27601 — categoria da mesma residência, fotos típicas; não contar como imóvel independente.
- Belfort: https://www.morningcroissant.fr/appartement/le-clair-obscur-45150 — dois dormitórios, fora do recorte.
- Karlsruhe: https://www.immowelt.de/expose/1097a577-7c33-467f-8c4b-59dad39c9335 — estúdio de acesso compartilhado, extensão negociável e Wi-Fi pago; não comprova limite máximo nem internet incluída.
- Aachen: https://wunderflats.com/en/furnished-apartments/aachen — catálogo com opções para dois, mas informa que muitos anúncios têm mínimo de 3 meses; não estabelece identidade individual e duração elegível.
- Saarbrücken: https://www.immowelt.de/expose/92088538-b12c-489d-9e78-66ea0a409665 — referência de um mês mínimo e cama 1,20 m; ocupação contratual para dois e limite superior não demonstrados no resultado de pesquisa. Não admitido sem abertura e confirmação individual.
- Haguenau: https://www.morningcroissant.fr/appartement/mignon-t1-tout-equipe-centre-ville-23261 — descrição indexada exige três meses mínimos. Não admitido.

Nenhuma nova admissão de hospedagem nesta rodada. Não revalidamos integralmente todos os preliminares, nem todas as 34 cidades. Não há novas cotações ou evidência de disponibilidade futura.
- Le Mans, Lodgis: https://www.lodgis.com/fr/france,location-meublee/appartement/LPA24713-boulevard-demorieux-appartement-france-18.mod.html — EUR 690/mês anunciado para duas pessoas, mas máximo não informado, encargos/eletricidade e agência pendentes; não admitido.
- Le Mans, À la Clef: https://alaclef.fr/nos-appartements/ — estúdios para dois adultos e estadia até 90 noites, sem tarifa pública suficiente para a comparação.
- Le Mans, Innov-home: https://www.innov-home.fr/location-appartement-meuble-le-mans-8826 — tarifa semanal para trabalhadores, sem equivalência mensal confirmada.

## Novas alternativas documentais de trabalho remoto
Três referências de fornecedores, com acesso anunciado 24/7 e condição de curta duração, preço por pessoa/mês sem IVA: La Cabane (Le Mans, EUR 250; sem compromisso), flow1986 (Offenburg, EUR 199; ciclo de 30 dias com aviso), ZWO65 Petrisberg (Trier, EUR 250; mínimo um mês, aviso de 30 dias; preço anterior EUR 225 em página mais antiga). URLs, endereço, localizador e ressalvas em coworking_references no contrato round2. Não constituem confirmação de dois postos, internet da moradia, contratação ou preço de 2027. Sem conversão para custos oficiais.
A projeção round2 alimenta DATA46B, REC08 e a consulta de trabalho remoto de UX133A sem sobrescrever a auditoria histórica. Teste combinado compara os mesmos dados de base sem e com a nova integração, admitindo apenas fechamento de pendências justificadas de preço e contexto remoto.


## Próximos gates (mesmo PR, antes de aprovação)
1. Confirmar CI e impacto calculado. Revisar consumidores de FIN02/REC08 e UX133A; manter contagens documentais distintas de triagem por janela; paridade e regressões.
2. Pesquisar fontes alternativas para 22 cidades sem preço qualificado; revisar 10 preliminares com fontes atuais. Meta intermediária 24/34 e principal 34/34, sem relaxar critérios. Registrar candidatas rejeitadas com motivo.
3. Qualificar evidência anunciada de trabalho remoto (internet, espaço de trabalho, coworking e horários compatíveis) sem afirmar dois postos verificados; manter desconhecidos. Não inferir disponibilidade 2027. Quando necessário, extensão mínima validada do contrato.
4. Avaliar fluxo explícito de adoção FIN02 para hipóteses sem duplicar cálculo; não gerar total quando termos insuficientes. Não selecionar finalistas nem alterar orçamento oficial.
5. Review técnico/documental e CI final do HEAD, com medição real. Draft, sem merge automático.
