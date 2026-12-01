# DATA41A — investigação de viabilidade de coleta em escala com serviços de roteamento existentes

**Status: proposta para investigação e segunda opinião. Substitui a proposta source-driven anterior do PR #316. Não integrar serviços, desenvolver código permanente, alterar o catálogo ou fazer merge nesta etapa.**

## Prompt para revisão independente

Atue como Staff Software Engineer, especialista em Python, GTFS, roteamento multimodal, qualidade de dados e arquitetura pragmática. Investigue no repositório `clevertondecker/europe-trip` se **um ou, no máximo, dois serviços de roteamento existentes conseguem resolver uma parcela substancial da coleta logística do catálogo**, com foco especial no Transitous.

Não presuma que o Transitous atende aos requisitos. Ainda não foram realizados testes efetivos de seus itinerários para o catálogo neste experimento. A hipótese precisa ser validada com consultas reais, respostas observadas e compatibilidade demonstrada com os contratos existentes, antes de qualquer investimento em integração.

O objetivo é continuar investigando todas as cidades-base e destinos, quando viável, sem escolher prematuramente quais bases merecem pesquisa. A finalidade continua sendo planejar a viagem, não construir uma plataforma de engenharia de dados ou um motor de roteamento próprio.

## 1. Contexto verificável

- PR #315 (DATA41A), HEAD de referência `d481350e07819f4b1c90fe36d9f09998504c92c7`. [CI 46678935022](https://github.com/clevertondecker/europe-trip/actions/runs/46678935022): 1.725 testes, 3 ignorados, zero falhas.
- Universo: 34 bases × 59 destinos = 2.006 pares dirigidos. Antes do DATA41A: 832 utilizáveis, 863 documentados; no HEAD: 836 utilizáveis (41,67%), 867 documentados. Há 1.170 pares não utilizáveis, incluindo situações distintas (ausência, disputa, insuficiência etc.); não presumir que todos sejam lacunas de roteamento ou elegíveis a novas admissões. Cesta de 11 prioritários: 245/374 utilizáveis, 254/374 documentados.
- [Coleta 46665255556](https://github.com/clevertondecker/europe-trip/actions/runs/46665255556): seis redes, duas datas (02 e 05/12/2026), 93 amostras GTFS e 33 pares distintos. Quatro novas admissões: uma confirmação exata de serviço GTFS (Baden-Baden–Lyon), dois mínimos históricos corroborados (Saarbrücken–Baden-Baden e –Offenburg) e uma tabela rodoviária oficial complementar (Esch–Trier). Restam 30 candidatos distintos da coleta inicial (11 Baden-Baden, 10 Saarbrücken, 9 Lörrach, zero Esch); quatro possuem candidatos diretos.
- Meta anterior de 30/59 utilizáveis em cada uma das quatro bases: Lörrach 10, Baden-Baden 12, Esch-sur-Alzette 14, Saarbrücken 15; faltam 69 pares. Não alterar essa meta silenciosamente. O piloto, porém, deve investigar potencial para todo o catálogo, e não somente esses quatro casos.
- Viagem: casal trabalhando remotamente durante a semana, passeios de fim de semana, possibilidade de pernoite uma ou duas vezes por mês. Paris é obrigatório, mas não precisa ficar a menos de três horas. Não inventar preferências nem declarar inviabilidade com base apenas na duração.
- As 36 revalidações documentais pendentes do DATA40C são investigação separada; não contar como novos pares ou presumir encerramento.

## 2. Hipóteses a testar

H1 — Transitous sozinho retorna itinerários completos, reproduzíveis e suficientemente detalhados para gerar evidências qualificáveis em grande parte do catálogo com baixo esforço adicional.

H2 — Transitous resolve parte relevante, mas um único serviço complementar, com cobertura geográfica/modal ou proveniência de dados efetivamente distinta, resolve lacunas importantes com custo justificável.

H3 — Os roteadores existentes aceleram apenas a descoberta de candidatos; a confirmação adicional por operadores continua sendo o gargalo. Nesse caso, avaliar uso pontual para pesquisa, sem integração permanente, comparado às fontes documentais de alto rendimento.

H0 — A cobertura, a qualidade, o acesso permitido ou os contratos atuais não permitem ganho material. Não investir em integração; recomendar a melhor alternativa demonstrável.

Não confundir resultado de roteamento com evidência admissível. Um itinerário plausível, uma API que retorna HTTP 200 ou um projeto open source não demonstram por si só a viabilidade da coleta em escala.

## 3. Inspeção do projeto e dos contratos antes dos testes

Inspecione o HEAD de referência do #315 e as propostas anteriores do #316 (commit inicial `45db0f9a2ae3e314f076b1eeee28498d94a34985`, source-driven `814e4c9c7774cfb72300227b9c3f4e1160dade1a`).

Use principalmente:
- `docs/audits/DATA37_BATCH_RESEARCH.md`, `DATA39A_DOCUMENTARY_RECOVERY.md`, `DATA39B_LAST_MILE_RESEARCH.md`, `DATA40A_CATALOG_COVERAGE.md`, `DATA40B_REGIONAL_RESEARCH.md`, `DATA40C_REVIEW.md`, `DATA41A_RESEARCH.md` e seus manifestos.
- `docs/audits/data41a_candidates_2026_12.json`, `tools/data41a_research.py`, `tools/data41a_review.py`, `tools/data40c_replay_sources.py`, `tools/data40c_low_coverage_scan.py`, `tools/data37_gtfs_candidates.py`, `tools/data37_crossfeed_candidates.py`.
- `tools/audit_data40a_catalog.py`, `rec06_base_research_model.py`, `base_recommendation_model.py`, `tools/audit_rec11_evidence.py` e testes DATA37/39/40/41 e REC06/10/11.

Determine quais tipos de evidência podem ser produzidos por um serviço de roteamento, quais exigem confirmações adicionais e quais não são representáveis sem alterar o contrato. Mapeie campos obrigatórios, semântica, proveniência, crosscheck, data/calendário, cobertura do percurso e diferenças entre mínimo publicado e duração de uma opção concreta. Identifique testes reutilizáveis e lacunas reais, sem criar outra infraestrutura.

## 4. Transitous primeiro — investigação real, não inventário de APIs

Pontos de partida: https://transitous.org/ e repositório https://github.com/public-transport/transitous. Consulte a documentação oficial e o estado atual do serviço para identificar endpoints e versões realmente suportados. Não pressupor URL, formato, parâmetros, cobertura, gratuidade, disponibilidade ou limites.

Verifique:
- Operadores, feeds, países e modos cobertos (França, Alemanha, Luxemburgo, Suíça, Bélgica, Países Baixos e demais regiões presentes no catálogo), atualidade e horizonte de planejamento.
- Acesso permitido para o piloto e para eventual coleta em escala; condições de uso, licença/atribuição, limites de requisições, autenticação, estabilidade, cache e retenção das respostas. Não interpretar endpoint público como autorização ilimitada de uso.
- Identificação de estações/paradas e resolução de coordenadas, suporte a data/hora/fuso, caminhadas, ônibus, trens, conexões internacionais, transferências e destinos de última milha.
- Campos retornados por itinerário/trecho: operador, identificador do serviço, estações, horários, duração, modo, conexão, calendário/proveniência, identificação/versão do feed quando disponível. Não presumir que todos existam na resposta.
- Possibilidade de reproduzir e auditar um resultado: guardar parâmetros, instante da consulta, versão, payload pertinente e hash/artefato quando permitido, ressalvas e fonte original.
- Se dados do roteador e de fontes complementares compartilham o mesmo feed, não atribuir independência; identificar corretamente a relação e o tipo de concordância segundo REC06.

Avalie somente o serviço complementar mais promissor se as falhas observadas do Transitous justificarem. Possíveis pistas a verificar, não integrações propostas: serviços regionais/nacionais existentes (por exemplo, OJP suíço, se acessível e adequado), APIs de operadores ou agregadores com proveniência e itinerários completos. Diferencie cobertura complementar real de mera redistribuição dos mesmos dados. Não instalar nem hospedar OpenTripPlanner, MOTIS ou outros motores próprios neste piloto. Não sugerir integrar várias APIs por precaução.

## 5. Piloto mínimo: consultas reais com pares do catálogo

**Preferir zero código permanente, zero dependências, consultas manuais ou execução descartável com ferramentas já disponíveis.** Não criar scripts, arquivos, workflows ou modificar o repositório nesta revisão. Não pesquisar 2.006 pares de uma vez.

1. Fixar o universo de lacunas no HEAD e selecionar antes das consultas uma amostra estratificada de aproximadamente 20–30 pares (ajustável ao acesso/limite real). Separar controles positivos já documentados, lacunas efetivas, pares disputados/inconclusivos e casos difíceis. Distribuir entre as quatro bases de baixa cobertura e outras bases do catálogo; incluir destinos prioritários e não prioritários, dentro e fora do raio típico de bate-volta. Não selecionar apenas trajetos fáceis ou pares próximos da fronteira.
2. Incluir, quando constarem como pertinentes no catálogo real: Baden-Baden–Lyon (controle), Esch–Trier (controle rodoviário), Baden-Baden–Mulhouse, Baden-Baden–Colônia, Baden-Baden–Kehl, Saarbrücken–Stuttgart (diretos pendentes), Lörrach–Interlaken ou outro suíço com conexão, Esch–Basel/Metz e casos envolvendo Bélgica/Países Baixos; últimos quilômetros como Riquewihr, Haut-Koenigsbourg, Vianden ou Oeschinensee. Confirmar status, IDs e pertinência antes de incluir. Esses nomes são sugestões para estratificação, não pares faltantes pré-validados nem resultados. Registrar pares que não possam ser consultados ou não pertençam ao catálogo e motivo.
3. Escolher datas concretas dentro do horizonte publicado pelo serviço no momento da execução, um dia útil e um sábado quando permitido; usar janelas de partida equivalentes e documentar fuso/data. Não repetir cegamente 02/05 de dezembro se estiverem no passado ou fora do horizonte. Consultas fora do horizonte não medem ausência de serviço. A viagem é em 2027, mas o piloto mede evidência observável hoje, não garante operação futura.
4. Consultar o Transitous de fato para a amostra, respeitando os limites do serviço (concorrência e volume conservadores, timeouts, tentativas limitadas e cache). Para cada par, preservar alternativas relevantes e a sequência inteira de trechos; validar acesso aos pontos exatos e não substituir destino final por estação distante. Não contornar bloqueios, autenticação ou CAPTCHA; se não houver acesso, reportar o bloqueio como tal.
5. Comparar a amostra de controle com evidências independentes/operador já existentes, observando equivalência de datas, horários, estações e tipo de duração. Para lacunas, verificar quais campos atendem efetivamente aos contratos e se há necessidade de nova consulta documental. Para serviços datados, exigir a confirmação que o contrato já requer. Não atribuir a qualquer roteador uma classificação de fonte oficial sem comprovação.
6. Testar um segundo serviço apenas nos estratos ou lacunas que o Transitous não resolveu, se a documentação demonstrar que vale a pena. Medir o ganho marginal de pares elegíveis distintos, esforço e complexidade; não duplicar consultas de toda a amostra para montar uma matriz de APIs.
7. Se houver acesso e tempo, executar uma pequena reprodução de alguns resultados para verificar estabilidade e proveniência. Não fazer carga de teste no serviço público. Estimar escala a partir das limitações reais, sem extrapolar cegamente a taxa de um estrato ao catálogo inteiro.

O piloto deve retornar uma tabela por par: IDs da base/destino, estado anterior no catálogo, serviço consultado, parâmetros/data/fuso, resultado ou erro, estações/paradas e itinerário completo, duração e tipo de evidência, operador/identificador de serviço/proveniência disponíveis, confirmação exigida e obtida, status segundo o contrato e justificativa. Classifique separadamente: controle, novo potencialmente elegível com evidência suficiente, candidato com confirmação pendente, destino incompleto, conflito, ausência de resultado, acesso indisponível. Não confundir essas categorias. Sem modificação do catálogo, elegibilidade é uma proposta a verificar no processo de admissão, não ganho confirmado.

Se o ambiente impedir chamadas reais, informar a limitação com precisão, mostrar o que foi possível verificar e fornecer o menor roteiro de teste reproduzível para execução autorizada. **Não inventar respostas da API, logs, datas, rotas ou taxa de sucesso. Uma investigação sem consultas efetivas não valida H1/H2.**

## 6. Viabilidade de escala e decisão de investimento

Usar uma amostra representativa para avaliar, com incerteza explícita:
- Taxa de itinerários encontrados / pares consultados, separando controles e lacunas, por estrato.
- Taxa de itinerários completos, taxa de propostas elegíveis sob REC06/REC10/REC11 / lacunas amostradas, e fração que ainda exige confirmação manual; respostas HTTP bem-sucedidas não contam como evidência.
- Pares novos potencialmente utilizáveis por hora de esforço humano, consultas e confirmações adicionais por par; medir tempo ativo e tempo de máquina separadamente. Se não houver baseline histórica comparável, declarar isso e propor comparação prospectiva pequena com mesma dificuldade.
- Ganho marginal do segundo serviço, descontando duplicatas e mesmas fontes subjacentes.
- Projeção prudente do número de consultas, custo, manutenção e tempo humano para pesquisar todo o catálogo (2.006 pares), as 1.170 situações não utilizáveis e a cesta prioritária, respeitando limites, janelas e modalidades. Separar lacunas elegíveis de situações já disputadas ou que exigem outra evidência. Declarar premissas e intervalos/cenários; não afirmar cobertura global a partir de uma amostra pequena enviesada.
- Impacto no planejamento, possibilidade de pesquisar todas as bases sem seleção prematura, limitações de última milha e cobertura geográfica desigual. Não criar novo ranking.

Compare com pesquisa individual, reaproveitamento dos 30 candidatos, coleta documental por corredor e abordagem híbrida. Uma API que apenas gera candidatos em massa pode não melhorar a admissão, pois esse problema já foi observado no DATA41A.

Orçamento inicial proposto para um experimento autorizado: até 120 minutos de esforço humano ativo, não promessa de duração da IA nem autorização de trabalho assíncrono. Sugerir divisão entre documentação, seleção da amostra, execução real e avaliação. Limitar o volume de consultas conforme política documentada; se não for possível determinar permissão/limites, restringir a demonstração a uso normal permitido e não propor operação em massa até esclarecimento.

Defina critérios go/no-go **antes da execução**; como ponto de partida para crítica (não metas já comprovadas):
- Sinal de valor: itinerários completos para uma maioria das lacunas testadas e proporção material de propostas efetivamente qualificáveis, em mais de um estrato, com menor esforço humano que o processo atual. Proponha limiares numéricos justificados e denominadores; não use apenas taxa de resposta.
- Se a maioria exigir a mesma pesquisa individual complementar, o gargalo permanece; não recomendar integração só por descoberta de candidatos.
- Se o segundo serviço não acrescentar ganho marginal material, escolher somente um.
- Se faltarem proveniência, permissão de escala ou cobertura suficiente, recomendar uso pontual, fonte alternativa ou não integrar. Se não for possível testar, parecer inconclusivo, não aprovação.
- Um resultado negativo é válido. Não relaxar regras para atingir metas; não ampliar o escopo automaticamente.

## 7. Restrições de qualidade inegociáveis

Preservar REC06/REC10/REC11. Distinguir duração de opção/serviço, mínimo publicado de rota/dia, referência histórica e evidência de trajeto integral. Um resultado de planejamento não prova mínimo global, frequência, operação real, preço, retorno, garantia de conexão ou validade em setembro de 2027. Não somar mínimos de trechos, inferir equivalência de estações pelo nome, inverter pares sem evidência ou transformar última milha em chegada à estação mais próxima. Ausência de resposta não é ausência de serviço.

Não criar motores, bancos, microsserviços, frameworks, abstrações, coletores permanentes ou integração preventiva. Não modificar UI, orçamento, recomendação, regras, dados, workflows ou snapshots. Não propor alteração dos contratos para permitir uma API. Se alguma mudança semântica for considerada necessária, explicá-la como decisão separada com riscos, sem executá-la.

Qualquer futura admissão depende de review, preservação de históricos, delta exato de pares, projeção real e CI integral. O ganho confirmado continua zero nesta investigação sem alteração do catálogo.

## 8. Entrega da segunda opinião

Apresente:
1. Diagnóstico fundamentado no código, manifestos e logs; explique o gargalo real.
2. Documentação e condições de uso verificadas do Transitous e, somente se justificado, de um serviço complementar. Cite URLs específicas, datas e limitações.
3. Amostra estratificada, controles, consultas reais executadas, respostas observadas e tabela de evidências; se não executadas, declare explicitamente por quê.
4. Compatibilidade campo a campo com os contratos atuais e quantidade de lacunas com propostas elegíveis, não apenas itinerários encontrados.
5. Estimativa fundamentada de viabilidade para todo o catálogo, custo, esforço, restrições, limitações e incerteza. Compare com as estratégias anteriores.
6. Parecer explícito: **usar Transitous sozinho, usar Transitous mais um serviço complementar, usar somente como ferramenta pontual de pesquisa, escolher outra abordagem ou não investir/inconclusivo**. Não escolher mais de dois serviços para eventual integração. Diga qual evidência mudaria a conclusão.
7. Menor próximo passo concreto e critério de parada. Só recomendar código permanente se os resultados reais demonstrarem redução do gargalo de admissão; caso contrário, nenhuma implementação.

Não implemente, não altere arquivos, dados ou PRs e não faça merge. O usuário decidirá após comparar a segunda opinião.
