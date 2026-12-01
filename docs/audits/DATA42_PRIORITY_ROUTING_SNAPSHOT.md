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

A expectativa, a confirmar na CI, é 370 pares não locais preparados, 4 locais, 0 bloqueados por coordenadas, 34 lotes se o servidor aceitar 11 destinos; não confundir preparação com resultados. Com lote 3, 136 lotes. Parâmetros fixos, data histórica da amostra, limites de caminhada 15 min. O endpoint experimental tem limite de quantidade configurado no servidor, ainda não medido acima de 3. Referência: https://skmtc.dev/motis-project/apis/motis-api/docs/api/experimental/one-to-many-intermodal/get.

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
