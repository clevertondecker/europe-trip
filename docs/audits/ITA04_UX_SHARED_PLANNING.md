# ITA04-UX — Auditoria inicial

Base auditada: `e11423c9814676ad45661a68e4a250f090c24ad7`, confirmada como HEAD da main no início. ITA01 integrado; ITA02 (#374) e ITA03 (#375) abertos em draft. Este documento é incremental, não constitui aceite.

## Constatações e primeira entrega

- UX501 possui um contrato de apresentação de descoberta, busca por nome/atração/alias e galeria com mídia licenciada. A projeção europeia `build_exploration_discovery` também serve consumidores de recomendação e pesquisa; não ampliar indiscriminadamente.
- UX502 possui documento de interesses versionado com IDs/prioridades e revisão, independente do TripPlan. A validação recebe um inventário completo; `continuity_archive_model.make_archive` e `import_archive` usam a validação padrão.
- O catálogo italiano autoritativo (`italian_catalog`) contém 10 destinos e atividades editoriais. ITA02 amplia detalhes opcionais, categorias, referências e limitações; manter o ID existente e não inventar referências ausentes. A projeção `build_italy_discovery` permite testar a busca existente sem alterar o universo europeu.
- `itinerary_eligibility` distingue a etapa pela identidade do destino; `organizer_wishlist_candidates` já admite desejos elegíveis separadamente por etapa. O fluxo UX Planning já projeta lotes para Itália e França.
- `comparison_destinations_model` excluía visitas italianas do TripPlan, mas não da wishlist; sua entrada legada e o snapshot legado de `recommendation_scope_model` também exigiam proteção. A projeção filtrada valida a lista completa antes de selecionar interesses europeus; usa a etapa/identidade, não o país. O escopo conserva a revisão do documento e as regras de reconciliação existentes.
- UX132 usa `selected_destinations_for_comparison` para a opção de interesse, mas também enumera todo o inventário para opções de cobertura. Não expor a Itália ao universo de pesquisa ferroviária.
- `rec03a_suggestions_ui` utiliza `from_state`, `rec05_priority_research_ui` pode invocar o recomendador com a wishlist bruta, e `rec03b_handoffs` possui caminhos legado e projetado. A proteção do escopo e dos itens precisa ser verificada também em testes integrados.
- UX501 exibe fontes de atrações assumindo URL e categoria presentes e chama DATA8/village research; esses caminhos precisam de tratamento contextual antes da ativação italiana.
- UX501 resolve fotos sob demanda e possui fallback. Os títulos Wikimedia italianos devem ser desambiguados antes de habilitar consultas; não assumir que nomes portugueses resolvem os artigos corretos.

## Gates antes de habilitar a wishlist mista

1. Auditar os consumidores restantes do catálogo e da wishlist, incluindo universo integral das coberturas, mapas, pesquisa REC05/REC10/REC11/REC12 e recomendações; separar catálogo de descoberta global do inventário europeu de pesquisa sem duplicar dados.
2. Garantir catálogo global na validação padrão e em todos os caminhos de leitura/escrita privada; testar arquivo antigo e misto, inclusive falha de salvamento.
3. Exibir a etapa usando o seletor contextual compartilhado, manter a Europa padrão e isolar estados de filtros; usar catálogo global para ações e apenas subconjunto da etapa para apresentação.
4. Reutilizar galeria, mídia e editor de roteiro; permitir fonte/categoria ausente e não invocar o motor francês em cards italianos.
5. Validar integração com ITA02/ITA03 após integração à main; revisar propostas e seleção individual, datas e orçamento. Sem merge antes de revisão e CI no HEAD final.

## Validação

Foram adicionados testes unitários de projeção, escopo, alias, round-trip de lista mista usando inventário explícito e descoberta italiana. Ainda não comprovam persistência privada ponta a ponta, ranking/custos/cobertura das 34 bases, AppTest ou screenshots. A galeria italiana ainda não está ativada. Nenhum dado privado real foi modificado.


## Atualização: implementação A–D (06/12/2026)

- A galeria global está habilitada por etapa na branch, com filtros independentes. A persistência continua em um documento UX502, sem alteração de schema.
- O inventário europeu permanece separado. Adicionados testes de recomendação de 34 bases, custos REC08 no limite de bases permitido, arquivo privado e conflito, AppTest de descoberta e isolamento do calendário italiano. Execução final ainda não comprovada.
- Cards do roteiro usam o adaptador UX47 e editor existentes. A página especializada mantém configuração de noites, proposta e confirmação de adoção, referências e simulação manual; programa editorial e comparações de atrações foram recolhidos em expanders. Atalhos reutilizam a navegação pública.
- CI 47683957188: checks aprovados; shard 3 executou 539 testes, com uma falha de texto de handoff europeu e um skip. Restaurado o texto de compatibilidade. Demais shards foram cancelados após novos commits; ainda não há aceite completo.
- ITA02 (#374) e ITA03 (#375) continuam abertos; seus renderizadores e dados concorrentes precisam de integração explícita após entrarem na main. Não duplicar o renderizador de experiências ITA02 nem os cálculos FIN03B/ITA03.
- Pendentes: auditoria final de consumidores, integração das dependências, benchmarks, inspeção visual e CI completa. Nenhum merge autorizado ou executado.


## Auditoria de consumidores — rodada E1

| Consumidor | Diagnóstico |
|---|---|
| UX132 / DATA24 rail | Inventário europeu separado da descoberta global; opção de interesse usa projeção filtrada. Teste integrado compara pares e denominadores das 34 bases. |
| UX132C1 atrações | Mantém inventário europeu e filtro de interesses; teste compara contagens com lista mista. |
| UX132C2 moradia | Universo de bases, não wishlist. Sem alteração. |
| REC03A / REC08 | Projeção UX131 e escopo confirmado excluem desejos/visitas italianos. Teste de paridade de recomendações e economia. |
| REC05 | Corrigido caminho de sessão para usar projeção UX131 quando o escopo tem plan_id; preservado caminho legado. Corrigida legenda planned_only. |
| UX93 mapa | Mapa global deve exibir as duas etapas. Reutiliza aliases explícitos e informa pontos não mapeados; teste inclui Roma e Maiori. |
| UX61 | Desejos italianos agora recebem etapa e elegibilidade correspondentes, em vez do default europeu. |
| Orçamento oficial | Autoridade continua TripPlan; nenhuma alteração de valores ou schema nesta rodada. |

Limitação identificada: a revisão global do documento continua sendo o controle de substituição/obsolescência do escopo REC02. Um interesse exclusivamente italiano não altera destinos confirmados nem a classificação, mas pode alterar a identidade do snapshot e invalidar contextos auxiliares REC08/DATA47E/UX114. Não remover a proteção de revisão sem validar todos os handoffs e restaurações. Tratar de forma coerente em E2, antes do aceite final.

Testes acrescentados à branch, sem alegar aprovação antes de concluir a CI. ITA02/ITA03 continuam dependências abertas.


## E2 — Identidade estável do escopo europeu

A correção mantém a revisão global UX502 e sua persistência intactas. Na sessão, os callbacks canônicos registram uma revisão efetiva para comparação somente quando os itens europeus (incluindo descartados) são idênticos antes/depois. A prova é vinculada ao hash do documento global resultante, não a um país inferido. Mudanças europeias usam a revisão real; visitas europeias continuam sendo reconciliadas pelo modelo UX131.

A projeção de sessão, REC05, handoffs legados REC03B e migração UX128 usam o mesmo insumo de comparação. O snapshot confirmado permanece idêntico em edição exclusivamente italiana; isso evita a invalidação de REC08, UX114, DATA47E e dos encaminhamentos que comparam o snapshot integral. Não há redução da revisão global, mudança de schema ou alteração de `reconcile_scope` para chamadas diretas sem prova de edição.

A importação de wishlist, recuperação de arquivo/privada e troca de conta continuam limpando o contexto REC03A, incluindo a prova transitória. Substituições externas ao callback com prova existente são detectadas antes dos handoffs; o contexto é limpo. Testes novos cobrem inclusão, prioridade, remoção, no-op, revisão global, alteração europeia, nova visita europeia, visita italiana, contexto econômico, handoff, restauração e troca de conta.

CI 47684880353: checks aprovados; shard 0 executou 558 testes, com uma falha em fixture REC02 que tratava Roma como novo destino europeu. Substituído por Basel para preservar a mesma asserção de reconfirmação de novo destino europeu; teste separado mantém o isolamento de Roma. Outros shards cancelados. Aceite E2 depende de CI no HEAD final.


## D2 — integração ITA02 com main 6225add

Merge de main na branch ITA04 (commit de merge 92f4f3f). Conflitos resolvidos em `italy_honeymoon_ui.py` e `itinerary_flow_ui.py`; dados, validação de atividades compartilhadas, testes e FIN03B do ITA02 preservados. A galeria compartilhada usa o renderizador documental ITA02 para categorias, duração, condições e fontes; o editor italiano reaproveita o mesmo renderizador. Configuração especializada mantém logística por base, comparação de Capri, referências de preços/grades, sugestões agrupadas e vilarejos complementares; não repete o seletor de experiências por cidade. Função histórica permanece compatível com testes existentes.

39 atividades únicas em 10 destinos, seis categorias, 23 referências de preços e sete sugestões de agrupamento. A atividade de barco ao pôr do sol é visível em três cidades, mas contada uma vez no inventário global. Acrescentado teste dessa paridade. Corrigidos caminhos legados de recuperação de filtros para não misturar etapas ao navegar primeiro pela Itália.

ITA03 #375 ainda em draft: integração final de hospedagem e FIN03B aguarda a versão que entrar na main. D2 permanece aberto. CI e inspeção visual ainda não concluídas; sem merge do ITA04.
