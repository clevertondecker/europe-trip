# UX153 — Gate A: baseline financeira e diagnóstico visual

Baseline produtiva imutável: `7dc86f52c1e95e75d19a85e1a585d49c6c5081e2`. [Execução 49804990315, tentativa 2](https://github.com/clevertondecker/europe-trip/actions/runs/49804990315), success nos cinco perfis. Os ZIPs da segunda tentativa foram baixados e lidos; manifestos com SHA de produção correto, quatro cenários por perfil, zero erros. Total de 20 casos e 104 capturas de rolagem (não inclui evidências adicionais de interação). A primeira tentativa falhou somente ao abrir "Referência histórica e conciliação" em simulations-history mobile; segunda passou sem alterações, portanto não há reprodução persistente nem correção produtiva comprovada. Manter o cenário obrigatório.

| Perfil | Altura viewport | Altura Visão financeira | Capturas dos quatro cenários | Artifact ID | SHA256 ZIP |
|---|---:|---:|---:|---|---|
| Desktop | 900 | 2668 | 20 | 17003373536 | 226fde71112ba92ca8c9cb0815c4dc98f130c4f848085e62be2ffd1be711e5cc |
| Notebook | 800 | 2678 | 23 | 17003778387 | 8374b72f9741172ac565cd499fc666fe75a7bff428df72c198325ea4431f1158 |
| Mobile | 844 | 3879 | 30 | 17003972672 | 78ea23cdb2f83ae990ab5b34af9f1cc0adf05a11ac62b1083f8b3a2b46f0f03c |
| Ultrawide | 1440 | 2605 | 11 | 17003203686 | 9ac8ef02e0341636a5100d089cf76be729194fde90046c06115b71c61b5b2fa0 |
| Dark | 900 | 2668 | 20 | 17004057389 | c3e84a71966c9fc2b9bcc03d3318cb33db8973a3c2044e8d95083b6f5cdb39b8 |

## Inspeção efetiva
Foram inspecionadas as primeiras capturas de finance nos cinco perfis, a distribuição desktop (002) e os cards e início da distribuição no mobile (002). Não se declara inspeção integral de todas as 104 imagens. A fixture filled é sintética: Mulhouse, 70 dias, dois adultos, 10 dias Itália/60 base; não é roteiro privado. Subtotal R$74.715,48 inclui reserva geral de R$5.000; card "Despesas sem reserva" R$69.715,48, caução do relatório R$3.150. A proposta italiana ainda não está definida e seu custo não integra o subtotal; aviso material grande e visível. O expander "Quanto reservar para a viagem?" está fechado. No mobile, três cards secundários se empilham e a distribuição aparece abaixo da primeira dobra. Desktop já apresenta barras, estados, deduções e botões por categoria; há referência histórica repetida por rubrica, explicitamente não comparável. Não criar novo gráfico. Reavaliar essas repetições apenas se B1 não resolver densidade; preservar acesso a elas.

## Contraste preexistente
Automação global verde não implica conformidade integral de contraste. Manifest finance sem achados de legibilidade, mas com 76 achados de contraste nos perfis claros e 260 no dark (contagens de diagnóstico, não número de defeitos independentes). Inspeção dark confirmou superfícies claras persistentes e textos nativos quase invisíveis: título Visão financeira 1,84:1, descrições/contexto e ressalva do subtotal 1,09:1, requisito 4,5:1 do instrumento. Não atribuir à UX153 nem declarar dark aprovado como experiência. B1 deve corrigir contraste dos elementos alterados e avisos materiais no escopo local; investigar origem e, se exigir reforma global, separar proposta e documentar bloqueio sem relaxar o gate. Não maquiar métricas ou trocar tema para passar.

## Decisão provisória
Priorizar recomendação indicativa, subtotal, aviso de cobertura e caixa/caução do mesmo envelope. Reaproveitar slot tardio existente e não calcular envelope duas vezes. Preservar aviso italiano quando bloqueado (não ocultar em disclosure). Não promover a faixa FIN04A a previsão de custo. Meta oficial omitida. Medir distribuição após B1; não automatizar B2/B3. Gate A ainda requer verificação dirigida do envelope aberto e outros estados, refinamento final e aceite explícito antes de alterar código produtivo. AppTest FIN04A e testes FIN09D existentes cobrem parte dos contraexemplos, mas ainda não foram reexecutados nesta revisão. Nenhuma mudança funcional realizada.
