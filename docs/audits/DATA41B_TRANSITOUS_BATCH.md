# DATA41B — execução experimental offline

Prompt: [DATA41B](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/DATA41B_TRANSITOUS_BATCH.md). A ferramenta não dispara HTTP, não altera dados de produção e não qualifica evidência REC06. Usa a cesta DATA39A e os loaders atuais. Coordenadas são referências geográficas existentes (não domicílio real), com precedência attractions > supplemental > DATA23 > exploration > itinerary. Atrações específicas preservam a precisão disponível; coordenadas ausentes continuam no denominador. Antes da coleta, revisar pontos de referência e completar lacunas com fontes geográficas verificadas, sem inventar estações ou coordenadas.

```bash
python -m tools.transitous_batch prepare --query-time 2026-12-05T08:00:00+01:00 --output plan.json
# A saída contém request_urls indexadas pelo request_id. Não executá-las em lote sem coordenação.
# Para uma captura manual permitida, salvar o corpo em captures/<request_id>.json
# e os metadados registrados durante a captura em captures/<request_id>.meta.json.
mkdir -p captures
python -m tools.transitous_batch summarize --plan plan.json --captures captures --output matrix.json
python -m unittest discover -s tests -p 'test_transitous*.py'
```

Padrão: no máximo 3 destinos por requisição, tamanho observado, não limite do servidor; --batch-size 11 somente experimento autorizado; --full inclui os 59 destinos atuais. O ID SHA-256 vincula o contexto de consulta, o hash da captura referencia bytes locais. Como a resposta não ecoa destinos, o operador deve preservar a associação e ordem; hash não comprova proveniência independente. Não importar capturas antigas de estações com um plano centro a destino. O arquivo de saída é experimental e não substitui o catálogo. Direções e datas são explícitas; nenhum retorno, preço, serviço ou operação 2027 confirmado.

Contagens distinguem local, missing_coordinate, awaiting_capture, invalid_capture, transit_returned, walking_only e no_result. Um no_result não é ausência de serviço. Alternativas públicas e caminhada ficam separadas. O comparador de controle aceita relatório do piloto detalhado somente com contexto equivalente e parâmetros declarados, compara menor duração agregada à chegada mais cedo da janela detalhada; margem 5 min é critério exploratório, não confirmação semântica.

A resposta real de 3 destinos (estação a estação) fornecida pelo usuário entra apenas em teste offline. A fixture de controle reproduz valores observados em um objeto mínimo sintético, não é nova captura. Não representa matriz homogênea centro a destino. Não foram feitas consultas em lote. A política https://transitous.org/api/ exige coordenação para uso automatizado, licença adequada e atribuição. Documentação do endpoint: https://skmtc.dev/motis-project/apis/motis-api/docs/api/experimental/one-to-many-intermodal/get. Nenhuma alteração em REC06/10/11.

## Verificação do inventário de coordenadas

Leitura independente dos seis conjuntos arquivo/campo, com a mesma precedência e aliases: 16/34 origens, 10/11 destinos prioritários. Sem coordenadas adequadas: selestat, saint_louis, belfort, besancon, thionville, haguenau, saverne, offenburg, kehl, karlsruhe, saarbrucken, trier, lorrach, aachen, arlon, liege, namur, esch. Destino faltante: belfort (também base). 157 pares consultáveis, 213 com lacuna geográfica, 4 locais; 61 lotes de até 3 no inventário atual, ou 16 lotes se até 11 for suportado. Isso mede preparação, não resultados de transporte. A CI deve reproduzir essas contagens; não são admissões. Coordenadas de cidades precisam ser confirmadas antes de se alegar metodologia homogênea.

O plano é validado mesmo sem capturas: malha retangular, correspondência par/requisição, coordenadas, hash e metodologia única. O subcomando `compare` exige o relatório detalhado produzido com `--metadata`, além dos metadados da captura agregada. Exemplo: `python -m tools.transitous_batch compare --plan plan.json --request-id ID --destination-id ID_DESTINO --capture captures/ID.json --metadata captures/ID.meta.json --detail detail-report.json --output control.json`.

A configuração de CI existente foi estendida ao PR empilhado sobre data41a-low-coverage-research para executar os testes e contratos atuais; nenhuma consulta externa Transitous faz parte desse workflow. Rever o filtro da branch quando o PR deixar de ser empilhado.

## Ajustes pós-review

A CI 46705553634 executou 1743 testes (1 falha e 3 skips). A falha revelou que um campo id no objeto de coordenadas podia sobrescrever o ID do destino. Corrigido na origem; teste específico de regressão. Contagens geográficas são observações de auditoria, não valores fixos de teste.

Cada captura nova deve guardar quatro campos em seu arquivo .meta.json: request_url (URL efetivamente enviada), captured_at (ISO 8601 com offset, momento real da coleta), http_status (inteiro), sha256 (hash dos bytes originais do corpo). A mesma estrutura serve para o plan detalhado, fornecida ao comando do piloto com --metadata. Não inventar esses metadados retrospectivamente para as capturas históricas. Em importação, URL, ordem, status HTTP e hash são confrontados; ausência/inconsistência gera invalid_capture. Hashes idênticos em lotes diferentes são sinalizados para revisão, não descartados automaticamente; a associação é declarada pelo operador, não autenticada pelo provedor. Compare exige parâmetros compartilhados explícitos nos dois registros e traduz directMode/directModes. Não aceita a declaração avulsa de parâmetros; diferença nas trocas é distinguida da concordância temporal. Mesmo com 5 minutos e transferências iguais, não confirma identidade do itinerário, horizonte de busca ou semântica.

Modos de transporte público terrestre/aquático incluem metrô, suburbano, ferroviário e teleférico; AERIAL_LIFT aceito no piloto detalhado. --walk-minutes 15 (padrão), 30 ou 45 permite ensaios separados com limites uniformes; não misturar matrizes nem supor que servidor respeita tempos maiores que sua configuração. Os limites são segundos conforme documentação MOTIS; novos perfis ainda exigem teste real. Coordenadas atuais recebem routing_point_verified=false e o plano coordinate_review_required=true: não são pontos centrais auditados. Verificação das referências e obtenção de coordenadas faltantes permanecem tarefas geográficas antes da matriz em escala. Nenhuma admissão, chamada externa ou mudança de catálogo nesta correção.
