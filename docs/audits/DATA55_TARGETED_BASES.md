# DATA55 — Sélestat e Saverne

Baseline: 6cbd766b4f432ee3824f035c9d61128d73309f62 (DATA54). Pesquisa incremental; nenhuma promoção sem contrato de evidência existente.

## Inventário inicial
- Screenshot: Sélestat 7/16 até 90 min, 5 sem referência, 7/16 retornos classificados; Saverne 3/16, 6 sem referência, 5/16 retornos. Cesta privada não disponível como IDs; não inferir identidade dos pares a partir dos totais.
- REC06 bruto: 398 rotas; 21 linhas envolvendo Sélestat, 16 envolvendo Saverne (incluem ambos os sentidos e papéis diferentes; não são contagens de cobertura). Nenhuma observação de moradia ou transporte urbano REC06 para as duas bases.
- Reaproveitar auditoria DATA54 nos dois fixtures públicos, com mesmas prioridades e 15 bases fixas. Filtrar fila por ocorrências das duas bases, não apenas endpoints. Preservar lacunas por direção e divergências; não tratar data de amostra como garantia 2027.
- DATA54 já documenta ida/retorno Wengen e Lauterbrunnen para ambas; não repetir coletas antes de verificar projeção.

## Plano
1. Inventário reproduzível e identificação de lacunas críticas; reaproveitar catálogos e artefatos DATA50–54.
2. Coleta direcionada de ida/retorno, horários de fim de semana e transporte até atrações.
3. Moradia mobiliada de 55–65 dias, duas pessoas e quarto separado; preço residencial convencional apenas contexto. Coworking/turno brasileiro integral e transporte urbano.
4. Expansão oportunística de até quatro bases somente se evidência e ganho justificarem.
5. Comparação antes/depois nos mesmos denominadores; testes e revisão. Sem merge automático.

## Estado
Diagnóstico inicial. Nenhum dado produtivo alterado. Metas são objetivos, não licença para admitir candidatos.

## Primeira coleta externa — 10/12/2026

### Mobilidade urbana

| Base | Produto | Evidência | Limite |
|---|---|---|---|
| Sélestat | ELSA normal, €28 por 31 dias consecutivos, 25–65 anos | https://img-scoop-cms.airweb.fr/uploads/sites/49/Grille-tarifaire-ELSA.pdf (tabela a partir de 01/06/2025, página 1, conferida visualmente); https://elsa-mobilites.fr/nos-tarifs/; https://www.selestat.fr/mon-quotidien/transports-et-deplacements/elsa-mobilites | Primeiro cadastro na agência; elegibilidade de visitante e preço de 2027 não confirmados. Rede seg–sáb 05h–21h segundo prefeitura; não presumir domingo nem inclusão de todos os serviços regionais. |
| Saverne | e-lico, navette gratuita | https://www.saverne.fr/elico/; https://www.tourisme-saverne.fr/acces-mobilites/; https://www.sncf-connect.com/gares/saverne | 21 paradas, intervalo aproximado 40 min; atende estação, centro e hospital. Gratuidade apenas da navette, não toda a mobilidade. Contrato REC06 atual exige preço positivo; manter evidência contextual até revisão do consumidor. |

### Trabalho remoto

- Sélestat, Lokaburo LB1 e LB2: https://lokaburo.fr/ e https://lokaburo.fr/cgv/. Espaço compartilhado €140/mês HT, €15/dia HT, IVA 20%; LB2 privativo 1–2 pessoas €690/mês HT, phonebox no open space; fibra/alta velocidade anunciada. Contrato prevê seg–sex 08h30–19h, sábado sob orçamento; chave pessoal não autoriza uso ilimitado. Horário brasileiro 08h30–18h corresponde a 13h30–23h antes da mudança europeia de outubro e 12h30–22h depois. Incompatível com expediente integral; uso noturno sob orçamento, não confirmado. Contrato também prevê aviso de dois meses para rescisão: esclarecer condições antes da contratação.
- Sélestat, myWO Les Humanistes: https://mywo.fr/etablissements/mywo-selestat. Wi-Fi anunciado no resultado do provedor; página dinâmica sem texto na reabertura. Horário, privacidade e capacidade simultânea a confirmar. Apenas pista.
- Saverne, Location Saverne: https://www.location-saverne.com/coworking/. Apartamentos para coworking à diária com fibra, mesa e cadeiras; tarifa, horário e capacidade simultânea não comprovados. Não usar como mensalidade nem como 24/7.
- Saverne, Agence territoriale Région Grand Est, 39 rue Saint Nicolas: https://frontaliers-grandest.eu/accueil/teletravail/. Diretório cita até três pessoas; acesso a não empregados da administração, preço e horário não comprovados. Mesma fonte indica Haguenau (até duas pessoas) e Mulhouse (5/10); oportunidade de pesquisa sem promoção.
- Contrato city_research_round2 para referências individuais exige 24/7 e preço mensal por pessoa. Não afrouxar para incluir estas pistas; investigar alternativa contextual com semântica própria antes da projeção.

