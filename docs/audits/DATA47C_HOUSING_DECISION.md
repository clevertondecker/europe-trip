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

## Rodada 2 — anúncios alemães e revisão de candidatos (03/12/2026)
Admitidos dois anúncios individuais ImmoScout24: Trier, IAT Tower Bd 02, 41,65 m², EUR 1290/mês, 1–6 meses, capacidade 2, depósito EUR 1000; snapshot de aproximadamente três meses, limpeza final sem valor e utilidades desconhecidas. Baden-Baden, Kaiser-Wilhelm-Str 2, 100 m², EUR 2000/mês, 1–12 meses, capacidade 4, um dormitório descrito, caução a combinar, Wi-Fi anunciado; campos de aluguel/encargos não reconciliam com o total, por isso não imputar a decomposição. URLs individuais abertas e localizadores preservados no inventário. Ambos são preços anunciados, não cotações ou disponibilidade de 2027; revalidação futura necessária.
Inventário calculado do JSON: 30 anúncios em 20 cidades, 20 qualificados em 14 cidades (41,18%), 10 preliminares, 1 cidade com três no mesmo grupo comparável; 0 cotações. Impacto de triagem e CI ainda pendentes. Extensão mínima do validador de identidade e teste independente.
### Rejeições / lacunas
- Luxembourg City: Rentmovo GAR68, BELV1, Mont24 e studio 162 (URLs individuais /apartments/easy-living-1-bedroom-apartment-gar68/, /apartments/charming-one-bedroom-flat-with-terrace-belv1/, /apartments/city-studio-with-outdoor-vibes-mont24/, /apartments/urban-studio-with-cozy-touches-162/): intervalos publicados terminam em setembro/outubro 2027, não cobrem 59 noites. BON45A reconferido, mesma incompatibilidade. Não ampliar inventário com mais ofertas incompatíveis.
- Karlsruhe: https://zigarrenlagerei.de/apartment-bureau/ e https://zigarrenlagerei.de/apartment-packerei/ — tarifa direta de EUR 1890/mês para 1–2 meses, mas ocupação não explícita nas páginas abertas e outros preços por faixa de duração; anúncio alternativo 172376838 não abriu diretamente. Não admitir sem resolver identidade/capacidade e representação de faixa tarifária. Hotel AVIVA publica tarifas de categoria, não unidades individuais. ImmoScout24 160820927 exige autorização excepcional para segundo ocupante; 116293571 não discrimina número de dormitórios; 172207886 e 172535997 limitam a uma pessoa.
- Freiburg: ImmoScout24 126667090 e 126719746 são ofertas de categorias de suites de residência, não unidade inequívoca; 171931841 termina em maio/2027. Boardinghouse publica tabela de categorias/ocupação. ISD indica mínimo de dois meses para a tarifa mensal (59 noites na janela de referência são inferiores a dois meses de calendário).
- Aachen: ImmoScout24 167661165 e 172086756 mínimo 3 meses, 170424725 máximo 1 mês; Immowelt c58c48ec-d35e-482b-9879-bdc7ea421169 sem limites explícitos; Wunderflats catálogo insuficiente.
- Saarbrücken: ImmoScout24 172453637 apresenta mínimo de 1 mês na ficha e de 3 meses no texto contratual, além de tarifas divergentes, não qualificado. 151921938 categoria de residência com 61 apartamentos, preço antigo.
- Lörrach/Offenburg: ImmoScout24 172020653 (Bad Bellingen), 171887251 (Weil am Rhein), 155454039 (Durbach) são outros municípios, não atribuir às cidades-base. Kehl 173267312 é quarto compartilhado. Baden-Baden 172252479 mínimo 6 meses; 171358188 não abriu diretamente.
- Liège: Immoweb 21982167 mínimo 1 ano, 21882633 dois dormitórios.
- Sélestat, Saverne, Arras e Belfort: anúncios de aluguel residencial localizados, sem comprovação dos limites de curta permanência. Thionville: ofertas de quartos compartilhados; Haguenau: mínimo de três meses.
Pesquisa parcial, não exaustiva. Priorizar próximas fontes com termos mensais explícitos, sem aumentar artificialmente a cobertura.
