# DOC02D3 — Inventário inicial de pesquisa e qualidade

Baseline funcional `5818ed983dd8d7fb3925cd09322e7cd9ab8f2173`, 2037 blobs, 553 Markdown, árvore não truncada. PR #496. [Plano Q1–Q5](../prompts/DOC02D3_RESEARCH_EVIDENCE_QUALITY_KNOWLEDGE.md), 20 critérios iniciais. Nenhuma coleta nova, modificação funcional ou exclusão. Concorrentes #495, #493, #367, #365, #287; não tratar pesquisa aberta como integrada.

## Inventário dirigido inicial

| Domínio | Fontes localizadas | Tratamento |
|---|---|---|
| Seleção e método | CITY_RESEARCH_SOURCE_REGISTRY, DATA24, DATA50A, DATA41B, BASE04A/E | Catálogo de fontes e políticas de pesquisa, não observações automaticamente válidas |
| Proveniência e validação | evidence_validation.py, data13_evidence_validation.py, rail_evidence_unified_model.py, DATA61A, tools/data61a_replay_artifacts.py, tools/validate_research_data.py | Rastrear contratos específicos e replay, sem reabrir extratos privados |
| Comercial e vida urbana | FIN15B, DATA26A, DATA47C/E, DATA48A, BASE04C, DQ20/21, housing_short_stay_research_model.py, data26a_housing_evidence_model.py | FIN governa valores; amostra, identidade, data, ocupação, termos, fontes e incerteza |
| Cobertura e suficiência | DATA47D, DATA51A/C, DATA64, BASE04E, data47d_decision_sufficiency_model.py, tools/data64_sufficiency.py, UX132/133, REC05/11 | Escopo e denominador, lacunas, materialidade e limites do consumidor |
| Review e reprodução | DATA61A, DATA64, BASE04E, FIN15B, validators e CI | Preservar manifests, hashes, relatórios; separar review, schema, replay e aceite comercial |

## Primeiras verificações

| Fonte | Blob SHA | Trecho / achado |
|---|---|---|
| docs/CITY_RESEARCH_SOURCE_REGISTRY.md | 867527a3dc4ccff32224d6293567b9a583a1c178 | 3–17, 50–84: catálogo permanente de descoberta, hierarquia e licenças; leitura integral pendente |
| evidence_validation.py | d6f06d9f8c8fff8b7dbeec2e557051d5aa1e0c63 | 5–23: helper HTTPS/data ISO, não verificação de conteúdo |
| data13_evidence_validation.py | 1ee023fd295e8c277962b1e7febb57884eb11b76 | 53–77, 111–190: classe fonte, URL direcional, parser e manifesto de mínimos; regras específicas DATA13, não universalizar |
| tools/validate_research_data.py | a346099cfafc3bb8faf90acbe40f9502de299897 | 17–97: identidades/aliases, duplicação, duração e baseline exata de contagens; sem confirmar operação/qualidade comercial |
| data47d_decision_sufficiency_model.py | 3ba37cb298773285ba0a517e6e88270ea54052b1 | 43–190: projeção da baseline DATA46B, tarefas e bloqueios localizados; leitura de política e testes pendente |
| docs/prompts/DATA47D_DECISION_SUFFICIENCY.md | 8f3f446b082c1bd01c161f9a9b34384a4916ffd1 | 53–67: B+C aprovado, baseline por cidade e relevância decisória; aprofundamento não altera ranking, evidência ou TripPlan |
| docs/audits/DATA61A_EVIDENCE_INTEGRITY.md | 0d39dab7f76cd895b4569580d11073bb7f81f213 | 5–9: hashes e replay offline de extrato, backup privado externo, licença não implícita; não confirma operação |
| tools/data64_sufficiency.py | 6352b59524462ccde3ed2dd275426259a9eb551e | 15–19, 40–181: símbolos de assinatura, proveniência, janela, limiares e auditoria localizados; sem alegar execução atual |
| docs/audits/DATA64_SUFFICIENCY.md | 6a68f5db2bde7d7c5b1acc87c9c3acb173439da9 | 21–75: recorte histórico, intervalos condicionais, cesta comum por par, seis hipóteses ainda não admitidas, encerramento amplo condicional, reprodução imutável |
| docs/audits/BASE04E_FINAL_ACCEPTANCE.md | ebf229b622fa90d7501adcffa4083b17e7ab65e4 | 3–27: snapshot histórico de 177 direções novas, 39×68 e núcleo 39×30; paridade 34 tradicionais; 13→99/150 no núcleo das cinco, 99/340 no integral; todas insuficientes integralmente; sem adoção/exclusão; 51 lacunas de triagem não são impedimento permanente; meta não quota. Relatório registra gates ainda pendentes na época, não confundir com status atual do PR integrado |
| docs/audits/FIN15B_TECHNICAL_REVIEW_AND_SUFFICIENCY.md | e7b55a34a50ed86c8ec2b9a1cdd6da02258fe0c3 | 26–39: exemplos de identidade cruzada, escopos comerciais incompatíveis e ausência de robustez; parecer histórico favorável à técnica, não aceite comercial integral; preservar as condições e não extrapolar conclusão |

## Distinções já sustentadas

- DATA64: referências utilizáveis nos dois sentidos e limiar comum não comprovam bate-volta mesmo dia. Sensibilidade é extremo matemático com tempos existentes fixos, não previsão; cesta comum tem denominador por dupla. Reabrir pesquisa se lacuna de destino desejado ou condição obrigatória material alterar comparação; não exigir preencher 100% sem justificativa.
- BASE04E: objetivo de pares avaliáveis não é quota de admissão. Uma lacuna, amostra bilateral sem par compatível ou falta de calendário não equivale à inexistência de serviço. O relatório final de aceite é histórico, algumas etapas estavam pendentes no momento da redação. Não confundir categoria no núcleo com catálogo integral ou base oficial.
- FIN15B: uma unidade anunciada em dois canais não é duas propriedades; várias unidades de um operador não provam independência comercial. Faixa com n=1 ou bloqueios relevantes não é faixa robusta. Não repetir consultas idênticas indefinidamente nem reduzir orçamento por preço contextual. Verificar fases posteriores e FIN16 aberto antes de afirmar estado atual.
- DATA61A: replay de extratos e hashes exige arquivos exatos, sem reconstrução do feed integral; backup privado não é autorização de publicação.
- Validadores estruturais não substituem evidência original e review formal; não mudar contagem esperada para passar pipeline sem reconciliar diferença.

Próximo: ler produtores e testes de Q1–Q5, conferir contratos de admissão BASE04E e replays, identidade comercial e critérios de amostra, cobertura UX132/133 e REC05/11, congelar PRE. Nenhum teste executado nesta rodada; nenhum artefato privado, consulta externa ou CI nova avaliada. Gate A ainda em investigação.
