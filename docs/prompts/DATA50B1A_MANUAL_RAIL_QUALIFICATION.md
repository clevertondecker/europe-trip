# DATA50B1A — Qualificação ferroviária dirigida, sem importador

## Objetivo e limites
Completar lacunas relevantes para a escolha de cidade-base, reutilizando o contrato REC06 e os validadores existentes. DATA50B1 #376 foi mergeado com dois ganhos (Reims–Obernai e Kehl–Interlaken); baseline reportada 272/340, 204/238 transportes essenciais, 12 imperdíveis pendentes. Reproduzir baseline na CI antes de declarar novos ganhos. Não construir integração permanente, novo roteador, parser genérico, API, workflow de consulta ou dependência no runtime. Não confundir consulta do usuário com confirmação operacional. Consultas locais de protótipo pequenas e não comerciais, conforme https://transitous.org/api/; contato no User-Agent, atribuição https://transitous.org/sources/ e licenças individuais verificadas antes de incorporar resultados. O repositório público não teve licença open-source confirmada: apenas teste leve de protótipo, não integração/automação.

## Diagnóstico Nancy
Em data/data26c_priority_rail_2026_11.json, origin_id=nancy / destination_id=interlaken contém mínimo selecionado 290 min, média 377 min, chegada publicada Interlaken Ost; quality_review.selected_summary_reproduced=false (rechecagem 289/388 min), station_status=not_reconciled. rail_reference_projection_model.decorate_comparison seleciona DATA26C antes de REC06 e a composição só substitui display ausente. rec10_recommendation_policy.time_evidence_disputed exclui selected_summary_reproduced=false. Assim, inserir a composição de 296 min para West não limpa o conflito: evidências diferentes, destinos físicos distintos, datas e tipos distintos. Causa de precedência identificada estaticamente; confirmar com teste direcionado antes de alterar. Preservar a referência histórica e a composição adiada do manifesto DATA50B1; buscar amostra para Ost após troca anual. Não apagar revisão, trocar estação silenciosamente, reclassificar mínimos ou relaxar REC10. Se necessário propor reconciliação explícita e estritamente limitada ao par com testes de paridade, sem mudança global; se não demonstrada, manter pendente.

## 12 pares congelados
Aachen–Obernai; Arlon–Interlaken; Arras–Interlaken; Baden-Baden–Interlaken; Dijon–Interlaken; Esch–Interlaken; Esch–Obernai; Liège–Interlaken; Namur–Interlaken; Namur–Obernai; Nancy–Interlaken; Trier–Interlaken. Priorizar amostras com potencial de decisão e evidência que possa ser qualificada. Baden-Baden já possui resposta de 20/12 documentada no DATA50B1 (não repetir). Dijon tem candidato crossfeed 238 min a Ost, Nancy tem conflito anterior, Trier tem resumo secundário datado. Primeiro lote: três consultas, depois revisar antes de expandir. Liège/Esch/Namur e demais em fila, não coleta massiva.

## Consultas manuais
Executar individualmente, sem loop/retentativa automática. Data domingo 20/12/2026 às 07:00 CET (amostra após mudança anual, não data real de 2027). Coordenadas de referência da estação: Dijon 47.32337,5.027208 (https://en.wikipedia.org/wiki/Dijon-Ville_station); Nancy 48.68953,6.17466 (https://mapcarta.com/W40800615); Trier 49.75694,6.65194 (https://en.wikipedia.org/wiki/Trier_Hauptbahnhof); Interlaken Ost 46.690424,7.869029 (https://schedules.czech-transport.com/en/5?stop=INTERLAKEN_OST_ST). Coordenadas não são identidade comprovada de embarque; validar nos legs. Formato de consulta já funcionou no piloto. Exemplo de comando local reutilizável, executado manualmente com cada origem, sem código produtivo:

```bash
consultar() {
  curl --fail --show-error --silent -G 'https://api.transitous.org/api/v6/plan' \
    -H 'User-Agent: EuropeTripResearch/1.0 (https://github.com/clevertondecker/europe-trip)' \
    --data-urlencode "fromPlace=$1" \
    --data-urlencode 'toPlace=46.690424,7.869029' \
    --data-urlencode 'time=2026-12-20T07:00:00+01:00' \
    --data-urlencode 'numItineraries=5' \
    --data-urlencode 'minTransferTime=15' \
    --data-urlencode 'realtimeMode=OFF' \
    -o "$2"
}
# executar separadamente:
consultar '47.32337,5.027208' transitous-dijon-interlaken.json
consultar '48.68953,6.17466' transitous-nancy-interlaken.json
consultar '49.75694,6.65194' transitous-trier-interlaken.json
```

Enviar arquivos originais e, se houver erro HTTP ou resposta vazia, informar em vez de repetir automaticamente. Não publicar JSON bruto com geometrias/IDs de requisição; registrar hash, parâmetros, data de captura, fonte e trechos relevantes.

## Gate de qualificação
1. Validar JSON completo, direção, identidade de estações e modalidades; separar caminhada de acesso/transferência, tempo de estação a estação, horários locais, intervalos e data.
2. Extrair operadores, IDs de viagem/serviço, nomes de feeds, referências a stop_times; distinguir mesma fonte de fonte independente. Obter confirmação em fontes oficiais compatíveis e preservar a proveniência.
3. Admitir somente sob contrato existente ou reconciliação explícita previamente revisada. Nunca declarar amostra como mínimo, retorno ou horário 2027.
4. Executar regressões de REC06/REC10/REC11, paridade comparação/planejamento, preservação de evidência histórica e delta exato sem perdas. Reportar ganho real no catálogo de 34 cidades.
5. Após o lote, decidir se novas consultas proporcionam ganho concreto. Não exigir 12 admissões nem continuar coleta sem rendimento. Se zero ganho, priorizar hospedagem e evidência existente.

## Status inicial
Diagnóstico estático de Nancy identificado. Nenhuma nova admissão; nenhuma chamada à API executada pelo assistente; aguardam-se três arquivos fornecidos manualmente. Sem alteração de código produtivo ou política. PR draft, revisão e CI antes do merge.
