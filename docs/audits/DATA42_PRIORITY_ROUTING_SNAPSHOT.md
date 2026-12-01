# DATA42 — snapshot prioritário, fase 1: preparação geográfica

Baseline main df78da4: 836/2006 pares utilizáveis (41,67%), cesta 245/374 (65,51%). A ferramenta DATA41B já está na main. Este PR não altera REC06/10/11, projeções ou catálogo de produção; usa um suplemento geográfico exclusivamente de auditoria.

## Evidências

18 pontos urbanos pendentes, cada um com URL, coordenadas, precisão, nome, país e nota de origem: [inventário](data42_routing_points_2026_12.json). Referências mistas (município, prefeitura, monumento, place node, gazetteer), não afirmar que são pontos centrais equivalentes ou acesso pedestre validado. Preservadas as referências preexistentes, incluindo os locais específicos de Haut-Koenigsbourg e Vianden. O escopo continua experimental; reavaliar pontos se houver resultados de última milha implausíveis. Nenhuma informação de transporte inferida das coordenadas.

## Preparação e execução

```bash
python -m tools.transitous_batch prepare --query-time 2026-12-05T08:00:00+01:00 --batch-size 11 --output plan.json
mkdir -p captures
python -m tools.transitous_batch summarize --plan plan.json --captures captures --output matrix.json
```

A CI do inventário confirmou a preparação de 370 pares não locais preparados, 4 locais, 0 bloqueados por coordenadas, 34 lotes se o servidor aceitar 11 destinos; não confundir preparação com resultados. Com lote 3, são 136 lotes (4 por base). Parâmetros fixos, data histórica da amostra, limites de caminhada 15 min. O endpoint experimental tem limite de quantidade configurado no servidor, ainda não medido acima de 3. Referência: https://skmtc.dev/motis-project/apis/motis-api/docs/api/experimental/one-to-many-intermodal/get.

