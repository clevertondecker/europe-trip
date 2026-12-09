# UX137E — Lua de mel na Itália

## Fase 5 — objetivo e problema do usuário
Configurar e editar proposta de 10–15 dias e compreender impactos em hospedagem, experiências, temporada e orçamento antes da adoção.
## Escopo, dependências e não objetivos
PR #419; E01–E06. Gate anterior aprovado: predecessores necessários integrados ou dispensados com evidência e aprovação; eventual reordenação autorizada. Base temporária QA02B enquanto não integrado; sincronizar/retarget main antes de executar. Arquivos de partida: italy_honeymoon_ui.py, italy_timeline_ui.py, modelo de projeção/adoção existente, FIN06C3 e italy_budget_ui.py. Não ampliar escopo, alterar regra de negócio ou abrir PR extra; outras fases têm seus próprios gates.
## Gate de necessidade e protocolo comum
Ler [QA02B — roadmap, gates, QA e protocolo](../qa/QA02B_VISUAL_AUDIT.md). Não iniciar implementação sem revalidar IDs, confirmar causa/sobreposição, apresentar escopo residual e obter aprovação. Implementar, reduzir, converter em regressão ou dispensar; respeitar gate anterior e autorização de merge/avanço. Usar registro do módulo em `docs/qa/implementation/UX137E.md` para resultados/evidências, não duplicar auditoria. Critérios abaixo são para problemas residuais ou regressão; não obrigam redesign. Comparar jornada/interações/contexto antes/depois, não apenas scroll/altura.

## Subetapas de implementação (somente após gate de necessidade)
1. Revalidar E01–E06 e ITA03, FIN03B, FIN06C3; capturar 10 e 15 dias D/M, editor/revisão/adoção. Não criar calculadora italiana.
2. Fluxo existente: preferências → duração → distribuição das noites → geração → revisão/edição → impacto no restante → confirmação. Aproximar duração/estilo/gerar. Distinguir roteiro oficial, proposta em edição e alterações não confirmadas.
3. Mostrar impacto imediato de duração: dias europeus, noites e duração total com projeções existentes, inclusive quando total se mantém ou muda conforme contrato; não presumir redistribuição. Preservar rascunhos por estilo.
4. Timeline distingue chegada, transferência, visita, livre e saída; edição contextual, notas, atrações, hospedagens e experiências; não preencher livres automaticamente. Custos/pendências e transição com ITA03/FIN03B/FIN06C3, sem dupla contagem.
5. Testar alterar duração/hospedagem/experiências, cancelar/adotar, impacto no restante e paridade timeline/projeção.

## Critérios específicos e rastreabilidade
| ID (achado no QA02B) | Comportamento esperado / critério de aceite | Teste/regressão |
|---|---|---|
| E01 | Duração/estilo e gerar próximos do início; em D 900px controles essenciais e gerar visíveis quando couber; rascunho preservado ao trocar estilo. | D/M italy-route/generated/fifteen; trocar estilo e duração. |
| E02 | Oficial vs rascunho explícito; 10/15 dias, 9/14 noites, dias livres, dias europeus, duração total e impacto na temporada/instalação obtidos da projeção; nenhum preenchimento compulsório. | D/M 10/15, oráculo de timeline ordenada e comparação do plano antes/depois. |
| E03 | Dias chegada/visita/transfer/livre/saída distinguíveis, edição contextual acessível e notas/experiências intactas; mídia não domina lista operacional. | D/M/U generated, fifteen e editor; editar dia e retornar. |
| E04 | Noites, acesso, logística e condições comparáveis com lacunas/fontes; sem preço não confirmado. | D/M housing; verificar opções e fontes. |
| E05 | Conhecido/estimado/parcial/pendente, casal e transição explícitos; timeline e projeção financeira usam mesma fonte, sem dupla contagem. | D/M costs/generated/fifteen; paridade FIN06C3 e projeção, valores ausentes. |
| E06 | Revisar proposta contextual; cancelar mantém plano/rascunho; adoção só após confirmação e preserva visitas oficiais conforme contrato. | D/M revisão e adoção; snapshots plano e projeção, cancelar/confirmar. |
## Condição de encerramento — Gate Fase 5
Usuário configura, revisa, cancela ou adota compreendendo duração, noites, experiências, temporada e impactos financeiros; cenários 10/15 em desktop/mobile com paridade de projeção e confirmação explícita.
Registrar resultados/evidências por ID, testes, justificativa dos não implementados, riscos e decisão de gate conforme QA02B. Escopo reduzido/dispensado exige aprovação explícita; não avançar nem mergear automaticamente.

## Complemento aprovado — evolução visual perceptível (desktop e ultrawide)
O usuário autorizou o ciclo implementação → review rigoroso → correção → validação → merge, sem exigir aprovação individual de cada PR do roadmap. Essa autorização não dispensa gates técnicos, evidência antes/depois nem confirmação explícita do usuário dentro do aplicativo para alterar o roteiro oficial. Não iniciar produção de E antes de D integrado e da sincronização com a main.

A inspeção preliminar do candidato D 2eb2854 (QA global 48379560029, artefatos Planejar desktop 16320629228, ultrawide 16324130037, mobile 16323503006) mostra que a composição italiana ainda parece uma sucessão de formulários: cabeçalhos e navegação secundária ocupam a abertura; duração e geração estão em tiles distintos; timeline e confirmação ficam muito abaixo. Não usar apenas redução de scroll como objetivo nem trocar cores por estética superficial. Revalidar na main integrada.

- E01/E02: propor um cabeçalho de decisão visual compacto com estado oficial/rascunho, duração e distribuição de noites claramente distinguíveis; organizar preferências essenciais e geração na mesma região visual no desktop, com ordem equivalente no mobile. Mostrar impacto da escolha no restante da viagem usando a projeção atual; não criar um cálculo alternativo. Manter ajustes avançados acessíveis, sem esconder alertas ou confirmação.
- E03: tornar o roteiro uma timeline visual por hospedagem/trecho, com marcadores consistentes para chegada, visita, transfer, dia livre e saída. Valorizar datas/dias, destinos e experiências; preservar o editor contextual, notas e dias livres. Fotos existentes/licenciadas como contexto do trecho, não galeria repetida por dia; fallback correto sem rede.
- E04/E05: aproximar resumo de hospedagens e custos da decisão; mostrar lacunas e estados dos valores do modelo vigente, com fontes; não duplicar orçamento nem deslocar confirmação para uma área que sugira reserva.
- E06: ação de revisar claramente identificada e fácil de localizar; adoção continua exclusivamente pelo fluxo de confirmação existente. Preservar rascunhos ao alternar estilo e duração, e manter cancelar sem mutação oficial.

Aceite visual: apresentar capturas comparáveis antes/depois em D/M/U da mesma fixture (10/15 dias); avaliar o que o usuário entende na primeira tela, relação entre ação e resultado, agrupamento, ritmo visual e aproveitamento da largura. No desktop e ultrawide, demonstrar diferença de composição e não apenas padding; evitar linhas de texto/controles esticados sem limite. Testes de geração, edição, cancelamento/adoção, ordem dos dias, persistência de rascunho e paridade continuam obrigatórios. Review deve distinguir fatos observados de melhorias subjetivas e verificar que alterações de testes não removem contratos. Merge somente com HEAD atualizado, validação integral, review dos resíduos e evidências suficientes. Não alegar certificação de persistência privada real nem de jornada integrada se não executadas.
