# DATA46B — Auditoria de viés de cobertura das cidades-base

## Objetivo

Mulhouse, Colmar, Freiburg e Belfort são preferências de pesquisa anteriores, não finalistas demonstradas. Uma candidata com menos evidência não deve perder por isso. Auditar o catálogo inteiro (34 cidades na baseline DATA46A), preservando a cesta histórica de 11 destinos e a política REC02/REC07/REC10. A cobertura DATA46A é 301/374; nenhum ganho deve ser atribuído a esta auditoria.

## Execução

```bash
python -m tools.audit_data40a_catalog --candidate-audit --audit-must-visit paris --prefer-base mulhouse --prefer-base colmar --prefer-base freiburg --prefer-base belfort
```

Paris é imperdível nesta análise explícita. Os demais destinos da cesta recebem o peso padrão de interessado; não é leitura da wishlist ativa nem alteração do plano. Sem parâmetros de preferência, todas as cidades continuam avaliadas da mesma forma. O relatório DATA40A mantém o formato e o escopo padrão; DATA46B gera separadamente `data46b-candidate-audit.json`. É possível combinar com `--research-opportunities` (DATA45B).

## Critérios

- REC10 permanece a classificação oficial de investigação logística. O sinal editorial DATA46B não cria ranking nem recomenda a cidade para hospedagem.
- Comparações de REC02/REC07 são exibidas por par, com IDs comuns, omitidos, imperdíveis omitidos e diferença de mínimos no mesmo subconjunto. Uma vitória em poucos trajetos não é evidência de superioridade geral.
- Contar destinos próximos e longos já avaliados. Com M lacunas, o limite superior de próximos é próximos conhecidos + M; o limite inferior de longos é longos conhecidos. Esses limites são aritmética de contagem, não horários imputados. Uma maioria conhecida de trajetos longos pode evidenciar desvantagem logística mesmo se todas as lacunas forem curtas. Não exclui a cidade nem prova desvantagem econômica.
- Sinais editoriais: logística competitiva (REC10 recommended); potencialmente competitiva (REC10 promising ou lacunas capazes de mudar a proximidade com sinal favorável conhecido); desvantagem logística documentada (maioria longa em todo o escopo); indeterminada (evidência insuficiente/mista). Cidades sem nenhum dado permanecem indeterminadas e podem entrar no grupo de lacunas capazes de mudar a qualificação.
- Preferências anteriores são apenas metadados. Não mudam qualificação, limites, comparações ou grupos de pesquisa. Nenhuma cidade é excluída.
- REC08 é chamado por cidade com a mesma cesta, período e fontes carregadas uma vez. Registrar componentes ausentes, referências de moradia, observações da janela e coworking. Não comparar subtotais diferentes, somar estimativas nem inventar aluguel, tarifas, internet ou custos. REC09 continua sendo a comparação aprofundada de duas a cinco candidatas escolhidas; não reimplementar sua lógica nem extrapolar para 34 cidades.
- O corredor e país vêm do perfil existente; não são provas de conexão internacional, infraestrutura de internet ou facilidade de retorno.

## Entrega para DATA46C

O relatório lista todas as lacunas por candidata e grupos não ordenados: lacunas capazes de mudar a qualificação, imperdíveis pendentes, outras lacunas, custo/estadia pendentes. Inclui alternativas com sinal logístico positivo fora das preferências anteriores. O grupo de pesquisa não exclui casos indeterminados; todas as cidades continuam disponíveis para investigação. Examinar os motivos, pares comparáveis e custo/estadia antes de escolher as próximas pesquisas. Não confundir cobertura com vantagem.

## Validação e limites

Testes sintéticos de viés (candidata pouco pesquisada, candidata sem dados, desvantagem robusta, comparabilidade condicional), invariância a preferências, validação de escopo, saída CLI e integração com catálogo real/REC06/REC08. A CI deverá publicar DATA46B_SUMMARY e DATA46B_BASE para uma revisão de resultados.

Não há alteração de dados de transporte, contratos, dependências, UI, orçamento ou plano oficial. Não se conclui que não existe candidata melhor: lacunas, retorno, frequência, hospedagem equivalente e trabalho remoto ainda precisam de pesquisa, e cidades fora do catálogo/escopo histórico não são cobertas.
