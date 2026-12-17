# Correção de imagens e UX — Explorar e escolher um passeio

## Problema
Na tela de exploração, Roma apresenta "Imagem indisponível" em um card alto e quase vazio. A causa ainda não foi confirmada. O usuário aprovou uma correção abrangente das imagens e apresentação visual, sem incluir pesquisa detalhada de atrações neste PR.

## Implementação
1. Ler as instruções canônicas e arquitetura atual. Identificar o componente real, catálogo, resolução de IDs/slugs, caminhos de assets, URLs, cache e comportamento no Streamlit publicado. Reproduzir a falha de Roma e determinar sua causa antes de alterar o código.
2. Auditar todos os destinos disponíveis nessa tela nas etapas Itália e Temporada europeia. Registrar cobertura, arquivos/URLs inválidos, associações incorretas e ausências. Reutilizar assets e infraestrutura existentes; corrigir a origem do problema, não apenas o sintoma.
3. Priorizar imagens locais otimizadas, quando compatível com a arquitetura, com origem, licença e atribuição verificáveis. Não usar imagens de locais errados, inventadas ou sem autorização. Evitar hotlinks frágeis; se não houver foto legítima, sinalizar ausência de forma explícita.
4. Melhorar o card: proporção consistente, altura compacta, boa hierarquia, alinhamento, responsividade, paleta existente e fallback compacto sem grande espaço vazio. Evitar CSS global que afete outras telas. Preservar seleção de etapas, pesquisa, edição de atrações e estado do roteiro.
5. Verificar consumidores compartilhados do resolvedor de imagens para evitar regressões. Não alterar orçamento, regras de recomendação, logística nem dados de preços/duração de atrações. Pesquisa das atrações fica para PR separado.

## Critérios de aceite
- Roma carrega fotografia correta na aplicação, inclusive no ambiente publicado ou equivalente, sem depender de um estado de cache prévio.
- Todos os destinos da tela foram auditados; cobertura antes/depois e exceções justificadas são registradas. Corrigir todas as falhas solucionáveis com assets legítimos.
- Fallback funciona para asset ausente ou inválido sem quebrar a página e sem área desproporcional.
- Testes de regressão para Roma, resolução de imagem, fallback e ambas as etapas; validar fluxo de seleção e edição.
- Capturas reais antes/depois em desktop e viewport estreito, incluindo imagem válida e fallback. Inspecionar visualmente, não apenas verificar existência do elemento.
- Executar testes pertinentes, CI e review formal; corrigir falhas antes de declarar pronto. Registrar limitações de validação e evidências no PR. Questionar a proposta caso a arquitetura indique alternativa mais simples e robusta.
