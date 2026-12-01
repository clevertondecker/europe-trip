# DATA41A — proposta pragmática: roteamento existente e evidência proporcional à finalidade

**Status: proposta para revisão independente. Substitui a versão anterior do PR #316. Não implementar, alterar contratos ou catálogo, iniciar coleta em massa ou fazer merge nesta etapa.**

## Prompt

Atue como Staff Software Engineer, especialista em Python, GTFS, roteamento multimodal, qualidade de dados e arquitetura pragmática. Revise criticamente a proposta abaixo no repositório `clevertondecker/europe-trip`.

O Europe Trip é um aplicativo pessoal para planejar uma viagem de casal, não um motor de roteamento, uma plataforma comercial de transporte nem um sistema de venda de passagens. Precisamos de referências comparáveis e suficientemente confiáveis para escolher cidades-base, avaliar bate-voltas e pernoites e montar um roteiro. A confirmação definitiva de horários e preços ocorrerá com operadores, quando a viagem se aproximar.

A hipótese é que um serviço de roteamento existente, preferencialmente Transitous, associado ao **modelo de evidência proporcional à finalidade**, possa aumentar substancialmente a cobertura com menos trabalho humano. Não presuma que a hipótese seja verdadeira. Questione tanto a escolha do serviço quanto a necessidade e os efeitos da mudança semântica proposta. O objetivo é validar a solução mínima antes de escrever código permanente.

## 1. Baseline e problema verificável

