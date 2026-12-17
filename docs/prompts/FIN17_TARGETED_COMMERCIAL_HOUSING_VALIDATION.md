# FIN17 — Confirmação comercial focalizada de hospedagem temporária

## Baseline e objetivo
FIN16 (#493, merge f98ec613bd3e536e530a2ab1f36b8565084cf8f4) encerrou triagem pública genérica com 81 IDs documentais, 24 registros anunciando Wi-Fi e espaço de trabalho e 10 adicionais com mesa a confirmar. Zero novas cotações integrais qualificadas. Não recontar aliases ou tratar esse corpus como unidades físicas independentes. Ler AGENTS.md, docs/RESEARCH_CONTRACT.md Q3–Q5, docs/FINANCIAL_CONTRACT.md F2, docs/audits/FIN16_PUBLIC_RESEARCH_SUFFICIENCY_AND_SHORTLIST.md e docs/audits/FIN16_INTEGRATION_SCOPE_DECISION.md antes de executar.

A pergunta é se existe hospedagem realmente contratável para dois adultos, unidade privativa mobiliada, 23/09/2027 a 11/11/2027 (49 noites). Variante até 12/11/2027 (50 noites) separada; não misturar janelas. Priorizar as cinco candidatas Benfeld, Brumath, Rouffach, Barr e Châtenois. Abaixo de EUR 1.000 por 30 noites efetivas é meta; EUR 1.400 por 30 noites é teto de interesse, não prova de elegibilidade. Para 49 noites: alvo estritamente inferior a EUR 1.633,333..., teto EUR 2.286,666...; comparar sem arredondar intermediários, exibir centavos. Caução reembolsável separada de despesa.

## Estratégia
1. Reusar fila focalizada FIN16, identidade e fontes originais; não repetir consultas públicas genéricas por quantidade. Priorizar canal comercial primário que permita consultar janela exata, com ocupação e encargos. Não tratar bloqueio de acesso, calendário fechado ou ausência de preço como indisponibilidade.
2. Preparar consulta escrita em francês (rascunho sem destinatário pessoal), pedindo preço integral, datas, dois adultos, cozinha/banheiro privativos, Wi-Fi instalado incluído e estabilidade, mesa e cadeiras para trabalho de duas pessoas (uma mesa ampla aceitável), lavadora preferencialmente privativa, aquecimento, utilidades, limpeza, impostos, taxas, duração contratual, caução e cancelamento. Não enviar mensagem, preencher formulário com dados pessoais, autenticar, pagar ou reservar sem autorização específica do mantenedor. Sem TinyFish/API paga.
3. Registrar tentativas, respostas comerciais e bloqueios separadamente. Cada registro deve preservar ID e alias, URL/canal, data de coleta, janela, ocupação, moeda, tipo de unidade, condições de contrato, componentes de despesa, validade da proposta, ressalvas e origem. Não versionar e-mail, telefone, nomes privados, identificadores de reserva, sessões ou dados pessoais; registrar somente informação pública permitida ou extrato comercial sanitizado e autorizado. Ausência = null, não zero.
4. Qualificar via contratos e produtores existentes DATA26A/FIN; não criar engine financeira, tabela de preços paralela ou gate relaxado. Se existir cotação admissível, revisar impacto e método de integração antes de modificar consumidor; manter adoção explícita. Uma proposta comercial não garante operação, não representa mercado e não muda automaticamente ranking ou orçamento.
5. Se houver somente bloqueios, documentar suficiência de triagem e insuficiência comercial; pausar sem pesquisa repetitiva. Reabrir com acesso legítimo a checkout ou resposta escrita. Não inventar taxa, desconto, disponibilidade, elegibilidade residencial ou preço a partir de multiplicação de diária.

## Fila inicial (não ranking financeiro)
Reutilizar tabela FIN16; começar pelas seguintes pistas com potencial material, sem inferir preço integral:
- Rouffach: LocService 192632 (EUR 425/mês anunciado; canal residencial anual, termos e adequação pendentes); Au Pied des Cigognes (identidade FIN15B já reconciliada, EUR 250–340/semana baixa temporada antes de limpeza); Charmant Refuge (estrutura de trabalho anunciada, sem total).
- Benfeld: Innoveo T2 (EUR 700/mês histórico mais honorários, confirmar contrato e Wi-Fi); Le Rohan (display mensal FIN15B, total desconhecido); Logement centre-ville (comodidades, preço pendente).
- Brumath: T2 55 m² (EUR 650 + EUR 90 provisão histórica); T2 meublé rue des Roses (EUR 830/mês e honorários publicados, sem contrato temporário); Maison de Cathy et Jean-Louis (comodidades, preço pendente).
- Barr: Vignes & Ville (display FIN15B, sem total), NeoAppart (fibra, mesa, lavadora anunciadas), Logis du Printemps (desconto sem valor integral).
- Châtenois: Chez Joséphine (display FIN15B, sem total), Noyer/La Chataigneraie e Airbnb 8792610 (provável alias, não contar duas vezes).
Priorizar probabilidade de obter informação nova e útil, não menor preço nominal. Não presumir que uma pista antiga esteja ativa.

## Gates
- G1: fila reconciliada e tentativas focalizadas com razão de bloqueio; rascunhos prontos, sem envio não autorizado.
- G2: proposta/checkout completo para janela exata e casal, termos e comodidades; identificar desconhecidos. Rejeitar total parcial, prorrata hipotética, preço de município/janela diferente ou contrato não demonstrado.
- G3: relatório com comparação por 30 noites efetivas e despesa integral, sem caução misturada; classificar abaixo da meta, entre meta e teto, acima do teto, ou inconclusivo somente se total e aplicabilidade demonstrados. Não confundir comparação de preço com qualificação de teletrabalho.
- G4: se integração necessária, revisar arquitetura, testes de isolamento/paridade, review formal e CI do HEAD. Caso contrário, entrega documental suficiente para registrar bloqueio, não alegar sucesso comercial. Sem merge automático.
