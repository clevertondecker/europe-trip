# DATA52 — incremento inicial / baseline pendente (registro histórico)

Estado inicial preservado. Para o fechamento medido e ressalvas atuais, consultar [PR #421](https://github.com/clevertondecker/europe-trip/pull/421) e [correções do review](DATA52_FINAL_REVIEW_FIXES.md).

Main inicial c97d6e3d88002e1f091f3ca793abcffb82680a92. Nenhum PR DATA52 encontrado na busca inicial. Escopo: um draft, Strasbourg e Mulhouse, duas pessoas, 59 noites, sem alterar plano oficial. Fixture pública REC12 (13 destinos) preservada; janela sintética 19/09–17/11/2027. Não equiparar à tela privada de 15 destinos. Não confundir a janela histórica DATA51A (29/09–27/11) com a janela DATA52.

## Reaproveitamento
- DATA51C1: 55 admissões em 128 tentativas; 108 pares distintos; rodadas encerradas. Reutilizar ledger, não reabrir estratégias fracassadas automaticamente.
- DATA51C2A/C3: classes de esforço e comparação, não confirmação de bate-volta. Sem somar semânticas incompatíveis.
- DATA37/50B1A: GTFS e Transitous, agrupamento por corredor; validar datas, conexões, licenças e fontes. Acesso anterior à API e downloads teve falhas. Bus-first não está coberto pelo contrato multimodal retido.
- FIN06C2/LOG01D: referências direcionais, interseção econômica, sem adoção automática.
- DATA48A/FIN06C1: triagem imobiliária por prazo, ocupação, modalidade, identidade e preço; deduplicar REC06 e DATA26A. Não contar inventários sobrepostos como unidades líquidas.

## Auditoria inicial
```bash
python -m tools.audit_data52_finalists --format summary
python -m tools.audit_data52_finalists --format json
python -m tools.audit_data52_finalists --paris-mandatory --format summary
```
Usa produtores DATA51A/C1/C2A, REC08 e LOG01D. Relata inventários de moradia separados, não quantidade única de imóveis elegíveis. Fila de lacunas documentais deduplicada por par dirigido com histórico de tentativas e elegibilidade de catálogo (não autorização automática de coleta). A fila não cobre ainda todas as lacunas práticas/financeiras, que devem ser derivadas da baseline. Teste integrado imprime DATA52_BASELINE no CI normal. Nenhum novo dado produtivo; nenhuma consulta externa desta rodada. Checkout local indisponível por DNS; execução real depende da CI. Não declarar números medidos antes dos logs.

## Próximo gate
Verificar baseline no HEAD inicial, separar lacunas recuperáveis e bloqueadas, selecionar lote de maior valor. Primeiro priorizar retornos imperdíveis e úteis, incluindo fonte/contrato alternativo comprovado; depois tarifas da mesma cesta e moradia/rotina. Manter manifesto de tentativas DATA52 separado do histórico fechado DATA51C1. Não mergear.
