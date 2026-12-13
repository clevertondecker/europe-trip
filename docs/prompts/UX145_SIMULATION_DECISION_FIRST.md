# UX145 — Reorganizar Simulações para consulta de preços e decisões

## Contexto e objetivo

As capturas de uso real mostram que Simulações concentra consulta de preços, pesquisa de hospedagem, edição de hipóteses, comparação de alternativas, prioridades, referências históricas e auditoria em uma página extensa. A quantidade de textos, tabelas e expanders dificulta a tarefa principal: entender quanto custa cada etapa da viagem e experimentar mudanças.

A UX145 deve reorganizar a experiência em torno de três perguntas: **quanto custa, o que ainda falta e o que muda se eu personalizar?** Não criar funcionalidades financeiras novas.

Este PR complementa a UX144 (#467), que trata da apresentação compacta das categorias de despesas. A UX145 trata da arquitetura da experiência da aba inteira. Proposta aberta sobre a main atual, sem dependência de branch empilhada; integrar a UX144 primeiro e atualizar/revisar esta branch antes da implementação para evitar duplicação e conflitos.

## 1. Auditoria inicial

Mapear em `app.py` o fluxo de Simulações, especialmente Editar alternativa, slots das etapas, Moradia e condições, Hipóteses desta alternativa, comparação, referência histórica e conciliação. Auditar os componentes existentes:
- `financial_comparison_ui.py`: resumo comparativo, prioridades, diferenças, pendências e distribuição por etapa.
- `housing_finance_ui.py`: pesquisa, seleção, condições, cobrança, complementos, conciliação e preparação de moradia.
- `financial_quotes_ui.py`: pesquisa de preços, referências e encaminhamento para Simulações.
- `route_budget_ui.py`: composição, passeios, pendências, evidências e faixas adicionais.
- `financial_quote_handoff.py`, `financial_review_handoff.py`, `financial_adoption_model.py` e editores existentes: contratos de navegação, rascunhos, confirmação e adoção.

Inventariar cada bloco como decisório, edição, pesquisa ou auditoria; identificar repetições e o consumidor real antes de remover uma apresentação redundante. Documentar a localização anterior e a nova localização das informações essenciais. Não remover funcionalidade apenas por ser antiga.

## 2. Experiência-alvo de Simulações

Manter uma única aba existente, sem criar páginas ou outro simulador. Organizar na seguinte ordem:
1. Resumo da viagem: valor considerado, cobertura/pendências, margem/reserva separadas e acesso a “Quanto reservar para a viagem?”. Distinguir despesa, reserva e caução reembolsável; não somar duas vezes.
2. Etapas Itália, Temporada europeia e Geral: contexto de duração, cidade-base e período; subtotal e categorias da etapa com apresentação compacta da UX144. Mostrar roteiro salvo por padrão; quando a alternativa estiver em edição, mostrar o contexto e a diferença somente se comparável. Não repetir resumos iguais sem necessidade; não tratar ausência de diferença quantificada como equivalência.
3. Personalizar esta etapa: controles existentes, organizados por assunto e recolhidos por padrão quando não houver encaminhamento ativo ou revisão necessária. Exibir somente controles relevantes ao modo e etapa; não esconder silenciosamente campos necessários à confirmação.
4. Pendências prioritárias: lista curta de ações com categoria, estado e valor considerado quando existente. Reutilizar o produtor de prioridades; encaminhar para o editor ou Cotações já existente. Manter pendências não quantificadas visíveis.
5. Detalhes financeiros: um ponto de acesso discreto para informações de auditoria da comparação global, com subdivisões internas apenas quando úteis. Evitar a sequência de expanders equivalentes no fim da página.

Não introduzir um novo modo de cálculo. Preservar a possibilidade de consultar o roteiro salvo sem editar; manter a distinção entre edição de alternativa, confirmação e adoção explícita. Se houver alternativa ativa, não mudar o modo automaticamente ao navegar entre etapas.

## 3. Simplificar moradia da temporada europeia

### Consulta rápida
Apresentar primeiro o contexto da estadia (cidade, datas, noites, duas pessoas), custo de moradia considerado e seu estado de cobertura. Disponibilizar “Comparar referências” e “Personalizar moradia” conforme os fluxos existentes. Se houver imóvel encaminhado de Cotações, mostrar a referência em revisão e deixar claro que a adoção anterior permanece válida somente enquanto seu escopo for compatível.

### Comparar referências
- Reusar as evidências e projeções já disponíveis; priorizar referências com preço útil para planejamento e manter imóveis sem preço acessíveis separadamente.
- Uma apresentação compacta por imóvel, agrupando observações da mesma identidade somente quando comprovada pelo produtor; manter períodos, fontes e valores distintos acessíveis. Não contar observações repetidas como imóveis independentes.
- Destacar valor em BRL quando o relatório oferecer conversão válida, unidade de cobrança (mês/noite/estadia), período e qualidade/limitação da evidência. Não colocar mensalidade preliminar, subtotal sazonal e hipótese parcial de estadia como se fossem preços finais equivalentes.
- Faixas apenas quando houver amostras comparáveis; amostra única não constitui faixa de mercado. Mostrar o valor de referência e a limitação. Não inventar mínimo/máximo nem extrapolar mensalidades na camada visual.
- Mover tabelas técnicas, IDs de imóvel, cobertura documental, tarifas sazonais detalhadas e condições para detalhes sob demanda. Preservar consultas assistidas, cotações privadas e comparação com outras cidades; não expor identificadores de tarefas como UX38 na interface pública.

### Preparar uma hipótese
Depois de selecionar uma referência, organizar o editor existente em: preço e forma de cobrança; contas/taxas/serviços pendentes; caução separada; conciliação; revisão do impacto; confirmação. Manter os controles avançados recolhidos quando possível, mas nunca ocultar pendências essenciais ou atribuir zero a despesas desconhecidas. Mostrar claramente qual parcela está sendo substituída e o que permanece desconhecido. Uma diferença entre subtotais parciais não é economia confirmada.

Não eliminar o aluguel manual, os ajustes ou a possibilidade de manter/restaurar a estimativa automática quando suportados. Não introduzir novo contrato de adoção nem aplicar uma referência ao orçamento apenas por consultá-la.

## 4. Eliminar duplicações de interface

- Composição detalhada: priorizar a categoria correspondente, reutilizando UX144; a memória global permanece acessível na auditoria sem repetir a visão decisória.
- Hipóteses da alternativa: apresentar contexto junto às respectivas categorias; evitar bloco repetitivo de estados.
- Passeios: concentrar valores conhecidos, pendências, referências e faixa adicional na categoria, preservando escopo e controles existentes.
- Comparação atual × alternativa: compactar resumo, diferenças e condições; mostrar aviso de não comparabilidade quando necessário.
- Referências históricas, memória de cálculo, conciliação, escopo, câmbio e fontes: reunir em auditoria recolhida. Não eliminar dados originais nem apagar distinções entre fontes.
- Reutilizar Cotações como local principal de investigação de preços; Simulações deve permitir consultar e selecionar referências necessárias à hipótese sem duplicar toda a experiência de pesquisa. Preservar encaminhamentos e retorno à origem.

## 5. Estratégia técnica

Implementar em etapas no mesmo PR: inventário e mapa de fluxo; hierarquia e composição da página; simplificação da moradia; consolidação dos detalhes; QA e review. Preferir mudanças localizadas nos módulos existentes, reutilizar slots, componentes e contratos da UX140–144. Separar montagem da apresentação de cálculo apenas se necessário para renderizar o resumo antes dos editores, sem executar widgets duas vezes ou criar um segundo produtor financeiro.

Preservar chaves de sessão, ordem e ciclo de vida dos widgets quando relevantes, recuperação de rascunhos, fingerprints, revogação de confirmações incompatíveis, atribuição de despesas, handoffs, confirmação e persistência. Não usar a visibilidade de um expander como condição para descartar estado ou executar cálculos essenciais. Verificar comportamento em reruns Streamlit, navegação entre etapas, seleção e retorno de Cotações. Sem manipulação artificial do DOM.

## 6. Validação e critérios de aceite

- [ ] Na consulta inicial, totais por etapa, categorias e pendências aparecem antes dos formulários e da auditoria. Usuário consegue consultar preços sem iniciar edição.
- [ ] Em desktop, mobile e ultrawide, layout compacto, sem overflow e com ações próximas dos dados. Capturas antes/depois com mesmas fixtures e estados; medir redução de texto e blocos inicialmente visíveis e registrar o resultado, sem meta arbitrária que sacrifique informação.
- [ ] Moradia: referências com/sem preço, observações repetidas, amostra única, bases de cobrança distintas, cobrança proporcional/mês inteiro, taxas, caução e hipóteses parciais corretamente distinguidas.
- [ ] Testar consulta, edição e cancelamento/retorno conforme mecanismos existentes; handoff Cotações → Simulações → retorno, mudanças de cidade/duração, preservação de rascunhos e adoções, revogação de confirmação e aplicação explícita. Consulta não altera orçamento.
- [ ] Todas as informações fundamentais continuam acessíveis; mapa de equivalência dos blocos antigos e novos registrado. Nenhuma comparação enganosa ou dupla contabilização.
- [ ] Preservar testes UX139–144, inclusive capturas da distribuição e comparação de hospedagem; acrescentar apenas cenários representativos da reorganização. Executar CI completa e inspecionar capturas reais nas três resoluções.
- [ ] Comparar os 18 replays FIN07A/FIN08/FIN09C/FIN09D/FIN10 entre a main atualizada de referência e HEAD final, com resultados completos idênticos para entradas equivalentes.
- [ ] Review formal, correção dos achados e registro de limitações antes de autorização de merge.

## Fora do escopo

Alterações de preços, fontes de mercado, critérios de elegibilidade, regras de cálculo, ledger, reservas, margens, câmbio, persistência e novos catálogos/páginas. Não implementar novamente a compactação de categorias da UX144. Se a auditoria revelar defeito financeiro independente, registrar separadamente, não mascarar com a interface.

## Estado

Proposta para revisão. Base inicial f4bde87 (UX143). UX144 #467 deve ser integrada antes da implementação. Nenhum código de produção alterado. Manter draft; não realizar merge automático.

## Revisão integrada UX144/145 — requisitos aprovados
- Auditar jornada e classificar decisão, pesquisa, edição, confirmação e auditoria; mapear consumidor e nova localização de cada bloco. Não remover por antiguidade.
- Resumo → etapa → despesas → personalizar → pendências acionáveis → auditoria. Consulta sem editar; manter resultados acessíveis na edição. Reutilizar modo, produtor de prioridades e consentimento existentes. Distinguir pendência de pesquisa de confirmação; não esconder desconhecidos.
- Preservar ordem de execução dos widgets/produtores, slots e placeholders UX140. Expander fechado não impede execução; não prometer ganho de performance apenas recolhendo. Não desmontar widgets ou executar duas vezes; preservar chaves, rascunhos, fingerprints, handoffs, revogações, atribuições e adoções.
- Moradia: reutilizar FIN08/FIN11 e contratos estabilizados FIN12A quando aplicável; mostrar identidade comprovada, preço/unidade/moeda, janela observada, compatibilidade, cobertura e condições. Separar mensalidade preliminar, estimativa parcial, hipótese aplicável, cotação integral, sem preço e incompatível. Não extrapolar nem fabricar faixa. Pesquisa não aplica hipótese; usar confirmação existente; adoção anterior só permanece se escopo válido. Corrige a formulação anterior de preservação incondicional.
- Cotações é pesquisa principal; Simulações consulta/seleção e preparação. Preservar ida e volta. Não criar memória paralela, motor de comparação ou impacto antes/depois FIN12B.
- Dependências: UX144 primeiro; FIN12A antes das partes dependentes de memória/equivalência/cotações. UX134 #287 continua backlog; não criar múltiplos planos. Defeitos de domínio registrados no PR responsável. Sem merge automático.
- Medir tarefas reais antes/depois: consulta por etapa, maior despesa, comparação de imóveis, pendências, personalização, confirmação, retorno. Registrar blocos, redundâncias, profundidade e interações, sem metas artificiais. CI, benchmark aplicável, replay e QA nas três resoluções, sem enfraquecer oráculos.
