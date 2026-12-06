# DATA50B2 — Cobertura mínima por cidade-base

Objetivo: Esch-sur-Alzette, Namur, Arlon, Liège e Trier. A captura de tela apresenta respectivamente 2, 4, 5, 5, 5 referências de 14 elegíveis (21/70). Meta proposta: 8/14 cada, +19 se o recorte permanecer idêntico. Os 14 IDs não aparecem na captura; não presumir que são os 13 destinos do exemplo REC12. Não persistir lista privada. Reproduzir com --destinations apenas IDs explicitamente fornecidos; enquanto isso auditar catálogo e exemplo público separadamente.

1. Usar DATA24/UX132/UX133A para inventário de lacunas e distinguir tempo documental, tempo utilizável REC10 e opção integral. Nenhuma mudança de regra, denominador, ranking ou dados produtivos nesta etapa.
2. Priorizar pares obrigatórios pendentes e evidência já anexada. Revisar fontes CFL, SNCB, DB, SNCF e SBB; agrupar por destino/corredor. Investigar primeiro conexões Esch–Luxembourg, Arlon–Luxembourg, Namur/Liège–Bruxelles e Trier–Luxembourg/Koblenz, sem assumir duração ou serviço.
3. Reutilizar coletores DATA37/40C/50B1 e contratos REC06, sem novo coletor. Consultar horários completos datados; verificar identidade de estação, calendário, espera, modo, procedência e licença. Não somar mínimos, inferir retorno ou operação 2027. Transitous manual somente como pista.
4. Registrar admissões e rejeições com evidência e referência anterior. Testar delta exato por par, paridade com tela e REC10, ausência de perdas e mudanças fora do escopo. Manter modos integrais separados de ferrovia.
5. Meta de 57,1% é alvo de pesquisa, não gate que autoriza fabricação. Parar por rendimento decrescente documentado. CI e revisão antes de merge; não declarar ganho antes de validação.

Comando: python -m tools.data50b2_coverage_audit (catálogo e exemplo REC12); opcional --destinations ID1 ID2 ... para reproduzir recorte explícito. Saída DATA50B2_BASELINE na CI. Não escreve arquivos privados nem consulta rede.


Review: manter URL selecionada, URL REC06 anexada e fonte integral em campos separados; marcar disputa e estado canônico de pendência mesmo quando houver tempo documental. Denominador zero é N/A. Recorte explícito somente em execução local, não em logs públicos; relatório falha se matriz incompleta. Testar esses casos sem modificar dados reais.