- PR #315, HEAD `d481350e07819f4b1c90fe36d9f09998504c92c7`. [CI 46678935022](https://github.com/clevertondecker/europe-trip/actions/runs/46678935022): 1.725 testes, 3 ignorados, zero falhas.
- Catálogo: 34 bases × 59 destinos = 2.006 pares dirigidos; 836 utilizáveis (41,67%), 867 documentados, 1.170 não utilizáveis. Cesta dos 11 prioritários: 245/374 utilizáveis (65,51%), 254/374 documentados; faltam 129 utilizáveis.
- Níveis REC11 medidos: A=0, B=15, C=787, D=1.170, local=34. O nível C representa 94,14% dos 836 utilizáveis. Logo, já aceitamos referências indicativas; o gargalo pode estar no ingresso de novas evidências, não na existência de níveis de confiança.
- DATA41A [run 46665255556](https://github.com/clevertondecker/europe-trip/actions/runs/46665255556): 93 amostras GTFS, 33 pares distintos, quatro admissões (uma confirmação exata, dois mínimos históricos corroborados e uma tabela oficial de ônibus). Restam 30 candidatos daquela coleta, não necessariamente qualificados.
- As quatro bases inicialmente escolhidas tinham meta de 30/59: Lörrach 10, Baden-Baden 12, Esch 14, Saarbrücken 15; faltam 69. Não excluir bases por cobertura baixa nem alterar a meta silenciosamente. Propor que a próxima rodada, se o método for validado, cubra as lacunas dos 11 destinos prioritários em todas as 34 bases e depois expanda para os 59 destinos.
- Os 36 rechecks documentais pendentes do DATA40C permanecem separados, não são novas admissões.
- Viagem em 2027: trabalho remoto durante a semana, passeios de fim de semana, pernoites ocasionais; Paris obrigatória sem veto de três horas. Não prometer horários futuros nem declarar uma cidade inviável apenas por duração de ida.

Leia os manifestos e relatórios DATA37/39/40/41 em `docs/audits/`; `rec06_base_research_model.py`, `rec10_recommendation_policy.py`, `rec11_evidence_model.py`, `rail_reference_projection_model.py`, `base_recommendation_model.py`, `tools/audit_data40a_catalog.py`, `tools/audit_rec11_evidence.py` e testes pertinentes. Consulte versões anteriores do #316, especialmente `f47ca1d2098aae99b1f562dfbc7d8564d9d107e4`. Cite caminhos, funções e evidências; não inferir comportamento de nomes de arquivos.

## 2. Modelo proposto: rigor proporcional ao uso, sem novos motores

| Finalidade | Informação mínima necessária | Tratamento proposto |
| --- | --- | --- |
| Comparar cidades-base | Referência logística comparável, origem/destino, duração, data/janela, fonte, modo e limitações | Referência indicativa, potencialmente REC11 C |
| Montar roteiro | Itinerário integral plausível, trechos, paradas, partida/chegada, transferências e, quando relevante, retorno | Aprofundar a consulta; nível C pode descrever uma opção, sem chamar de serviço confirmado. Preservar B/A quando sustentados |
| Comprar passagens | Horários, disponibilidade, condições e preços atualizados | Conferir diretamente com operadores, fora da pretensão de garantia do aplicativo |

Não criar três modelos, camadas ou mecanismos de recomendação. As finalidades são conceituais, não novos níveis de confiança. Reutilizar os níveis REC11 existentes (A/B/C/D/local) e seus propósitos. REC11 A/B não garantem operação real, disponibilidade de bilhetes ou 2027. REC11 C não significa confirmação de serviço.

### 2.1 Evolução mínima candidata do REC06

O REC06 já tem categorias como `secondary_rail_summary` (mínimo publicado) e `secondary_complete_option` (opção integral multimodal). Antes de propor novo campo ou categoria, testar se é possível reutilizar um contrato existente sem distorcer sua semântica. Em particular, não classificar um trem como multimodal apenas para aproveitar um contrato existente; não chamar duração calculada de mínimo publicado.

Se houver lacuna real, avaliar uma única representação explícita de **referência de itinerário calculado por roteador**, por exemplo `router_planning_reference` com tipo de duração distinto (nome ilustrativo, não decisão de schema). Deve suportar trem, ônibus ou combinação de modos sem atribuir qualidade oficial indevida. Preferir a menor alteração que preserve contratos existentes e seleção de evidências. Se uma resposta one-to-many contiver apenas duração agregada, não apresentá-la como itinerário integral: avaliar se serve como estimativa de comparação, separadamente de uma opção detalhada. Se não houver forma segura de comparar ou rastrear, mantê-la fora da qualificação.

Exemplo conceitual, não registro real nem contrato aprovado:

```yaml
base_id: <id real do catálogo>
destination_id: <id real do catálogo>
kind: <contrato existente compatível ou referência calculada proposta>
duration_kind: <estimativa calculada ou duração de opção observada; nunca mínimo publicado por inferência>
duration_min: <valor realmente retornado>
mode: <modo efetivo>
source_url: <serviço e referência reproduzível>
checked_at: <data da consulta>
query_context: <data amostrada, janela, fuso, parâmetros, escopo dos endpoints>
origin: <id/coordenada/parada efetivamente consultada>
destination: <id/coordenada/parada efetivamente consultada>
limitations: <proveniência, horizonte, percurso e ressalvas>
return_verified: false
valid_for_2027: false
```

Para opção detalhada, preservar identificação dos trechos, horários, operadores e conexões quando retornados. Para estimativa agregada, declarar ausência desses detalhes. Avaliar o mínimo necessário para reproduzir a consulta (parâmetros e versão/instante, resposta ou trecho permitido e hash quando útil), sem exigir armazenamento duplicado de cada feed, resposta integral ou novo manifesto por par sem justificativa. Atribuição e licença continuam obrigatórias.

### 2.2 O que manter, simplificar e postergar

| Validação | Diretriz a revisar |
| --- | --- |
| IDs, origem/destino, sentido, escopo dos endpoints | Manter; nunca tratar estação periférica como destino final |
| Duração, unidades, data/fuso, coerência temporal e completude quando alegada | Manter |
| Fonte, proveniência, data de consulta, limitações, duplicidade | Manter |
| Distinção entre estimativa, opção, mínimo publicado e serviço datado | Manter |
| Segunda fonte para referência preliminar | Não universalizar; avaliar necessidade por risco e finalidade |
| Reprocessar calendários, permissões e GTFS de todos os trechos | Potencialmente redundante se o roteador validado fizer isso; preservar para alegações que realmente exigem evidência original |
| Conferir exatamente o mesmo serviço em duas fontes | Manter para alegação de serviço exato corroborado; não exigir de duas opções distintas apenas porque têm o mesmo par |
| Retorno, frequência, tarifas, obras e operação definitiva | Aprofundar quando material à decisão e antes de reservar; desconhecido não é confirmado |
| Auditorias e snapshots históricos | Preservar integridade e rastreabilidade; evitar multiplicar artefatos sem ganho demonstrado |

Não remover validações por conveniência. Identificar onde a verificação previne um erro capaz de mudar a decisão e onde apenas repete informação processada pelo provedor. O REC06 não exige duas fontes universalmente: explicar exatamente quais contratos exigem corroborar e por quê. Não reclassificar automaticamente dados D antigos como C; investigar se cada um tem evidência válida ou conflito material não resolvido.

### 2.3 REC10 e comparabilidade — proteção indispensável

Manter política de comparação sobre conjuntos de destinos equivalentes, separação de ausência de informação e inviabilidade, cobertura de imperdíveis e ausência de ranking global. Não reduzir as 34 bases nem confundir prioridade turística com proximidade obrigatória.

Atenção: o consumidor atual compara principalmente mínimos ferroviários publicados; uma duração de opção em janela específica ou porta a porta NÃO é automaticamente equivalente. Não colocar novos minutos em `display_min` e somá-los aos mínimos antigos como se fossem a mesma grandeza.

Proponha a menor forma de preservar comparabilidade no motor existente:
- escolher uma semântica uniforme e documentada para o piloto (por exemplo, estação/centro a destino com endpoints e janelas equivalentes; última milha integral quando necessária);
- comparar referências calculadas entre si sob parâmetros equivalentes; se a fonte antiga tiver escopo ou métrica diferente, exibir/avaliar separadamente, ou demonstrar equivalência antes de combinar;
- investigar variação por janela/dia útil versus fim de semana e sensibilidade próxima das faixas 60/120/180 min; não inventar médias, mínimos globais ou intervalos estatísticos;
- preferir uma regra de seleção/qualificação existente, com alteração semântica localizada apenas se necessária; não criar um motor paralelo, novo score ou ranking;
- não substituir silenciosamente referências de nível A/B ou evidências antigas válidas. Preservar evidências divergentes e verificar diferenças materialmente relevantes; distinguir serviços alternativos legítimos de conflitos da mesma observação.

Avalie como essa proposta afetaria REC06, projeção ferroviária, REC10, REC11, UX, métricas e testes. Se não for possível manter comparações justas com uma pequena alteração, recomendar apenas uso exploratório e não ampliar o modelo até demonstrar solução.

## 3. Hipótese de fonte: Transitous primeiro

Documentação: https://transitous.org/ ; https://transitous.org/api/ ; https://github.com/public-transport/transitous .

Verificar documentação atual, endpoints/versões, feeds por país e modo, dados internacionais, cobertura de última milha, datas de atualização, horizonte, proveniência, IDs de operadores/serviços/paradas, resposta completa, fusos, caminhos a pé e restrições. Confirmar condições de uso, atribuição, licença e possibilidade de armazenar referências.

A revisão anterior não obteve itinerários por DNS/acesso externo indisponível. Não há taxa de sucesso observada. Encontrou documentação do MOTIS e política comunitária, mas isso não valida a instância. O repositório era público sem LICENSE identificada na raiz do HEAD analisado; verificar a situação atual. Não confundir repositório público com licença open source nem acesso público com autorização para automação. Confirmar com a comunidade os requisitos para consultas automatizadas e volumes planejados; não criar licença ou solicitar autorização em nome do usuário nesta revisão.

Investigar `/api/experimental/one-to-many-intermodal` e o endpoint de planejamento detalhado que estiver realmente documentado/ativo. Verificar:
- se one-to-many está habilitado na instância pública e aceita os parâmetros pretendidos;
- número permitido de destinos, requisições, janelas, modos, limites e significado das durações;
- se aceita os pontos reais do catálogo e devolve resultados rastreáveis e completos para a finalidade de comparação;
- se necessita de consulta detalhada adicional, e para quantos pares;
- comparar poucas consultas one-to-many e plan com mesma origem, destinos, data, janela e escopo, somente sob condições de acesso permitidas. Diferença de duração não prova erro se as opções são distintas.

34 consultas por janela para 34 bases × 59 destinos é somente cenário ideal se 59 destinos forem aceitos por chamada, sem detalhamentos nem tentativas adicionais; não confundir com desempenho ou uso autorizado. Investigar no máximo um serviço complementar e apenas se resolver falha observada com ganho marginal material. Não hospedar MOTIS/OTP, reconstruir redes nem desenvolver framework multi-provider.

## 4. Piloto real antes de código permanente

Confirme IDs, coordenadas/paradas e estado projetado no catálogo (não só presença no overlay REC06). Consultar uma amostra inicial de 12 pares:
- Baden-Baden → Lyon; Esch-sur-Alzette → Trier;
- Colmar → Riquewihr; Saverne → Haut-Koenigsbourg;
- Baden-Baden → Mulhouse; Baden-Baden → Kehl;
- Saarbrücken → Stuttgart; Lörrach → Interlaken;
- Esch-sur-Alzette → Basel; Baden-Baden → Bruges;
- Dijon → Obernai; Lörrach → Oeschinensee.

Controles REC06 já observados: Lyon 263 min (serviço datado), Trier 74 min (ônibus), Riquewihr 28 min (ônibus), Haut-Koenigsbourg 131 min (opção multimodal), Obernai 174 min (mínimo publicado). Confirmar a seleção real e a comparabilidade antes de usá-los como controles. Candidatos GTFS não são confirmações. Não exigir o mesmo serviço em controles quando datas/janelas ou métricas são distintas; avaliar diferenças materialmente relevantes e explicar o escopo.

Escolha datas concretas dentro do horizonte atual, dia útil e sábado quando permitido, janelas equivalentes e fuso explícito. Não usar automaticamente datas antigas; não extrapolar para 2027. Use chamadas manuais permitidas ou experimentação descartável sem código permanente, dependências ou workflows novos. Não realizar coleta massiva nem contornar DNS, bloqueios ou regras de acesso. Se for impossível consultar, indicar exatamente o bloqueio e fornecer roteiro reproduzível para ambiente autorizado, sem inventar itinerários ou disponibilidade de endpoint.

Teste one-to-many com poucos destinos e compare com plan, se disponível e permitido. A tabela de resultados deve separar:
- par, estado atual, endpoint, parâmetros e data;
- duração calculada, escopo, modos, itinerário e informações efetivamente retornadas;
- comparabilidade com controles, diferença material, limitações;
- elegível **sob contrato atual**, elegível **somente sob a proposta** (não é admissão), pendente, incompleto, conflito ou acesso indisponível;
- trabalho humano adicional necessário e justificativa.

Avaliar primeiro a utilidade para comparação; aprofundar detalhes, retorno e custo onde necessário. A estimativa de tempo não prova tarifa. Sem modificar catálogo, ganho de cobertura confirmado = zero; simular apenas o efeito de propostas qualificáveis. Distinguir consultas bem-sucedidas, itinerários completos, referências comparáveis e admissões reais.

## 5. Critérios de decisão e expansão

Propor limites antes do piloto, ajustados à amostra e às permissões. Sinal exploratório sugerido: pelo menos 9/12 referências adequadas à finalidade, sem erro material nos controles; separar controles de lacunas e não usar esse limiar como prova estatística. Medir por estrato e especialmente novas lacunas, último trecho, fronteiras e modalidades. Se houver divergência relevante perto de faixas de conveniência, aprofundar antes de usar para recomendações.

Medir referências potencialmente utilizáveis por hora humana ativa, consultas por referência, necessidade de validação adicional, taxa de lacunas resolvíveis, ganho marginal de um segundo serviço e custo de manter a solução. Sem baseline histórica medida, declarar limitação e propor pequena comparação prospectiva; não fabricar produtividade. Orçamento proposto: até 120 min de esforço humano ativo para investigação/piloto autorizado; não promessa de duração da IA. Se nenhum acesso permitido ou evidência útil, encerrar como inconclusivo, sem construir ferramenta para resolver um bloqueio ainda não diagnosticado.

Se piloto mostrar valor e acesso for autorizado, propor futura expansão incremental:
1. Revisar resultado e aprovar separadamente a alteração semântica mínima, se necessária. Não alterar contratos nesta investigação.
2. Testar pequena amostra e projetar comparação no motor existente, sem sobrescrever dados antigos; validar deltas e ausência de viés.
3. Completar as lacunas dos 11 destinos prioritários para todas as 34 bases (129 ainda não utilizáveis no baseline; nem todas necessariamente resolvíveis pelo roteador).
4. Expandir aos 59 destinos conforme produtividade comprovada e qualidade.

Se o Transitous apenas produzir candidatos que exigem a mesma pesquisa individual, se o endpoint experimental não estiver disponível, se faltarem permissões ou se a semântica não permitir comparações justas, não assumir integração obrigatória. Comparar com plan isolado, fontes documentais, lote GTFS já existente e uso pontual do roteador. Um resultado negativo é aceitável. Nenhum segundo serviço sem ganho marginal observado.

## 6. Arquitetura e redução de complexidade

Preferir zero código permanente nesta fase. Após validação, se necessário, propor a menor integração de consulta/importação com o esquema e projeção existentes, cache e limites conforme política, sem integração preventiva. Não criar banco, serviço, scheduler, biblioteca ou abstração multi-provider. Não apagar coletores, testes e snapshots úteis; identificar duplicações concretas e remover/postergar somente em mudança separada, quando o ganho for demonstrável. Não propor refatoração ampla como pré-requisito de coleta. Preservar os dados e testes históricos; não afrouxar asserts para obter cobertura.

Compare cinco estratégias: GTFS atual, Transitous exclusivamente, Transitous + um complemento, roteadores para estimativas com aprofundamento sob demanda, e simplificação semântica dos contratos. Compare cobertura observada/potencial, esforço humano e de desenvolvimento, manutenção, dependência externa, comparabilidade, qualidade e risco decisório.

## 7. Entrega da segunda opinião

Apresente:
1. Diagnóstico de proporcionalidade REC06/10/11, com funções/regras concretas; indique o que já é suficiente e o que realmente bloqueia o uso de referências calculadas.
2. Crítica do modelo de evidência por finalidade: aproveitar contrato existente ou propor a menor evolução semântica; explique campos, escopo, classificação e impacto no consumidor atual. Mostre como impedir mistura indevida de mínimos e opções e proteger dados antigos.
3. Consultas reais do Transitous, incluindo tentativa one-to-many se permitida; resultados observados, rastreabilidade, limites e bloqueios. Se não houve respostas, declarar piloto inconclusivo.
4. Validações a manter, simplificar ou postergar, com justificativa baseada no risco para a decisão.
5. Estimativa fundamentada de cobertura, esforço e custo; separar cenário condicional de evidência observada e ganho confirmado.
6. Comparação de alternativas e parecer go/no-go para cada incremento, com escopo e critérios de interrupção.
7. Responda explicitamente: **se fosse seu aplicativo pessoal, o que adotaria, manteria, simplificaria e deixaria de desenvolver? Qual a próxima ação de maior retorno com menor esforço?**

Seja crítico. Não preserve decisões somente por investimento passado, mas também não flexibilize evidência para aumentar números artificialmente. **Somente investigação e proposta. Não implemente, modifique contratos, catálogo, arquivos ou PRs e não faça merge.**
