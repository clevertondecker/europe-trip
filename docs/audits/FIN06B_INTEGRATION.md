# FIN06B — Integração de hipóteses ao orçamento do roteiro

## Contrato
FIN06A permanece a referência do comportamento histórico sem adoções. FIN06B não cria outro motor de cálculo: usa FIN02, FIN03B, REC08, LOG01D, FIN03A, FIN04A e FIN05C. Pesquisa, simulação e adoção são estados diferentes. Nenhuma escolha reserva imóveis ou passagens.

- Moradia: somente referência apta de unidade inteira para dois, com período e cidade compatíveis; taxas identificadas, dedução somente quando conciliável; caução não compõe despesa.
- Itália: usa a distribuição e visitas do plano e os componentes do FIN03B; não extrapola diária nem assume bilhete desconhecido. Alterações da etapa exigem revisão.
- Alimentação: consumo diário de supermercado e frequência de refeições, com adoção explícita. A cesta histórica comum REC08 não é apresentada como preço local. Dias de consumo são distintos de noites.
- Passeios: uma referência escolhida por direção, sem calcular média, selecionar menor preço automaticamente ou inventar retorno. A escolha substitui a ilustração anterior daquele destino. Sem escolha, permanece FIN06A. Tarifas parciais e despesas pendentes continuam visíveis.
- Transporte urbano: não se adota automaticamente passe mensal ou custo de uso sem contrato compatível de período/cobertura. Mantém-se a provisão histórica e a lacuna documentada. Aéreo, seguro, reserva e outras categorias não são ampliadas neste PR.

## Estado e fronteira de persistência
As decisões são somente de sessão, isoladas por identidade e plano. Mudanças relevantes de cidade, janela, fonte e distribuição invalidam a adoção para cálculo; revisão administrativa, notas e meta não a invalidam. Retorno à mesma configuração permite reconsiderar a decisão ainda existente na sessão. Restaurar plano ou mudar de identidade limpa o estado de decisão. Simular sem confirmação explícita não muda o orçamento atual.

O arquivo privado de continuidade atual é validado por versão e conteúdo exato; não foi alterado. Para continuidade após reiniciar/exportar/importar, propõe-se extensão versionada do arquivo privado, com validação explícita, migração retrocompatível, escopo por plano, teste de conflitos e sem preços privados em catálogo público. Essa alteração requer aprovação explícita; não está incluída neste PR. Nenhuma nova persistência, schema de TripPlan ou alteração da planilha foi feita.

## Rastreabilidade e consumidores
A composição por destino é produzida pelo mesmo package_cost que gera o total de passeios. Os centavos são alocados pelo acumulado convertido; sem preço permanece nulo. O total de destinos reconcilia com a rubrica; as linhas do ledger reconciliam com o subtotal. A estimativa histórica permanece independente. Planejar, Visão financeira, Memória de cálculo, Cotações e referência atual de Simulações usam a mesma projeção; uma alternativa de simulação pode ter premissas distintas.

## Validação
Fixtures exclusivamente sintéticas e fontes públicas versionadas. O replay FIN06A deve manter R$ 66.986,88 para a cesta sintética sem adoções. O teste de moradia usa € 2.000 de aluguel, € 200 de taxas e € 500 de caução a R$ 6,30/€; espera aluguel R$ 12.600, taxas R$ 1.260 e caução separada R$ 3.150. A referência histórica Metz–Paris de €50 para dois na ida e €80 no retorno, quando escolhida explicitamente, acrescenta R$819 no câmbio de teste. Não são cotações reais nem estimativas de reserva.
A suíte inclui reconciliação, invalidadores, reversibilidade, isolamento de estado, paridade de renderizadores e fluxo explícito do editor FIN02. A CI do HEAD final é a autoridade sobre execução; não se declara resultado verde antes de sua conclusão.

## Correções de revisão
Alternativas podem partir de hipóteses adotadas ou da referência histórica. Preservação é individual para moradia, alimentação e Itália, apenas se compatível com a alternativa. As taxas de câmbio de hipóteses preservadas ficam fixas; a taxa simulada continua aplicável às demais parcelas elegíveis. Tarifas direcionais adotadas são reutilizadas apenas na primeira modalidade e se o escopo permanecer compatível. O sidecar UX48 participa da compatibilidade; viagens multicíades não admitem bilhetes independentes adotados, embora a ilustração histórica permaneça identificada como tal. Não se calcula um percurso agrupado fictício.
A versão do inventário público de moradia e o conteúdo da pesquisa italiana invalidam hipóteses quando alterados. Referências privadas assistidas permanecem snapshots da confirmação na sessão, sem consulta independente de uma coleção privada durante cálculo. A fonte e seu fingerprint são conservados; mudança na fonte privada deve ser revisada no editor. Persistência continua fora do escopo.
A cobertura de paridade dos renderizadores passa a combinar as quatro categorias; há testes para revalidação, agrupamento e independência da alternativa. A jornada integral da aplicação e a CI ainda precisam ser verificadas.