Para piloto manual permitido, selecione a URL de Baden-Baden no plan.json (11 destinos). Capture corpo original, URL efetivamente usada, hora de captura com offset, status HTTP, SHA256. User-Agent: EuropeTripPrototype/0.1 (+https://github.com/clevertondecker/europe-trip). Exemplo manual com curl, substituir ID e URL pelos valores exatos do plano:

```bash
ID='ID_DO_LOTE'
URL='URL_DO_LOTE'
curl -sS -G --max-time 90 "$URL" -H 'User-Agent: EuropeTripPrototype/0.1 (+https://github.com/clevertondecker/europe-trip)' -o "captures/$ID.json" -w 'HTTP %{http_code}\n'
```

Não execute todas as URLs sem coordenação. Se status != 200, registre e não repita em massa. Metadados conforme DATA41B, sem inventar data ou status. Validar lote de 11 e controles detalhados de mesma metodologia (Lyon/Mulhouse/Kehl estação em piloto anterior; novas referências cidade a destino precisam de controles próprios). Não misturar capturas antigas com este plano.

## Bloqueio externo

Política https://transitous.org/api/ consultada em 2026-12-01: protótipo leve permitido; uso automatizado ou significativo precisa de coordenação com comunidade, projeto não comercial/open source sob licença adequada, User-Agent e atribuição. Limite de 720 requisições/24h não é autorização para automação. Não contornar via staging ou servidores internos. Não há autorização documentada para coleta em lote automatizada. O DNS api.transitous.org não resolveu no ambiente do assistente, portanto nenhuma chamada de roteamento nova foi realizada. A meta de 370 resultados não locais ainda não foi atingida; a preparação geográfica remove o bloqueio de coordenadas, não o de transporte. Preservar cobertura oficial. Fonte de atribuição: https://transitous.org/sources/ e https://www.openstreetmap.org/copyright.

## Executor local — teste piloto

A CI 46712209469 aprovou o incremento geográfico. Inventário prioritário: 370 pares não locais preparados, 4 locais e 34 lotes de até 11; ainda nenhuma nova resposta do roteador. O executor `tools.transitous_collect` faz **uma consulta explicitamente iniciada** por padrão (Baden-Baden, até 11 destinos); usa o endpoint público, User-Agent identificável, não segue redirects, não repete requisições automaticamente, para no primeiro erro e preserva o corpo de erro. Reutiliza inspect_batch e summarize; registra corpo, URL, timestamp, status HTTP e hash; exporta plan.json, matrix.json, captures/ e ZIP. Retomar com o mesmo plano ignora capturas já validadas. Usar diretório dedicado, vazio ou de retomada, sem arquivos pessoais.

```bash
python3 -m tools.transitous_collect --query-time 2026-12-05T08:00:00+01:00 --output data42-pilot
```

Enviar data42-pilot.zip para revisão. Se o servidor rejeitar 11 destinos, interromper e investigar; não tentar lotes menores automaticamente. O teste de 11 destinos é protótipo, não autorização de coleta automática. Para coleta multi-base o executor exige referência de coordenação real com o provedor, revisão de licença e opção explícita; nenhuma autorização é presumida. Não usar --all-bases até essa etapa ser satisfeita. Executar apenas após autorização, com --limit explícito e intervalo entre requisições. Não instalar infraestrutura permanente. Testes usam mocks, sem HTTP na CI. Atribuição https://transitous.org/sources/ e https://www.openstreetmap.org/copyright. Política consultada: https://transitous.org/api/.

## Resultado real do piloto manual de 11 destinos

O usuário enviou `data42-pilot.json`, produzido em seu Mac a partir do comando manual proposto na conversa. Corpo original preservado em [data42_pilot_baden_baden_11_raw.json](data42_pilot_baden_baden_11_raw.json); 930 bytes, SHA-256 `b07a19b8b6b32d415066c5d62a56b5abe1e4a59f9c2d4ba9bae077575c31d902`. A data/hora exata de captura e código HTTP não foram fornecidos; não preencher retrospectivamente. A ordem e o contexto são os do comando fornecido ao usuário, não ecoados pela API. Sem metadados completos, não importar como captura homogênea do coletor.

Contexto declarado: Baden-Baden (48.7606;8.2398), 2026-12-05T08:00:00+01:00, `transitModes=TRANSIT`, `preTransitModes=WALK`, `postTransitModes=WALK`, sem os demais parâmetros explícitos do perfil DATA41B. Endpoint experimental one-to-many. 11/11 posições de destino retornadas, 24 alternativas de transporte, 11 objetos de street_duration vazios. Todas as durações finitas, inteiras em segundos e não negativas; transferências inteiras não negativas. Não inferir ausência de caminhada. Alternativas na ordem original, minutos agregados / transferências:

| Destino | Coordenadas | Alternativas |
| --- | --- | --- |
| basel | 47.5596;7.5886 | 191 min / 1; 171 min / 2 |
| belfort | 47.6377;6.8629 | 619 min / 2; 369 min / 3; 253 min / 4 |
| colmar | 48.0794;7.3585 | 259 min / 2; 155 min / 3 |
| freiburg | 47.999;7.8421 | 127 min / 1 |
| haut_koenigsbourg | 48.249383;7.343524 | 304 min / 3; 184 min / 4 |
| interlaken | 46.6863;7.8632 | 338 min / 1; 335 min / 2; 309 min / 3; 305 min / 4 |
| obernai | 48.4627;7.4816 | 439 min / 2; 144 min / 3 |
| paris | 48.8566;2.3522 | 294 min / 3 |
| riquewihr | 48.16672;7.29707 | 284 min / 3; 187 min / 4 |
| strasbourg | 48.5734;7.7521 | 902 min / 1; 107 min / 2; 105 min / 3 |
| vianden | 49.935035;6.202722 | 444 min / 4; 332 min / 6 |

O limite de 11 destinos foi empiricamente demonstrado para uma consulta com os parâmetros simplificados. Não prova capacidade geral do servidor, equivalência de perfil, operação futura, tempos porta a porta ou identidade de itinerário. Strasbourg, por exemplo, tem 105 min / 3 trocas, 107 min / 2 e 902 min / 1; não presumir que sejam serviços equivalentes. Próxima prova: um único lote no perfil explícito DATA41B com metadados e controles detalhados. A matriz oficial continua sem admissões novas e a coordenação para uso automatizado segue pendente.

## Segundo piloto manual — perfil explícito DATA41B

Usuário enviou `data42-validated.json`: [corpo da resposta](data42_pilot_baden_baden_11_explicit_raw.json), 931 bytes, SHA-256 do upload `054dde264f9c3d4840e2eaf96032995c646df806a7174cc283588fcace29b2c9`. Contexto do comando fornecido: mesmas coordenadas, ordem, data e horário do primeiro piloto, com modos terrestres/aquáticos explícitos e parâmetros DATA41B (pre/post WALK 900 s, directMode WALK 1800 s, arriveBy=false). HTTP e horário real da captura ainda não informados. Não inventar metadados ou importar como captura validada pelo coletor. A resposta não ecoa a consulta.

11/11 destinos com alternativas, 24 alternativas ao todo. Em comparação com o primeiro corpo, 10/11 linhas idênticas; única diferença Obernai: alternativa com 3 transferências 8640 s → 11220 s (144 → 187 min), alternativa com 2 transferências permanece 26340 s (439 min). Não atribuir causalidade a filtros, atualização de feed ou qualquer serviço sem controle detalhado. Documentação oficial do endpoint confirma ordem dos destinos e soluções Pareto-ótimas, não confirma identidade dos itinerários. A capacidade estrutural de 11 destinos com perfil explícito está observada; comparar itinerários em `/api/v6/plan` antes de integrar. Nenhuma admissão oficial. Coordenação para coleta automatizada continua pendente.

## Controle detalhado com metadados completos

Arquivo ZIP enviado pelo usuário em 01/12/2026. [Resumo auditado](data42_obernai_control_summary_2026_12.json). SHA-256 dos bytes conferido com metadados; HTTP 200, URL registrada, coordenadas e cinco itinerários completos. Verificação offline independente dos horários, durações, continuidade, fontes, embarque/desembarque e transferências sem erros nesses cinco resultados. O corpo detalhado original de 298610 bytes permanece no ZIP do usuário; não está incorporado ao Git. O resumo não substitui a captura original.

O lote explícito devolveu 187 min/3 transferências; a chegada mais cedo no detalhe é 187 min/4, enquanto a chegada mais cedo com 3 é 189 min. Compatibilidade temporal exploratória, divergência de transferências. A menor duração efetiva detalhada é 160 min, porém chega 339 min após a consulta. Não confundir duração de viagem com tempo desde a consulta. Como o lote anterior ainda carece de metadados, não executar compare_control com contexto inventado. Nenhuma admissão REC06/10/11. Antes da rodada automatizada, coordenar uso com Transitous e revisar licença (https://transitous.org/api/).
## Consolidação pós-review

O protótipo independente entregue fora do repositório era um segundo coletor, com IDs baseados na URL e manifestos diferentes. Não o utilizar para novas rodadas. O empacotador `tools.transitous_bundle` gera um Python zipapp com **os mesmos módulos canônicos** de DATA41B/DATA42 e um plano congelado gerado por prepare_catalog, incluindo coordenadas, origem documental, hashes de requisição e todos os 374 pares. Não há tabela de coordenadas duplicada, nem segundo validador. O Mac precisa apenas de Python 3.10+; não precisa de Git ou instalação de dependências. O plano congelado não permite mudar a data: gerar um novo bundle para outra janela, evitando misturar snapshots.

```bash
# No repositório, gerar o artefato (offline):
python -m tools.transitous_bundle --query-time 2026-12-05T08:00:00+01:00 --output data42.pyz
# No Mac, conferir o plano sem rede:
python3 data42.pyz --dry-run --output data42-pilot
# Uma consulta manual permitida:
python3 data42.pyz --output data42-pilot
```

Não executar novamente o piloto só para testar o bundle; CI testa a paridade offline a partir de diretório sem repositório. Multi-base continua condicionado à coordenação real, licença e limite explícito. Arquivo ZIP inclui apenas arquivos reconhecidos do plano, não conteúdo arbitrário do diretório. A retomada valida capturas existentes antes de HTTP; falha persistida requer --retry-failed explícito, sem apagar o histórico (corpo de erro mais recente, metadados de todos os erros). Não compartilhar arquivo de saída que contenha informações pessoais. Os artefatos históricos são mantidos com a distinção de formato. O controle detalhado continua sendo auditado por tools.transitous_pilot, não por outro validador.

Reverificação offline dos uploads: os três SHA-256 registrados coincidem byte a byte com os arquivos do usuário; nenhum metadado retrospectivo criado para os dois lotes. Não há cobertura oficial nova, semântica de tempo/transferência ainda não confirmada. O ZIP de controle original não está versionado.
