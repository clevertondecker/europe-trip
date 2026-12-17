# Correção de imagens e UX — Explorar e escolher um passeio

## Problema
Na tela de exploração, Roma apresenta "Imagem indisponível" em um card alto e quase vazio. A causa ainda não foi confirmada. O usuário aprovou uma correção abrangente das imagens e apresentação visual, sem incluir pesquisa detalhada de atrações neste PR.

## Implementação
1. Ler as instruções canônicas e arquitetura atual. Identificar o componente real, catálogo, resolução de IDs/slugs, caminhos de assets, URLs, cache e comportamento no Streamlit publicado. Reproduzir a falha de Roma e determinar sua causa antes de alterar o código.
2. Auditar todos os destinos disponíveis nessa tela nas etapas Itália e Temporada europeia. Registrar cobertura, arquivos/URLs inválidos, associações incorretas e ausências. Reutilizar assets e infraestrutura existentes; corrigir a origem do problema, não apenas o sintoma.
3. Priorizar imagens locais otimizadas, quando compatível com a arquitetura, com origem, licença e atribuição verificáveis. Não usar imagens de locais errados, inventadas ou sem autorização. Evitar hotlinks frágeis; se não houver foto legítima, sinalizar ausência de forma explícita.
4. Melhorar o card: proporção consistente, altura compacta, boa hierarquia, alinhamento, responsividade, paleta existente e fallback compacto sem grande espaço vazio. Evitar CSS global que afete outras telas. Preservar seleção de etapas, pesquisa, edição de atrações e estado do roteiro.
5. Verificar consumidores compartilhados do resolvedor de imagens para evitar regressões. Preservar regras de recomendação, logística e dados de preços/duração de atrações; alterações financeiras limitadas à integração e prévia descritas abaixo. Pesquisa das atrações fica para PR separado.

## Critérios de aceite
- Roma carrega fotografia correta na aplicação, inclusive no ambiente publicado ou equivalente, sem depender de um estado de cache prévio.
- Todos os destinos da tela foram auditados; cobertura antes/depois e exceções justificadas são registradas. Corrigir todas as falhas solucionáveis com assets legítimos.
- Fallback funciona para asset ausente ou inválido sem quebrar a página e sem área desproporcional.
- Testes de regressão para Roma, resolução de imagem, fallback e ambas as etapas; validar fluxo de seleção e edição.
- Capturas reais antes/depois em desktop e viewport estreito, incluindo imagem válida e fallback. Inspecionar visualmente, não apenas verificar existência do elemento.
- Executar testes pertinentes, CI e review formal; corrigir falhas antes de declarar pronto. Registrar limitações de validação e evidências no PR. Questionar a proposta caso a arquitetura indique alternativa mais simples e robusta.

## Frente adicional — Cards de custos, sincronização roteiro/orçamento e prévia financeira

### Reprodução e diagnóstico
O roteiro oficial mostra Itália 15 dias + temporada europeia 50 dias = 65 dias. A proposta gerada após ajustar a Itália para 11 dias mostra 11 + 54 = 65 dias, mas a cotação continua em 15 dias. A captura informa que a proposta ainda não foi adotada; isso pode ser comportamento correto, não um bug confirmado. Reproduzir antes e depois de adotar, navegar entre páginas e recarregar a aplicação.

### Implementação
1. Mapear fontes canônicas de datas, dias/noites, instalação, férias, trabalho remoto, rascunho, plano oficial, persistência e motor financeiro. Se houver inconsistência após adoção, corrigir a causa (estado, cache, persistência ou derivação), sem introduzir uma segunda fonte de verdade.
2. Exibir prévia financeira próxima do impacto da proposta, distinguindo claramente plano atual e proposta: dias/noites e custos por etapa, total comparável e diferença. Usar o mesmo motor e premissas financeiras, câmbio e ledger canônicos, sem mutar o plano oficial. Respeitar custos fixos, variáveis, escalonados, hospedagem por período, alimentação por tipo de dia, transporte, instalação e datas. Não multiplicar indiscriminadamente o total por dias nem inventar dados. Exibir cobertura, faixas, pendências e distinguir caução de despesa; não comparar totais incompatíveis.
3. Tornar a adoção explícita e acessível, com indicação do que será atualizado e validação de conflitos. Após confirmação, recalcular orçamento/cotação e demais visões dependentes das datas; preservar dados manuais e distinguir cotações antigas que precisem de revalidação. Cancelar ou editar rascunho não pode alterar valores oficiais.
4. Revisar os cards da comparação de custos: indicar explicitamente período total, noites e número de viajantes; mostrar equivalente de 30 noites e média por noite do casal como referências derivadas, identificando que não são novas cotações. Destacar escopo parcial e rubricas ausentes. Exibir três cards lado a lado quando houver largura suficiente, com responsividade e sem espaço excessivo. Manter identidade visual e evitar duplicação de informações.
5. Dividir a implementação em commits/coortes independentes (imagens/UX; cards de custos; integração financeira), sem ampliar para pesquisa de atrações ou nova coleta de preços.