### Moradia — pistas, não preços qualificados

| Base | Fonte e observação | Pendência |
|---|---|---|
| Sélestat | https://www.seloger.com/recherche/location/appartement/meuble/grand-est/selestat-67600/ad08fr28204 — 49 m², 1 quarto, €790/mês | anúncio residencial, duração e taxas não comprovadas |
| Sélestat | https://www.routedesvins.alsace/sit/222004744-gite-du-patissier-momo/ — 1 quarto, 2 pessoas, Wi-Fi, €380/semana baixa estação | permanência 55–65 dias e total não comprovados |
| Sélestat | https://www.selestat-haut-koenigsbourg.com/fiche-sit/gite-des-capucins-selestat-222004488/ — 1 quarto, €525/semana baixa estação | confirmar permanência, despesas e disponibilidade |
| Sélestat | https://www.airbnb.fr/selestat-france/stays/monthly — inventário de média duração | fichas individuais e preços totais ainda não coletados |
| Saverne | https://www.leboncoin.fr/ad/locations/3322460077 — 48 m², mobiliado, 1 quarto, €600/mês | contrato de 2 meses, contas e internet não comprovados |
| Saverne | https://www.seloger.com/recherche/location/appartement/meuble/grand-est/saverne-67700/ad08fr28180 — 33,3 m², 1 quarto, €660/mês | anúncio residencial, duração e taxas não comprovadas |
| Saverne | https://www.airbnb.fr/saverne-france/stays/monthly — inventário de média duração | fichas individuais e preços totais ainda não coletados |

Não multiplicar tarifas semanais por duração e chamar o resultado de cotação; não promover aluguel convencional sem prazo compatível. Próxima etapa: fichas individuais e verificação do contrato DATA26A/HOUSING01.

## Baseline de projeções (run 48685095826 aprovado, HEAD 5d8636d)

| Fixture | Base | Ida utilizável | Retorno classificado | Imperdíveis ida/retorno | Fila dirigida |
|---|---|---:|---:|---|---:|
| REC12 | Sélestat | 12/13 | 9/13 | 3/3 e 3/3 | 6 |
| REC12 | Saverne | 11/13 | 6/13 | 3/3 e 3/3 | 9 |
| Expandido 16 | Sélestat | 13/16 | 10/16 | 5/5 e 5/5 | 10 |
| Expandido 16 | Saverne | 12/16 | 7/16 | 5/5 e 5/5 | 13 |

Fila expandida (23 pares, inclui divergência):
- Sélestat ida: Bruges, Oeschinen, Vianden. Retorno: Amsterdam, Belfort (divergência), Bruges, Haut-Koenigsbourg, Oeschinen, Riquewihr (contexto insuficiente), Vianden.
- Saverne ida: Amsterdam, Bruges, Oeschinen, Vianden. Retorno: Amsterdam, Basel, Belfort, Bruges, Freiburg, Haut-Koenigsbourg, Oeschinen, Riquewihr, Vianden.
- Artefato da auditoria: https://github.com/clevertondecker/europe-trip/actions/runs/48685095826.
- Não representa a lista privada da interface. As duas bases já atingiram 100% dos imperdíveis do fixture público expandido; investigar lacunas residuais em vez de repetir Wengen/Lauterbrunnen.

## Primeiras admissões

- Commit 510e6e6: ELSA €28/31 dias no REC06; exclusivamente observação de tarifa, sem total projetado nem validação de elegibilidade/2027. Alteração append-only de 15 linhas, nenhuma remoção.
- Commit 9b72e22: Saverne → Amsterdam, mínimo comercial 378 min, média 592 min; amostra histórica terça 15/09/2026 16:11–22:29, 378 min, 4 mudanças; https://www.thetrainline.com/fr/horaires-train/saverne-a-amsterdam (L229–251,272–284), página reconsultada 10/12/2026. Apenas referência indicativa de ida. Validação pendente.

## Pistas logísticas adicionais

