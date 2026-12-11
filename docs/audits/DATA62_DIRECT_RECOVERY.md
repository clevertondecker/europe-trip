# DATA62 — recuperação de pendências

Baseline DATA61A mergeado 0fa98e88fdf29f51efe5817ce7aa4becba4d2da4, artefato 16559591276 (after.json SHA256 ec1f7c53afcfd386e577af6e19c5e507e2383b9c77981185ae49cdab60e35fb8). Conferência direta: 26 trajetos físicos, 34 lacunas direcionais, 997 idas, 677 retornos, 549 bilaterais, 1972 elegíveis, 524 registros. Plano data62_pair_plan.json. Nenhuma consulta Transitous nova.

## A/B — Contrato e reuso
Releitura dos 6 extratos DATA61 (run 48846180667). SNCF e Swiss SKI publicam TER 839941 Épernay 18:02→Reims 18:36, TGV 2743 Paris Est 15:28→Reims 16:14, ambos 20/12/2026. IDs, calendário, permissões e clocks originais confrontados. SNCF e SKI nomeiam a SNCF como operadora; a publicação suíça recebe/integra horários de operadoras, ver https://opentransportdata.swiss/en/cookbook/big-picture/ e https://www.sbb.ch/en/help-and-contact/products-services/timetable.html. Classificação conservadora de mesmo operador, não independência. A identidade Paris-Est/Paris Est é vínculo explícito entre IDs e coordenadas; não entre estações de Paris. Beaune→Dijon tem clocks iguais porém serviço SNCF 17762 vs Swiss 21662; não admitir como mesmo serviço. Freiburg→Offenburg clocks coincidem em Swiss e DELFI regional, porém número comercial DELFI ausente; não deduzir igualdade. Demais fontes e datas a revisar.

Novo registro de validação exata rec06_data62_direct.py, com reuso do validator de captura e contrato histórico source_crosscheck. Testes positivos e negativos, sem ampliar aliases genéricos nem dispensar segunda fonte. Nesta fase, 2 referências propostas, ainda não integradas ao catálogo; validar primeiro.

## C/D — coleta complementar
tools/data62_direct_scan.py: um download por feed, 24 pares ainda em pesquisa, todos os diretos 06–22h (não apenas a opção mais rápida por papel), domingos 20/12/2026 e 10/01/2027 quando cobertos pelo calendário. 4 pares selecionados também admitem busca de composição real quando não houver direto no feed. Preservar raw rows, identificadores, hashes, datas e distinguir evidência candidata de admissão. Fluo usa URL oficial e registra novo SHA; não presume identidade com captura anterior. Não modificar datas dos scanners históricos nem vetar Kehl por evento temporário. Fontes oficiais primeiro, sem Transitous. Resultados, validação, revisão e impacto pendentes.

## Primeira incorporação — medida, não previsão
Run 48860513713: sete feeds concluídos, 1.013 observações diretas e oito composições candidatas (contagens brutas por feed/data/stop; não frequência nem rotas únicas). 22/24 pares com algum candidato; 2/26 previamente reaproveitados. Alemanha regional e longo curso fixados não cobrem 10/01/2027; os outros feeds pesquisados conforme calendário. Ghent→Lille e Saverne→Lörrach sem candidato integral na busca limitada, não ausência de serviço. Sete artefatos: SNCF 16561243752, Swiss 16561444095, German long 16561259642, German regional 16561049991, CFL 16562674115, SNCB 16561694322, Fluo 16562654394.

Quatro serviços diretos exatos, todos 20/12/2026:
- Beaune→Dijon TER 17762 16:56–17:14, 18 min (SNCF/SKI; busca de todos os diretos resolveu a divergência inicial; Dijon IDs explícitos, diferença de coordenadas ~101 m, tolerância local de 150 m, não global).
- Épernay→Reims TER 839941 18:02–18:36, 34 min (SNCF/SKI, reuso DATA61).
- Paris Est→Reims TGV 2743 15:28–16:14, 46 min (SNCF/SKI, reuso DATA61).
- Saverne→Nancy TER 835050 18:49–19:48, 59 min (SNCF/Fluo; 6 coincidências exatas no domingo alvo, outras 6 em janeiro; não misturar datas). A escolha da amostra vespertina não prova janela de ida e volta.

Todas são duas publicações de horários do mesmo operador, sem independência operacional. Replay 48861502035: 8 capturas, 5 extratos, testes focados aprovados. Registro e contrato de admissão vinculam serviço, calendário, trip, estações e clocks; não há admissão por nome de cidade ou igualdade de duração. Catálogo append-only 524→528, baseline preservada integralmente. Medição real 48861831546: 997→998 idas, 677→681 retornos, 549→554 bilaterais, 1972 elegíveis, zero regressões. Não afirmar disponibilidade da viagem de 2027.

## Próxima etapa em revisão
Dois candidatos compostos nominais: Freiburg→Kehl 125 min, via Achern, espera 45 min; Stuttgart→Baden-Baden 105 min, via Karlsruhe-Durlach, espera 21 min (alternativa regional real, não direto; segmento RB45 termina antes do corredor Kehl). Capturas e testes adicionados ao draft, replay integral pendente antes da admissão. Aplicação DATA61A: anotação explícita de interdição temporária para Kehl, não afirmar circulação naquele dia. Sem nova chamada Transitous. Permanecem pendências de identificação/corroboracão dos demais serviços diretos, incluindo Karlsruhe/Baden-Baden→Kehl; as 1.013 observações não autorizam promoção automática. Review formal e CI integral pendentes.

## Admissão composta
Replay 48862306681 aprovado (8 capturas diretas, 4 compostas, 7 extratos no total; regras de transferência e linhas retidas verificadas). As duas composições foram incorporadas ao catálogo da branch, 528→530, preservando 524 originais e os quatro diretos. Freiburg→Kehl 125 min nominal; Stuttgart→Baden-Baden 105 min via Karlsruhe-Durlach, horário vespertino e alternativa regional, não mínimo. Testes do catálogo e projeção final em execução, sem presumir ganhos antes da medição. Restam 20 trajetos físicos a revisar; a coleta de sete feeds terminou, pesquisa complementar ainda não concluída.
