# FIN14 — Evidências qualificadas de moradia no centro e entorno

Baseline FIN13: 5bb9202ebca0607da92872423a36693e474e5eab. Foco em dados, não em novo motor financeiro. PR draft até pesquisa, validação e review.

## Escopo
- Casal, imóvel inteiro, quarto separado, cozinha, banheiro privado, mobiliado. Internet/mesa para dois: desconhecido é pendência; inadequação explícita exclui.
- Janela pública FIN13: 23/09/2027 a 22/10, 27/10, 01/11, 06/11, 11/11 (29/34/39/44/49 noites). Alternativas de 30–50 dias de França e 15 Itália. Não modificar roteiro privado.
- Priorizar Colmar, Sélestat, Metz, Strasbourg, Mulhouse; avaliar Saverne, Haguenau e outras bases competitivas com dados escassos. Não descartar por falta de evidência. Itália fora da coleta principal, mas manter regressões.
- Alvo 10–15 imóveis distintos comparáveis por base quando viável, sem contar aliases, diferentes janelas do mesmo imóvel, vitrines ou estúdios como novas unidades. Reportar quantidade realmente usada nas faixas, não só candidatos.

## Entorno obrigatório
Pesquisar Airbnb também fora do centro, e Booking, Abritel, Gîtes de France, PAP, MorningCroissant, sites de operadores locais. Bairros da mesma cidade podem entrar no catálogo existente se localização e critérios forem comprovados. Municípios independentes NÃO podem ser cadastrados com base_id da cidade vizinha: o validador exige município correspondente e a matriz logística pressupõe estação/base. Tratar como alternativas geográficas documentadas separadamente no relatório, ou usar base própria já cadastrada. Não alterar o universo de bases/ranking sem revisão específica. Não criar catálogo paralelo produtivo.
- Colmar: Saint-Joseph, Logelbach (Wintzenheim), Ingersheim, Turckheim.
- Sélestat: periferia da estação, Scherwiller, Ebersheim, Châtenois (verificar ônibus e retorno).
- Strasbourg: bairros fora do centro; Schiltigheim, Bischheim, Hoenheim, Lingolsheim, Illkirch e Ostwald.
- Metz: Metz-Nord, Woippy, Montigny-lès-Metz, Ars-sur-Moselle.
- Mulhouse: Dornach, Lutterbach, Pfastatt, Riedisheim, Brunstatt.
- Saverne/Haguenau: entorno da estação e municípios com acesso regular; selecionar só após checar rede.
Hipóteses de triagem, não destinos validados. Ler política de conectividade habitual. Verificar acesso da hospedagem à estação/terminal, tempo porta a porta, espera, transferências, serviço de fim de semana e retorno noturno, transporte local, supermercado e trabalho remoto. Paris <=3h continua restrição do roteiro; não assumir que conexão da base se transfere automaticamente ao entorno. Não exigir endereço privado; quando aproximado, explicitar. Não assumir carro. Faixa de triagem preferencial de acesso até ~20 min, investigar 20–40 min se vantagem justificar, sem exclusão automática sem pesquisa. Avaliar custo de ida e volta por passeio para 2 pessoas com a mesma cesta de viagens; passe local só se cobertura confirmada; não multiplicar deslocamento por dias de trabalho remoto. Custo de mudança de estação e perda de opções matinais/noturnas são riscos separados. Não declarar economia líquida se escopos incompletos.

## Evidências financeiras
Priorizar preço integral com datas e casal, discriminação de encargos e condição de permanência; depois tarifas sazonais/duração publicadas, referências mensais compatíveis. Airbnb: navegador interativo público quando necessário; preservar ID, URL, município exibido, datas, moeda, tipo de preço (mensal vs integral), descontos já aplicados, taxas, depósito, condições e verificações de unidade. Não multiplicar display mensal por 49 noites; não completar decomposição com zero inventado. Não afirmar disponibilidade/contrato confirmado sem evidência. Distinguir valores mínimos e preço individual; revalidar anúncios existentes antes de duplicar. Não tentar contornar restrições de acesso. Preço de outra época permanece contextual; não aplicar inflação fictícia. Usar estrutura existente apenas se contratos de validação forem atendidos. Documentar casos descartados e fontes.
 
## Entrega e validação
1. Inventário de evidências FIN13 reutilizadas, novas qualificadas, contextuais e rejeitadas por localização/duração/ocupação/encargos; auditoria por base e zona; links e data.
2. Atualizar catálogos existentes quando houver evidência suficiente; manter comparação financeira canônica, precedências, caução e ledger. Nenhum preço fora da cidade pode alimentar o centro indevidamente. Alternativas periféricas documentadas com faixas comparáveis só quando houver custo de acesso demonstrável; senão preço e mobilidade separados.
3. Replay FIN13 25 casos antes/depois com mesma fixture e FX, cobertura e valores; testes de deduplicação, identidade, localização, tarifas e regressão de outras despesas. Validar também comparação FIN08 e ausência de alteração de plano privado; QA aplicável. Review formal, sem merge automático.

## Estratégia revisada — aprovada em 14/12/2026
- Priorizar qualificação de imóveis existentes, não crescimento indiscriminado do catálogo. Em cada rodada medir por base e janela: identidades distintas, preço verificável, referências documentalmente elegíveis, amostras realmente usadas e lacunas de comparabilidade. Candidatos sem preço não satisfazem a meta.
- Resolver divergências materiais de layout, município, ocupação, duração, desconto, encargos, caução e condições comerciais usando páginas individuais e fontes primárias; preservar exclusões e condições de teletrabalho. Não remover ressalvas sem evidência. Novos anúncios só se trazem preço mensal/total/tabela sazonal relevante ou resolvem lacuna logística.
- Priorizar preços para casal e cinco janelas em Airbnb, Booking, Abritel e operadores; utilizar fontes de locação mensal compatíveis. Quando preço futuro não publicado, consultar períodos equivalentes e tarifas sazonais explícitas como contexto de mercado, sem converter em cotação para 2027. Contrato confirmado não é requisito de planejamento, mas escopo/preço verificáveis e comparabilidade são.
- Se rodada não produz evidência útil, mudar canal e abordagem em vez de repetir a mesma busca. Não relaxar critérios, nem adicionar amostras incompatíveis apenas para alcançar quantidade. Preservar meta original de 10–15 comparáveis por base quando viável, cinco janelas, logística, testes/replay/FIN08 e review final.