- Haut-Koenigsbourg → Sélestat: tabela oficial Fluo L500, https://storage.googleapis.com/is-wp-130-prod/uploads-prod/2026/02/FH-Ligne-500-2026-web.pdf (p. 1, calendário e tabelas verificados visualmente). Em dias de operação 28/02–01/11/2026: último retorno 17:35–18:05; 07/11/2026–03/01/2027: último 15:35–16:05, 30 min. Calendário confirma 19 e 20/12/2026 com seis serviços por sentido. Tarifa unitária €3 conforme https://www.haut-koenigsbourg.fr/les-actualites/la-navette-du-haut-koenigsbourg-infos-2026/. Contrato atual não admite retorno explícito oficial_bus_timetable; preservar evidência e avaliar solução específica, sem flexibilização geral.
- Riquewihr → Sélestat: https://services.fluo.grandest.fr/fr/schedules/line/42466 e https://services.fluo.grandest.fr/fr/proximity/stopPoints/4700889?fromTimetable=true&lineId=42466 indicam P810 e parada Riquewihr Poste, mas não reproduzem serviço nessa configuração; não concluir ausência de serviço. Investigar P810/816 e calendários GTFS. 
- Saverne → Bruges: página https://www.thetrainline.com/en/train-times/saverne-to-bruges-brugge reaberta com tabela de 25/11/2025 e mínimo/média 337/460 min. Snapshot mais antigo que resultado de busca; procurar tabela coerente de 2026 antes de admissão. Sélestat → Bruges não foi localizado em Trainline na busca inicial; não substituir Brugge por Bourges ou Bruges (France).


## Segunda coleta e resultados observados

