# DATA41B — execução experimental offline

Prompt: [DATA41B](../prompts/DATA41B_TRANSITOUS_BATCH.md). A ferramenta não dispara HTTP, não altera dados de produção e não qualifica evidência REC06. Usa a cesta DATA39A e os loaders atuais. Coordenadas são referências geográficas existentes (não domicílio real), com precedência attractions > supplemental > DATA23 > exploration > itinerary. Atrações específicas preservam a precisão disponível; coordenadas ausentes continuam no denominador. Antes da coleta, revisar pontos de referência e completar lacunas com fontes geográficas verificadas, sem inventar estações ou coordenadas.

```bash
python -m tools.transitous_batch prepare --query-time 2026-12-05T08:00:00+01:00 --output plan.json
# A saída contém request_urls indexadas pelo request_id. Não executá-las em lote sem coordenação.
# Para uma captura manual permitida, salvar a resposta em captures/<request_id>.json.
mkdir -p captures
python -m tools.transitous_batch summarize --plan plan.json --captures captures --output matrix.json
python -m unittest discover -s tests -p 'test_transitous*.py'
```

Padrão: no máximo 3 destinos por requisição, tamanho observado, não limite do servidor; --batch-size 11 somente experimento autorizado; --full inclui os 59 destinos atuais. O ID SHA-256 vincula o contexto de consulta, o hash da captura referencia bytes locais. Como a resposta não ecoa destinos, o operador deve preservar a associação e ordem; hash não comprova proveniência independente. Não importar capturas antigas de estações com um plano centro a destino. O arquivo de saída é experimental e não substitui o catálogo. Direções e datas são explícitas; nenhum retorno, preço, serviço ou operação 2027 confirmado.

Contagens distinguem local, missing_coordinate, awaiting_capture, invalid_capture, transit_returned, walking_only e no_result. Um no_result não é ausência de serviço. Alternativas públicas e caminhada ficam separadas. O comparador de controle aceita relatório do piloto detalhado somente com contexto equivalente e parâmetros declarados, compara menor duração agregada à chegada mais cedo da janela detalhada; margem 5 min é critério exploratório, não confirmação semântica.

A resposta real de 3 destinos (estação a estação) fornecida pelo usuário entra apenas em teste offline. A fixture de controle reproduz valores observados em um objeto mínimo sintético, não é nova captura. Não representa matriz homogênea centro a destino. Não foram feitas consultas em lote. A política https://transitous.org/api/ exige coordenação para uso automatizado, licença adequada e atribuição. Documentação do endpoint: https://skmtc.dev/motis-project/apis/motis-api/docs/api/experimental/one-to-many-intermodal/get. Nenhuma alteração em REC06/10/11.