### Aceite adicional
- Cenário 15+50 -> 11+54: antes de adotar, orçamento oficial permanece original e prévia usa datas propostas; após adoção, todas as telas exibem datas coerentes e custos derivados recalculados, inclusive após recarga.
- Testar também aumento de dias, duração sem alteração, cancelamento, conflitos, dados incompletos, custos fixos, limites de noites e invalidação de cache; preservar total de 65 dias no cenário de redistribuição.
- Cards deixam inequívoco o período de 49 noites / 2 adultos no exemplo original; equivalentes são calculados sem alterar o subtotal canônico. Não apresentar parcial como total completo.
- Testes unitários e de integração, capturas reais antes/depois de cada frente, review formal e CI. Registrar se a causa de cotação desatualizada foi confirmada ou se era apenas falta de adoção.

### Evidência adicional — bloqueio de adoção observado na interface (17/12/2026)
Na seção "3. Revisar e adotar", para a proposta de 11 dias (Roma 4 noites, Minori 6 noites), o app informa 0 novas visitas, 7 mantidas na proposta, 0 mantidas fora, 0 remoções, transição de 25/09/2027 para 21/09/2027 e instalação até 23/09/2027 (fim exclusivo), mas exibe o erro "Data fora da etapa italiana" e o botão "Revisar roteiro" está desabilitado. Portanto, o usuário não consegue chegar à adoção; a cotação antiga pode estar correta para o plano oficial. Não assumir a causa técnica: investigar se as sete visitas mantidas conservam datas antigas, se os dias gerados extrapolam o novo intervalo ou se a validação utiliza limites do plano anterior ou semântica incorreta de datas.
- Reproduzir exatamente esse caso com roteiro oficial e visitas já existentes. Identificar e mostrar quais visitas/datas conflitam, o intervalo permitido e uma ação clara para reprogramar/revisar.
- Quando permitido pelas regras existentes, redistribuir visitas flexíveis na proposta dentro da nova etapa, sem alterar silenciosamente datas fixas/reservadas nem excluir visitas. Conflitos reais devem continuar bloqueando a adoção até resolução explícita; nunca simplesmente desabilitar a validação.
- Testar limites inclusivo/exclusivo, visitas mantidas e redução de dias com datas anteriores fora da etapa. Confirmar adoção após resolução e recálculo oficial; comprovar que o erro é acionável quando a proposta for de fato inválida. Priorizar este bloqueio antes da prévia financeira.

### Registro de auditoria parcial
- Universo estático da tela: 39 destinos (10 Itália, 18 temporada europeia do catálogo de atrações, 11 suplementares). Antes, o preview UX55 ignorava o resolvedor compartilhado; as 10 cidades italianas não tinham foto embutida. Depois, as 10 têm cadastro curado Commons; dos 18 destinos europeus canônicos, 4 têm entrada no manifesto local e 14 têm referência de catálogo; os 11 suplementares têm referência de catálogo. Todos os 39 têm autoridade de imagem cadastrada, sujeita à validação dos arquivos/URLs. O teste de catálogo verifica presença pelo resolvedor preferencial, sem rede. Não confundir presença de referência com imagem carregada.
- O ambiente de execução não resolveu DNS de commons.wikimedia.org; portanto não foi possível baixar e verificar as imagens remotas nesta rodada. Falta validar carregamento real e capturas; não se afirma cobertura visual integral.
- CI do commit 5bbfbce: três shards passaram e um teve erro por mock legado de UX55; benchmark detectou alteração intencional de renderização, sem diferença nos outputs financeiros no cenário que falhou. Mock migrado e benchmark ampliado para verificar os novos campos derivados mantendo paridade dos outputs. Nova CI pendente.

### Evidências da rodada de QA (03b604a, 17/12/2026)
- [Workflow visual e fotos](https://github.com/clevertondecker/europe-trip/actions/runs/50079344231): 37/39 imagens decodificadas, incluindo Roma (960×720), 9/10 Itália e 28/29 temporada europeia. Nápoles (Napoli 2.jpg) e Wengen (Wengen.jpg) foram rejeitadas por imageinfo. Substituições de apresentação, com licença/autoria consultadas nas páginas Commons: [Nápoles, Vyacheslav Argenberg / vascoplanet.com, CC BY 4.0](https://commons.wikimedia.org/wiki/File:Naples,_Italy,_A_view_over_Bay_of_Naples,_Port_of_Naples_and_Mt._Vesuvius.jpg) e [Wengen, Superpoor, CC BY-SA 4.0](https://commons.wikimedia.org/wiki/File:Wengen_village_zoom.jpg). Nova decodificação pendente; não alterar catálogo histórico.
- Capturas anteriores e posteriores em desktop (1440×900) e mobile (390×844) geradas para custos (3 cidades) e revisão italiana, sem erros nesses cenários. Inspeção visual: desktop dispõe três cards na mesma linha; mobile empilha os cards. Subtotal, 30 noites, média por noite e ressalvas são visíveis. Revisão financeira apresenta antes/depois e escopo parcial. A fixture visual usa 10→10 dias, não constitui prova do caso 15→11. As imagens externas são deliberadamente bloqueadas nessa QA isolada. Cenário de Roma falhou por seletor da navegação antiga; corrigido para ux131_open_catalog, aguardando repetição.
- [CI principal](https://github.com/clevertondecker/europe-trip/actions/runs/50079343927): três shards aprovados e um erro na fixture nova de replay financeiro, por troca de base sem reset editorial explícito. Ajustada a fixture (reset_editorial=True), preservando a proteção de domínio. [Benchmark](https://github.com/clevertondecker/europe-trip/actions/runs/50079344234) e QA de comparação aprovados no mesmo SHA. Nova CI pendente.
