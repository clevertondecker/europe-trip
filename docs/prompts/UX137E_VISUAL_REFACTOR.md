# UX137E — Lua de mel na Itália
## Escopo
E01–E06. `italy_honeymoon_ui.py`, `italy_timeline_ui.py`, renderizadores de mídia/custos e adoção existentes. Não alterar composição do orçamento oficial nem o modelo de projeção.
## Implementação
- Acesso direto à configuração da lua de mel, título específico, duração 10–15 e estilo perto do topo, distribuição de noites e CTA gerar; atalhos secundários sem repetir navegação.
- Mostrar plano oficial vs rascunho: 10 dias atuais versus 15 propostos, noites, bases, dias livres, impacto na temporada e instalação antes da adoção. Preservar duração ao trocar estilo e rascunhos personalizados. Se houver dias livres, permitir experiências do catálogo ou manter livre; não preencher automaticamente sem decisão.
- Timeline por hospedagem e tipo de dia (chegada, visita, transferência, livre, saída). Resumo compacto, âncoras/seleção de dia, edição contextual estruturada, notas livres, fontes e estados de visitas oficiais. Foto contextual com créditos/fallback; sem inventar experiências.
- Comparação de bases costeiras: acesso, logística, noites, trade-offs e condições de hospedagem, sem ranking artificial ou cotação não confirmada.
- Custos: conhecido x pendente, casal, subtotal de ingressos/transporte, gastos da Itália e transição separada; usar projeção já existente, não duplicar FIN. CTA revisar e adotar claro, confirmação explícita.
## Aceite específico
- D/italy-route, generated, fifteen, housing, costs; M/generated e U/generated; capturar editor e revisão de adoção adicionais. Duração e geração mais próximas do topo (baseline CTA y1398 D, y1792 M); 10 e 15 dias e respectivas noites corretos; seis dias livres do fixture explicados, não obrigatoriamente preenchidos.
- Testar estilos, mudança de duração, edição de dia livre/experiência, notas, troca de hospedagem, revisões, cancelar/adotar. Timeline e adoção partem da mesma projeção; plano oficial não muda antes de confirmação. Nenhuma duplicação de custos.
## Contrato comum
Atue como Staff Software Engineer e UX/UI especializado em Streamlit e jornada de planejamento. Leia `docs/qa/QA02B_VISUAL_AUDIT.md` e o baseline de evidências. Comece na main atualizada após QA02A/QA02B e UX137A (exceto A). Compare alterações recentes; não sobreponha trabalhos. Antes de editar, verifique renderizadores e state keys reais, selecione casos e obtenha evidência antes; arquivos citados são pontos de partida, não lista exaustiva. Implemente mudanças pequenas e reutilizáveis, preserve APIs, IDs/keys e callbacks quando possível; não duplique modelos/read models. Sem CSS para esconder conteúdo/forçar aprovação, sem valores inventados, sem mudanças nas regras de negócio, sem alterar o plano sem confirmação.
## Validação comum
- Testes unitários e AppTest/integração existentes; regressão de navegação, estado, confirmação, fontes e cálculos pertinentes.
- Capturas antes/depois com mesmos fixtures, viewport e versões de dados; desktop 1440×900, mobile 390×844, ultrawide 3440×1440 nos casos prioritários, notebook 1280×800 em tela densa se relevante. Inspecionar imagens reais, não só CI. Verificar ação/título visíveis, texto/valores sem cortes, ausência de overflow global; scroll local de tabela explícito permitido.
- Registrar arquivos e decisões, baseline/novo SHA, indicadores antes/depois e evidências por achado. Métricas são diagnóstico, não objetivo cego. Não remover explicações essenciais nem aumentar risco de interpretação. QA01 e testes convencionais verdes. Corrigir P1/P2 introduzidos antes de merge. Sem merge automático sem revisão.
