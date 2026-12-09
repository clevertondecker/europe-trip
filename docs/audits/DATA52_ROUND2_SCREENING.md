# DATA52 — segunda triagem e coleta regional (09/12/2026)

## Moradia: Mulhouse
- 41511: https://www.morningcroissant.fr/appartement/appartement-f3-dans-maison-41511 — L35–48,49–97,98–140,159–169: 55m², dois quartos, quatro pessoas, unidade inteira mobiliada, 1–10 meses, €580+40=€620/mês. Água incluída; energia, gás e aquecimento fora; internet anunciada sem confirmação de inclusão. Caução N/A e limpeza desconhecida. Fonte individual indexada há quatro semanas, não reconferência direta atual. Admissão documental proposta em grupo separado de dois dormitórios, sem afirmar melhora do grupo de um quarto ou cotação 2027. CI pendente.
- 44996: https://www.morningcroissant.fr/appartement/electricite-internet-inclus-44996 — L35–38,82–181,408–410: Suite Solstice, 48m², quatro pessoas, um quarto, €1040+210=€1250, depósito €750. Descrição 1–10 meses, ficha 1–12. Energia excedente e seguro. Não promover sem resolver conflito; verificar alias de outras plataformas (Rentberry e Leboncoin).
- 41675: https://www.morningcroissant.fr/appartement/studio-meuble-et-equipe-41675 — €990, 28m², uma pessoa, fotos de categoria. Rejeitado.
- PAP https://www.pap.fr/annonces/appartement-mulhouse-68100-r437802524 — 50m², €860 incl. €25 encargos, caução €1670, casal descrito, prazo mínimo/máximo não demonstrados; sem promoção.
- Groupe MS https://www.ms-properties.fr/louer/courte-duree/index.html — Passage Central 105m², quatro pessoas, desde €850/semana, não extrapolar para 59 noites. Leimat https://leimat.net/studio-bleu — unidade 20m² para duas pessoas, preço mensal sob consulta. Ambos leads, sem preço mensal utilizável.
- Studapart https://www.studapart.com/en/accommodation-Mulhouse/50m2-Entire-home-for-2-people/property/9380e2d1-1d1a-48d1-aac8-372c077d2138 — lead com duração anunciada 2–3 meses, não comprova compatibilidade de 59 noites (menos de dois meses calendários), preço ainda não verificado.
Contagem: sete novas triagens de unidades individuais (4 páginas detalhadas e 3 leads); acumulado 17 candidatos, 14 páginas detalhadas. Não confundir com 17 anúncios qualificados. Não contactar fornecedores.

## Tarifas
SNCF páginas Mulhouse↔Obernai e Amsterdam→Strasbourg reconsultadas, sem células tarifárias datadas úteis; não gerar preço por simetria. Sem nova admissão tarifária desta rodada.

## Coleta
Acrescentar parâmetro opcional departure_window ao coletor DATA37, preservando padrão anterior. Script DATA52 usa feeds SNCF e Fluo integrado, 12,13,19,20/12/2026, 15h–22h, seis direções regionais pendentes da baseline pública. Reusar verificações de calendário, URL, tamanho, hash, estações, transferências. Não inverter os links direcionais rail-to-bus existentes; retornos bus-first podem continuar bloqueados. Usar workflow consultivo, sem permissões de escrita, com artefatos e falha explícita de coleta. Não confundir amostra com ida/volta operacional. Não alegar coleta executada antes dos logs. As seis direções internacionais restantes continuam pendentes; dependem de evidências crossfeed/operadores. Workflow isolado de runtime e sem novo roteador; remover ou arquivar após a pesquisa.
