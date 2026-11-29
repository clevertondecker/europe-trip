# FIN02 — Moradia e exposição de caixa

Atue como Staff Software Engineer, Data Quality Engineer e Product Designer no Nossa Europa 2027.

## Objetivo
Descobrir o custo necessário da viagem para dois adultos, com uma base principal, sem teto fixo de R$ 70 mil. Integrar as evidências de moradia ao FIN01, sem criar outro orçamento, ranking, armazenamento privado ou página.

## Contratos e escopo
- Reutilizar DATA26A, DATA27, HOUSING01, REC06, REC08, UX38 e FIN01. Manter contratos históricos e arquivos privados existentes; adaptar na leitura. QUOTE01 #299 é independente, não sobrescrever sua implementação.
- Separar candidato documental sem preço, anúncio histórico mensal, cotação simples com escopo incompleto, observação de mercado declarada e cotação estruturada com componentes. Nunca promover disponibilidade, internet ou verificações declaradas a confirmação independente.
- Janela de check-in/check-out de REC08, dois viajantes, moeda original; comparar datas e condições equivalentes. Não extrapolar total de outra janela. Referência mensal exige hipótese explícita de cobrança, respeitar estadia mínima e sobretaxa conhecida.
- Mostrar aluguel, limpeza, serviço, tributos e utilidades conforme fonte. Nulo permanece desconhecido. Total inclusivo não é decomposto artificialmente. Caução separada do custo, sem presumir pagamento inicial integral.
- Seleção explícita para substituir a provisão de aluguel no simulador existente; nunca alterar TripPlan ou planilha. Reconciliação explícita com provisão de taxas FIN01, impedir somar taxas/cauções duas vezes. Escolher imóvel não altera custo de outros componentes da base.
- Comparar opções de cidades diferentes sem escolher automaticamente uma vencedora. Evidências e limitações visíveis; custos incompletos não são totais completos.
- Cotações privadas só acessadas no contexto autenticado; não publicar dados privados. Invalidar adoção se fonte, cidade, datas ou contexto mudarem.
- Pesquisa adicional: priorizar bases plausíveis, fontes diretas e requisitos de estadia; validar valores, encargos, datas, restrições e termos. Sem dados verificáveis, registrar lacuna; não criar cotação de 2027 fictícia.

## Aceite
Testar substituição (não adição) de aluguel, taxa reconciliada, depósito separado, câmbio EUR/CHF/BRL, datas, viajantes, estadia mínima, preço desconhecido, ausência de verificação independente, isolamento e não mutação. Preservar FIN01 e contratos legados. Executar pipeline antes do merge. Pesquisa de mercado e disponibilidade futuras não são dadas como concluídas sem evidência.