- Run 48685954777 aprovado: REC12 Sélestat 12/13 ida e 10/13 retorno; Saverne 12/13 ida e 6/13 retorno. Expandido Sélestat 13/16 ida e 11/16 retorno; Saverne 13/16 ida e 7/16 retorno; 5/5 imperdíveis nas duas direções para ambas. Fila expandida 21 (9 + 12), ante 23. Não é a cesta privada.
- Retorno Haut-Koenigsbourg → Sélestat admitido apenas para a amostra oficial de domingo 20/12/2026, 15:35–16:05, via registro fechado DATA55 (commit 314efac). Não flexibiliza outras rotas.
- Cinco candidatos de moradia adicionados ao contrato de observações DATA26A (commit 175c47c), sem cotação, disponibilidade ou internet confirmada. Sélestat: Momo e Capucins. Saverne: O Sohno (locação mensal explicitamente disponível, https://www.massif-des-vosges.fr/sit/221008945-location-de-vacances-o-sohno/), Cœur de Ville (estadia longa indicada, https://coeurdeville-saverne.fr/), César (fibra indicada, https://www.location-saverne.com/). Não presumir quarto separado onde não consta. Quatro anúncios mensais preliminares já existiam no DATA26A; não são novas ofertas qualificadas.
- La Fabrik Sélestat: https://www.la-fabrik-selestat.fr/ e https://www.la-fabrik-selestat.fr/conditions-generales-de-vente-et-dutilisation-despace/. Fibra e escritório privado mensal; acesso fora da recepção depende de autorização e regras contratuais. Não classificar 24/7 incondicional. Em Saverne, não foi confirmado coworking com preço e acesso compatíveis com o expediente completo. Fontes de 10/12/2026.
- Coleta ferroviária de 19 e 20/12/2026 executada com sucesso: https://github.com/clevertondecker/europe-trip/actions/runs/48686207824. Artefatos SNCF 16473623333 (sha256 db12a98556783de124e2c6c102dc347929684ada036f1684d29d7e6163a87884), Swiss 16474111993 (sha256 dfdbc0523f313408cc14ef8f416744544cfb738eacf9289dafe195217cc7a0a9), junção 16474418719 (sha256 b040cb3be91baad0b21333d8c1e7eb68bf4aaea603145b1254376c8f1f7604b4).
- Candidatos SNCF de mesma estação: Basel→Saverne 143/142 min (sáb/dom), Belfort→Saverne 172/187 min, Belfort→Sélestat 86/81 min. Junção também encontrou Belfort→Saverne 161 min domingo, ainda candidato. A divergência existente Belfort→Sélestat não deve ser sobrescrita silenciosamente.
- Sélestat↔Kandersteg: ida 268/233 min (sábado/domingo), retorno 243/243 min. Domingo a ida selecionada é noturna (19:41–23:34) e não atende por si só a um passeio. Estação Kandersteg não equivale ao lago Oeschinensee; faltam trechos de acesso e horários úteis. Saverne↔Kandersteg não encontrado na busca limitada; não é prova de inexistência.
- Próximo gate: revisão dos registros originais de calendário, embarque/desembarque e conexões; sem promoção automática dos candidatos ferroviários.

## Revisão de linhas regionais — 10/12/2026

Run 48686959790 aprovado, job 149652129256; original SNCF artifact 16473623333. TER 830439, 96236, 835052: route_type 2, agency 1187, serviços 000010/000161/005460 com exceção positiva em 20/12/2026, sem templates de frequência, endpoints e permissões conferidos. Conexões usam os mesmos stop IDs; nenhuma regra retida. Admissões fechadas: Basel → Saverne 17:51–20:13 (142 min, espera 40); Belfort → Saverne 17:06–20:13 (187 min, esperas 36/40). Não escolher amostra de 161 min sem revisar suas próprias linhas. Não alterar Belfort → Sélestat existente. CI e projeção final pendentes.

## Reaproveitamento e triagem complementar

- Auditoria 48687177507 aprovada: expandido Sélestat 13/16 ida e 11/16 retorno; Saverne 13/16 ida e 9/16 retorno; fila 19 (9+10); imperdíveis 5/5 nas quatro direções.
- Amsterdam→Saverne: Eurostar 9334 e TGV 9874 do DATA52, TER 835052 do DATA55, 10:10–20:13, 603 min, esperas 71/132. Mesmo domingo e mesma estação de Strasbourg; amostra não é mínimo nem confirmação operacional.
- Saverne→Bruges: https://www.thetrainline.com/train-times/saverne-to-bruges-brugge, versão reaberta de 10/12/2026 (L129–158,197–211), mínimo 336 min, média 443 min; amostra 22/12 09:45–15:26, 341 min, 3 mudanças. Resumo comercial apenas, não valida retorno.
- Freiburg→Saverne: https://www.horaires-de-trains.fr/horaires-Freiburg_Breisgau-Saverne.html (L402–437): 20/12 09:36–12:38, 182 min, espera em Mulhouse 26 min e Strasbourg 15 min. Não promover: segunda conexão abaixo da margem editorial. Não inferir outra composição.
- Riquewihr→Sélestat: https://www.rome2rio.com/fr/Bus/Riquewihr/S%C3%A9lestat reaberta com domingo 23/08/2026 e amostras diretas 40 min. Fluo P810 não mostra horários na parada no snapshot atual (https://services.fluo.grandest.fr/fr/schedules/line/42466); não promover como retorno verificado. Riquewihr→Saverne: https://www.rome2rio.com/fr/s/Riquewihr/Saverne indica ônibus+trem, 173 min; falta composição datada.
- Bruges→Sélestat: https://www.rome2rio.com/s/Bruges/S%C3%A9lestat sugere 303 min via Paris, sem pernas datadas; apenas contexto, não qualifica retorno. Sélestat→Bruges: https://www.rome2rio.com/s/Alsace/Bruges sugere rota via Paris, mas origem genérica Alsace, não admitir para Sélestat. Saverne→Bruges fonte direta já admitida acima.
- Permanecem necessárias coletas específicas dos demais pares, moradia de 59 noites e trabalho remoto. A falta de horários em consulta limitada não é prova de ausência de serviço.

## Reuso final das linhas SNCF

Run 48687735298 aprovado, artifact 16474152903 sha256 b0abf55259def27b810e10042e3604f864874747998d7ecce8bf4936a0582814. Originais de 20/12/2026: TER 96281 Strasbourg 18:21 → Sélestat 18:39; TER 96238 Basel 18:21 → Sélestat 19:17 ou Strasbourg 19:39; TER 832054 Strasbourg 20:54 → Saverne 21:37. Calendários positivos, sem frequências, permissões e sequência verificadas, sem regras de transferência retidas. Reuso das pernas DATA52/53 já revisadas, sem reaproveitar duração integral de outra rota. Admissões: Amsterdam→Sélestat 509 min; Bruges→Sélestat 448 min; Bruges→Saverne 542 min; Kandersteg→Sélestat 243 min; Kandersteg→Saverne 383 min. Kandersteg é estação do destino Oeschinensee/Kandersteg; não implica acesso ao lago nem retorno pós-visita. Não confirma 2027. Auditoria anterior 48687463066 aprovada: Sélestat 13/16 ida e 11/16 retorno; Saverne 14/16 ida e 10/16 retorno, fila 17. Nova projeção pendente.

Vianden: https://www.visit-vianden.lu/en/faq/ e https://www.mobiliteit.lu/en/line/bus-180-rgtr-2/ indicam conexão por Ettelbruck e ônibus 180; não há composição integral datada nas consultas. Manter quatro direções pendentes, não inferir de tempos de Luxemburgo cidade.

## Rodada final — cinco feeds e admissões fechadas

Run 48691506427, join 149668397870, cinco scans e junção aprovados. Artefatos Fluo 16477525412, SNCF 16476803086, Swiss 16475479224, LU 16477022510, SNCB 16476832926, candidatos 16477435840. Nove candidatos de 12 pares: Belfort→Sélestat já existente (101 min, não substituir divergência), duas idas a Vianden recusadas por 29 min em Luxembourg versus margem editorial de 30. Sem promoção automática. Sete novas admissões (6 da coleta + 1 reuso L500):

- selestat → oeschinen: 268 min (07:13–11:41); DATA55: amostra dominical 20/12/2026, linhas originais e calendários retidos no run 48691506427; margens editoriais, não garantia de conexão/operação/2027. Kandersteg é a estação, não o lago.
- saverne → oeschinen: 382 min (09:19–15:41); DATA55: amostra dominical 20/12/2026, linhas originais e calendários retidos no run 48691506427; margens editoriais, não garantia de conexão/operação/2027. Kandersteg é a estação, não o lago.
- riquewihr → selestat: 64 min (17:43:00–18:47:00); DATA55: amostra dominical 20/12/2026, linhas originais e calendários retidos no run 48691506427; margens editoriais, não garantia de conexão/operação/2027.
- riquewihr → saverne: 150 min (17:43:00–20:13:00); DATA55: amostra dominical 20/12/2026, linhas originais e calendários retidos no run 48691506427; margens editoriais, não garantia de conexão/operação/2027.
- vianden → selestat: 355 min (15:11:40–21:06:00); DATA55: amostra dominical 20/12/2026, linhas originais e calendários retidos no run 48691506427; margens editoriais, não garantia de conexão/operação/2027. Vianden Gare, não o castelo.
- vianden → saverne: 276 min (15:11:40–19:47:00); DATA55: amostra dominical 20/12/2026, linhas originais e calendários retidos no run 48691506427; margens editoriais, não garantia de conexão/operação/2027. Vianden Gare, não o castelo.
- haut_koenigsbourg → saverne: 278 min (15:35:00–20:13:00); DATA55: reuso da tabela L500 e TER 96262 já revisados DATA52, TER 835052 revisado DATA55. Esperas 74/130 min; exemplo conservador, não mínimo nem garantia de operação ou 2027.

Ainda sem admissão: Sélestat→Bruges, Freiburg→Saverne, duas idas a Vianden e divergência Belfort→Sélestat. Não inferir inexistência. Quatro leads Airbnb adicionais (2 por base) documentados, total nove novos candidatos; nenhuma cotação integral de 59 noites. Lokaburo €140/pessoa/mês sem IVA, horário até 19h, não atende expediente brasileiro integral. Saverne sem coworking de horário compatível confirmado. E-lico gratuito contextual, não converter em passe mensal. Sem confirmação de 2027, tarifas interurbanas ou mudança no orçamento.

### Segunda revisão de Vianden

Run 48692713071 aprovado. Duas composições de ida satisfazem 31 minutos em Luxembourg (limiar 30), incluindo TER 830320, TER 88734, IC 05335 e ônibus 181. Sélestat 08:19–15:18:08 (420 min, 4 trocas); Saverne 10:15–15:18:08 (304 min, 3 trocas). As duas chegam depois da partida de retorno anteriormente amostrada (15:11:40). São referências direcionais, NÃO um bate-volta validado. Restam três lacunas a auditar: ida Sélestat→Bruges, retorno Freiburg→Saverne e divergência Belfort→Sélestat. A validação não supõe que uma rota não exista. A projeção de coworking foi revertida à forma anterior para preservar paridade UX135C; a evidência adicional permanece no catálogo e nesta auditoria, sem preço ou compatibilidade do expediente no orçamento.

## Encerramento da auditoria

Run 48692893620 aprovado no HEAD 00177e8: cesta expandida de 16 destinos, Sélestat 15/16 idas e 16/16 retornos classificados (inclui divergência Belfort), Saverne 16/16 idas e 15/16 retornos. Imperdíveis 5/5 em ambas as direções de ambas as bases. Fila de 23 para 3 lacunas. As duas idas a Vianden aumentam em 2 as referências integrais de consulta (78→80), não ferroviárias; as contagens de guias e advisor passam de 394 a 396. Benchmark e QA visual aprovados em 00177e8. Testes LOG01C1/C2 atualizados sem alterar contratos de planejamento, finanças ou tempos primários. Sem confirmação para 2027 ou cotação integral de hospedagem.
