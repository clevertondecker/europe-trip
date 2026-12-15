# DATA — Curadoria regional de destinos (Alsácia, Floresta Negra, Suíça)
Aprovado pelo mantenedor em 14/12/2026. Objetivo: melhorar a decisão de base e a qualidade dos passeios, não maximizar o número de cartões. Tripbase é descoberta, nunca fonte de verdade; nenhuma estimativa ou score editorial externo entra em cálculos. PR independente de FIN14 (#471) e UX147 (#472).

## Triagem inicial (não é aprovação de viabilidade)
| Candidato | Fonte turística independente do Tripbase | Decisão inicial |
|---|---|---|
| Eguisheim | https://www.visit.alsace/en/sit/253000781-eguisheim/ | Piloto exploratório: circuito medieval distinto |
| Kaysersberg | https://www.visit.alsace/en/sit/230103289-castle-of-kaysersberg/ | Pesquisar agrupamento com vilarejos; castelo |
| Ribeauvillé | https://www.visit.alsace/en/sit/229002137-three-castles-of-ribeauville/ | Pesquisar agrupamento e acesso às ruínas |
| Gengenbach | https://www.gengenbach.info/gengenbach-entdecken/altstadt | Piloto: núcleo histórico alemão |
| Triberg | https://www.triberg.de/english/tourismus-1/sights/germanys-highest-waterfalls | Pesquisar última milha, tarifa e retorno |
| Titisee | https://www.hochschwarzwald.de/en/things-to-see/explore-lake-titisee | Piloto: lago e natureza, experiência diferente |
| Heidelberg | https://www.heidelberg-marketing.de/en/discover/sights | Pesquisar pernoite/tempo real e custo |
| Grindelwald | https://www.myswitzerland.com/en-ch/destinations/grindelwald/ | Comparar com Wengen e Lauterbrunnen, operação sazonal |
| Thun | https://www.myswitzerland.com/en-ch/destinations/thun/ | Comparar com Interlaken e circuitos do lago |
| Cataratas do Reno | https://www.myswitzerland.com/en-ca/experiences/the-rhine-falls/ | Pesquisar estações, última milha e retorno |

Referência logística histórica para os vilarejos (não confirma 2027): https://kutzig.fr/en/schedules/ . Nunca importar o alegado bonde Strasbourg–Freiburg do Tripbase. Coordenadas de piloto são centros/pontos de referência aproximados, não estações nem distâncias medidas.

## Implementação incremental e gates
- Primeiro piloto de três destinos no mecanismo suplementar existente (descoberta, escolhas e custos desconhecidos); não editar snapshots canônicos 30x46, nem baseline para fazer testes passarem. Se contratos históricos exigirem isolamento adicional, separar o overlay explicitamente e atualizar seus consumidores de forma coerente.
- Fazer revisão independente de todos os candidatos; não forçar dez inclusões. Avaliar valor marginal, similaridade, acesso multimodal e calendário setembro–novembro, ida/volta, última milha, preço e duração com fonte, data e unidade. Sem prova, manter desconhecido; sem potencial claro, adiar/rejeitar. Pesquisar operadores oficiais, não apenas agregadores; nada garante 2027.
- Rota dos vinhos: não somar vários vilarejos como dias completos independentes, nem multiplicar bilhete compartilhado. Comparar cenários com mesmo conjunto de destinos selecionados, sem alterar pesos/política. Não excluir base por dado faltante.
- Enriquecimentos a investigar: Unterlinden (Colmar), Palais Rohan/Orangerie (Strasbourg), Schauinsland (Freiburg), Friedrichsbad/Caracalla (Baden-Baden), Fondation Beyeler/Kunstmuseum (Basel), Mürren/Schilthorn e lago Brienz. Não anexar localidades com geometria distinta como se fossem centrais; preservar acesso e preço específicos. Não duplicar IDs ou experiências equivalentes.
- Validar fotos com autoria/licença e localização; placeholder explícito enquanto não verificadas. Não copiar imagens do Tripbase.
- Auditar discovery/wishlist (incluindo backup), comparação/REC, mapa, cobertura, escolhas do roteiro/agenda, pacotes e validação, cotações/ledger/simulações, agrupamentos e persistência. As projeções atuais não são idênticas: ux501, trip01, ux62, ux503 e catalog_plan_validation são pontos sensíveis. Reutilizar contratos existentes; nenhuma alteração de plano real, base oficial, cotações privadas ou FIN14.
- Antes do merge: comparar baseline e piloto, garantir paridade dos planos sem novos destinos, testar inclusão explícita/remoção/restore de novos IDs, despesas desconhecidas não zero, rotas sem evidência não elegíveis, ausência de regressão de Itália, fotos e cobertura. Rodar CI, testes unitários, validate_research_data, replay financeiro e QA Streamlit desktop/mobile. Review técnico de toda mudança; registrar pendências e não fazer merge enquanto houver falhas ou impacto não demonstrado.
