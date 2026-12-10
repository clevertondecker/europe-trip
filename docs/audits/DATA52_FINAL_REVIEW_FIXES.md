# DATA52 — correções do review 42797f7

- Reabertos os ZIPs 16326769614, 16327560031, 16329175480, 16329530581 e 16330002497. Os quatro registros diretos correspondem às amostras escolhidas; o hash do ZIP é separado do hash do GTFS declarado. O manifesto fixa a identidade integral das capturas. Os exports diretos não retêm as células brutas de calendar/calendar_dates, pickup/dropoff ou frequencies; o coletor DATA37 aplica esses gates antes de emitir candidatos. Não criar valores brutos fictícios nem alegar revisão independente dos feeds originais. Riquewihr preserva as células retidas no contrato já existente e agora valida também identidade do artefato.
- Manifesto retrospectivo com 12 admissões, tentativas logísticas conhecidas e limites; contagem conservadora de 43 triagens de moradia, >=13 de coworking e >=24 candidatos tarifários. Não é inventário exaustivo. Limite de referências adicionais não reconciliável a partir dos registros disponíveis. Não expandir pesquisa.
- Coorte histórica centralizada por identidade estável de admissão, não por texto de notas.
- Detalhe de composição multimodal na tela de fontes de ida/retorno, reutilizando o validador canônico, preservando precisão em segundos e ressalvas. Sem mudança de ranking ou orçamento.
- Workflows consultivos DATA52 são históricos, restritos ao nome desta branch; manter artefatos/links como proveniência, não executar na main. Documentação de rodadas anteriores é histórica e não representa o estado final.
- CI do HEAD anterior aprovada; nova CI necessária. Sem merge automático.
