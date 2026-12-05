# DATA48A — pesquisa de hospedagem direcionada à decisão

Atue como Staff Software Engineer e pesquisador documental. O Europe Trip é um app pessoal, não uma plataforma imobiliária. Trabalhe sobre main e mantenha o PR independente de REC12B.

## Objetivo
Melhorar a capacidade de comparar custo de hospedagem de um casal em estadia aproximada de dois meses (janela documental atual 29/09/2027–27/11/2027, 59 noites). Priorize as cidades logisticamente competitivas e as lacunas que poderiam alterar a decisão. O conjunto inicial Colmar, Strasbourg, Mulhouse, Saint-Louis, Sélestat, Saverne, Freiburg, Offenburg e Kehl é uma fila de pesquisa, não uma seleção definitiva nem exclusão das outras 25 cidades. Reavalie com os resultados REC12/REC12A e DATA47D; não dependa da política ainda não mergeada do REC12B.

## Reutilização obrigatória
- DATA26A: data/housing_quote_observations_2027.json e data26a_housing_evidence_model.py. Adicione dados no contrato monthly_offers existente, sem criar outra tabela.
- DATA47C/D: triagem, limitações e prioridades; não repetir buscas negativas sem razão.
- FIN02, REC08, DATA47E e REC09: use os consumidores existentes, incluindo listing_key para aliases e termos da janela. Não duplique cálculos, ranking, armazenamento, UI nem adoção financeira.
- Registre o prompt, fontes abertas, admissões, rejeições, identidade/alias e cobertura antes/depois na auditoria deste PR.

## Pesquisa e admissão
1. Priorize cidades sem referência qualificada, depois cidades com uma ou duas. Meta de pesquisa: três unidades distintas e comparáveis por cidade, quando evidência permitir; não converter meta em obrigação de promover registros. Diferencie cidade coberta, amostra qualificada, grupo de mesmo escopo e unidade realmente nova em relação a REC06.
2. Pesquise páginas individuais de imóveis e operadores, alternando canais. Abra a página e documente localidade exata, unidade inteira mobiliada, cozinha e banheiro privativos, estúdio ou um dormitório, capacidade >=2, tarifa original e escopo de ocupação, mínimos e máximos de permanência, moeda, encargos, caução, limpeza, termos contratuais, data e localizador. Não usar categoria de residência, quarto compartilhado, municípios vizinhos, anúncio duplicado, ou contrato incompatível como qualificado. Se o contrato não representar fielmente o anúncio, documente como lead e não estenda o schema sem necessidade.
3. Separe contas e taxas desconhecidas de zero; não some caução ao custo. Não trate amostras como média de mercado, cotação ou disponibilidade de 2027. Internet e mesa anunciadas são sinais, nunca verificação de dois postos. Valores em outro período ou faixa tarifária não são convertidos implicitamente.
4. Preserve fontes anteriores e a precedência REC06; uma mesma unidade publicada em dois idiomas/plataformas não aumenta oferta independente. Não altere dados sem justificativa e reconciliação.
5. Faça lotes pequenos com auditoria reproduzível. Meça ganhos reais no mesmo escopo/janela via DATA26A, FIN02, REC08 e triagem existente. Nenhum limiar logístico ou financeiro muda.

## Critérios de aceitação
- Validadores existentes passam; testes confirmam admissões, preservação, deltas, aplicabilidade e deduplicação de aliases, nenhuma cotação criada.
- Comparações usam escopo equivalente e nenhuma despesa integral inferida. Nenhum efeito sobre TripPlan ou orçamento oficial.
- Relate por cidade referências qualificadas, grupos comparáveis, lacunas e motivos. Não afirmar conclusão da pesquisa se a meta não for atingida.
- Rodar CI e review documental/técnico no HEAD antes de merge. Não mergear automaticamente.
