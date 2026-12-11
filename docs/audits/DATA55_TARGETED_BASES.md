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
