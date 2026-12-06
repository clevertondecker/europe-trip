# DATA50B1A — Lote manual Transitous 01

Recebidos em 06/12/2026 três arquivos completos, fornecidos pelo usuário após as consultas locais do plano DATA50B1A. Parâmetros informados no comando: 20/12/2026 07:00 CET, numItineraries=5, minTransferTime=15, realtimeMode=OFF. requestParameters vazio nas três respostas: os parâmetros não são confirmados pelo próprio JSON. Origens e destino conferidos com o comando. Foram retornados 5+6+5=16 itinerários (12 ferroviários com caminhadas, 4 com ônibus/bonde). Todos os trechos motorizados estão marcados scheduled=true, realTime=false e cancelled=false. Isso não confirma operação. Horários convertidos de UTC para CET (+01). Não armazenar geometria nem identificador opaco de itinerário. Sem chamadas à API pelo aplicativo; fonte agregadora https://transitous.org/ ; atribuição dos feeds https://transitous.org/sources/ ; política https://transitous.org/api/. Licenças específicas e replay dos arquivos fonte pendentes; as referências de linhas abaixo são declarações do roteador, não arquivos originais inspecionados.

## Proveniência dos arquivos
| Arquivo | Bytes | SHA-256 |
|---|---:|---|
| transitous-dijon-interlaken.json | 352487 | 10036e13a4473b74f16453a45ee5baa301fa939244069d3716e50af60be6fbab |
| transitous-nancy-interlaken.json | 499078 | ebb08d0e5a87d83f544ab5021893a5024caa1857fcafb2d75be4322fc8fe68b8 |
| transitous-trier-interlaken.json | 500657 | 11a1452e6fe2f49141df4602da68afef6f6ff44a1b6d695bb71e77463fd53234 |

Origem/destino coordenadas: Dijon 47.32337,5.027208; Nancy 48.68953,6.17466; Trier 49.75694,6.65194; Interlaken Ost 46.690424,7.869029.

## Inventário completo das alternativas (índice 1-based da resposta)
| Base | Opção | CET início–fim com acesso | Min total | Trocas | Modo |
|---|---:|---|---:|---:|---|
| Dijon | 1 | 08:08–14:59 | 411 | 4 | trem + ônibus |
| Dijon | 2 | 09:30–15:01 | 331 | 2 | trem |
| Dijon | 3 | 10:06–15:31 | 325 | 2 | trem |
| Dijon | 4 | 10:06–15:01 | 295 | 3 | trem |
| Dijon | 5 | 11:59–16:01 | 242 | 1 | trem |
| Nancy | 1 | 07:45–14:01 | 376 | 2 | trem + FlixBus |
| Nancy | 2 | 08:11–15:31 | 440 | 2 | trem |
| Nancy | 3 | 08:11–15:01 | 410 | 3 | trem |
| Nancy | 4 | 09:39–16:01 | 382 | 3 | trem + bonde |
| Nancy | 5 | 10:54–17:30 | 396 | 2 | trem |
| Nancy | 6 | 10:54–17:02 | 368 | 3 | trem |
| Trier | 1 | 07:31–15:31 | 480 | 2 | trem |
| Trier | 2 | 07:35–16:01 | 506 | 5 | trem + ônibus + bonde |
| Trier | 3 | 08:31–16:12 | 461 | 1 | trem |
| Trier | 4 | 09:31–17:30 | 479 | 3 | trem |
| Trier | 5 | 09:35–18:02 | 507 | 3 | trem |

## Candidatos selecionados: menor tempo ferroviário entre estações dentre as opções retornadas
Não são mínimos publicados, amostras representativas ou garantias de 2027. Nenhum retorno pesquisado. Não confundir acessos START/END com estações. As caminhadas internas modeladas de 15 min integram o intervalo entre chegada e próxima partida, não somar novamente.

### Dijon, opção 5
Dijon 12:00 → Basel SBB 13:26 TGV Lyria 9211, SNCF VOYAGEURS, trip 20261220_10:22_fr-horaires-sncf_FR:ServiceJourney::SN9211FERRE_12761814, fr_horaires-sncf.netex.zip/sncf_netexfr_20261204_2122.xml:637395236:637395236. IDs fr-horaires-sncf_FR::LMU:93754dd0-cb0a-11e8-8bfa-f784c1c7c611: → fr-horaires-sncf_FR::LMU:a25be970-337a-11e9-b154-294c36c22c4f:.
Basel SBB 13:58 → Interlaken Ost 15:59 ICE 279, SBB, trip 20261220_06:42_ch-opentransportdataswiss27_.ojp-91-3-Y.1.TA.6.j27, ch_opentransportdataswiss27.gtfs.zip/stop_times.txt:5884:5894. IDs ch-opentransportdataswiss27_ch:1:sloid:10:2:4 → ch-opentransportdataswiss27_ch:1:sloid:7492:0:581416. Intervalo 32 min, caminhada 226 m/15 min; 17 min de folga modelada. Acesso inicial 1 min, final 2 min. Total entre estações 239 min.
DATA50B1 obteve outra amostra crossfeed de 238 min a Ost; não é reprodução exata (serviços diferentes). TGV Lyria https://www.tgv-lyria.com/fr/en/destination/train-route/dijon-switzerland?booking_modal=open lista TGV 9211 às 12:00, duração 1h25 para Basel (difere um minuto da amostra); https://www.sncf-connect.com/en-en/train/timetables/dijon/basel apresenta tabela de 07/12, não 20/12. https://www.thetrainline.com/de-ch/bahn-fahrplan/basel-sbb-nach-interlaken-ost mostra 13:58–15:59 direto, data exata não estabelecida pela consulta. Apoio parcial, não confirmação integral.

### Nancy, opção 6
Nancy 10:55 → Strasbourg 11:59 OUIGO 7697, SNCF VOYAGEURS, trip 20261220_09:11_fr-horaires-sncf_FR:ServiceJourney::SN7697FERRE_12785124, fr_horaires-sncf.netex.zip/sncf_netexfr_20261204_2122.xml:434360659:434360659. IDs fr-horaires-sncf_FR::LMU:a1c84bd0-cb0a-11e8-8bfa-f784c1c7c611: → fr-horaires-sncf_FR::LMU:6a30e1a0-cb0a-11e8-8bfa-f784c1c7c611:.
Strasbourg 12:51 → Basel SBB 14:08 TER (sem número comercial), SBB, trip 20261220_12:51_ch-opentransportdataswiss27_.ojp-91-ED-Y.1.TA.33.j27, ch_opentransportdataswiss27.gtfs.zip/stop_times.txt:48264:48266. IDs ch-opentransportdataswiss27_8721202 → ch-opentransportdataswiss27_ch:1:sloid:10:21:31.
Basel SBB 14:30 → Bern 15:26 IC6, SBB, trip 20261220_14:30_ch-opentransportdataswiss27_.ojp-91-6-H.1.TA.65.j27, ch_opentransportdataswiss27.gtfs.zip/stop_times.txt:4410:4416. IDs ch-opentransportdataswiss27_ch:1:sloid:10:4:7 → ch-opentransportdataswiss27_ch:1:sloid:7000:4:7.
Bern 16:04 → Interlaken Ost 16:59 IC81, SBB, trip 20261220_13:47_ch-opentransportdataswiss27_.ojp-91-81-A.1.TA.23.j27, ch_opentransportdataswiss27.gtfs.zip/stop_times.txt:6509:6520. IDs ch-opentransportdataswiss27_ch:1:sloid:7000:4:8 → ch-opentransportdataswiss27_ch:1:sloid:7492:0:460848. Intervalos 52/22/38 min, caminhadas 425/532/12 m, 15 min cada; acessos 1/3 min. Total entre estações 364 min. 
A amostra não reproduz DATA26C 290 min (resumo não reproduzido) nem a composição adiada de 296 min para West em outra data. Trainline https://www.thetrainline.com/train-times/nancy-to-strasbourg mostra 10:55–11:59 para 15/12, não 20/12. SNCF https://www.sncf-connect.com/train/horaires/nancy/strasbourg mostra 07/12. Pendência de precedência permanece; nenhuma alteração de política autorizada.

### Trier, opção 3
Trier, Hauptbahnhof 08:33 → Mannheim, Hauptbahnhof 11:21 RE1 (4102), SÜWEX, trip 20261220_07:06_de-DELFI_3505998101, de_DELFI.gtfs.zip/stop_times.txt:56519383:56519405. IDs de-DELFI_de:07211:1318 → de-DELFI_de:08222:2417:8:10.
Mannheim, Hauptbahnhof 11:37 → Interlaken Ost 15:59 ICE 279, DB Fernverkehr AG, trip 20261220_06:31_de-DELFI_3506040368, de_DELFI.gtfs.zip/stop_times.txt:55758716:55758730. IDs de-DELFI_de:08222:2417:5:4 → de-DELFI_ch:1:sloid:7492. Mesmo parentId Mannheim de-DELFI_de:08222:2417_G. Intervalo 16 min, caminhada 79 m/15 min, sobra modelada 1 min. Acesso inicial 2 min e final 13 min (882 m, posição do stopId DELFI não equivalente à geometria suíça). Total entre estações 446 min. Não promover como rota operacional robusta. Alternativa 1: 475 min entre estações, duas trocas Mannheim/Basel com esperas 16/43 min; opção mais longa, mesma restrição em Mannheim.
SNCF Connect https://www.sncf-connect.com/de-de/bahn/abfahrtszeiten/trier/mannheim mostra 08:33–11:21 em 07/12. Deutsche Bahn https://www.bahn.de/reisen/view/verbindung/trier/mannheim.shtml mostra 16/12, não 20/12. A antiga referência Trainline de 422 min em 10/11 não é reproduzida por esta amostra.

## Decisão
Recebimento e extração concluídos: três novos pares candidatos, além do Baden-Baden previamente retido no DATA50B1. O conjunto contém evidência concreta de serviços e estações, porém não confirma o itinerário completo em fonte oficial para a mesma data, nem satisfaz por si só o contrato de composição REC06. Não alterar dados produtivos ainda. 272/340 (80%) permanece baseline reportada; zero novas admissões. Priorizar replay/revisão de Dijon, que tem rota simples e crossfeed anterior, e diagnóstico restrito de Nancy. Reavaliar Trier como candidato de baixa conveniência logística, sem excluir a cidade com base em uma amostra. Não solicitar repetição dos três JSONs. Antes de novas consultas, verificar os resultados sob os contratos vigentes e licenças.

## Rodada 2 — revisão de fontes oficiais e diagnóstico de precedência (06/12/2026)
- **Dijon:** TGV Lyria, página de horários https://www.tgv-lyria.com/fr/en/booking/timetables-and-fares/timetables, aponta PDF oficial https://www.tgv-lyria.com/sites/default/files/2026-10/LYRIA-TIMETABLES-131226_310327.pdf (13/12/2026 a 31/03/2027, página 2, conferência visual). Coluna 9211: Dijon 12:00, Basel 13:26, diário; nota 6 altera serviço em dias úteis de 8–25/03, não em 20/12. Confirma exatamente o primeiro trecho do JSON na janela consultada. Coluna 9213: 14:01–15:26, diário, confirma também o primeiro trecho do candidato anterior DATA50B1. A tabela SNCF de segunda 07/12 https://www.sncf-connect.com/train/horaires/dijon/bale, linhas 44–47/57–61, é de período anterior: 9211 12:01–13:23, 9213 14:01–15:26. Não misturar calendários.
- **Basel–Interlaken:** projeto de grade suíça 2027 https://widgets.oev-info.ch/publikation/entwurfsfpl/500.pdf página 4 conferida visualmente: ICE 279 Basel SBB 13:58, Bern 14:56, destino Interlaken Ost. É projeto, não grade anual final; seção 310 do projeto não acessível nesta consulta. A grade anual 2026 não pode confirmar 20/12 após mudança anual. A chegada 15:59 a Ost continua observação do JSON, não confirmação documental completa. O contrato atual de captura anual é restrito à edição revisada de 2026 e à cadeia de estações validada; não promover projeto ou misturar calendários. Próximo alvo é a tabela final de 2027 ou opção direta datada da operadora.
- **Nancy:** projeção DATA26C preenche display_min=290 e carrega selected_summary_reproduced=false; REC06 composto só substitui display ausente. A regra especial existente é de serviços datados exatos e corroboração de histórico divergente, não de composição sobre DATA26C. REC10 exclui o resumo não reproduzido, corretamente. Adicionado teste de diagnóstico tests/test_data50b1a_precedence.py: injeta registro adiado somente em overlay de teste (sem validação de admissão) e verifica que a célula mantém 290/Ost, revisão e exclusão, enquanto as qualificações das 34 bases e demais células permanecem iguais. CI deve confirmar. Uma futura reconciliação deve ser explícita, preservar histórico e separar Ost/West, sem limpar a revisão nem converter amostra em mínimo. Nenhum dado produtivo alterado nesta rodada; zero novos ganhos declarados.

## Rodada 3 — admissão Nancy em revisão
A composição de 07/12/2026 originalmente adiada no manifesto DATA50B1 foi reintegrada com as três capturas, ligação de estação e revisão anual originais. O mínimo DATA26C de 290 minutos a Ost permanece intacto na origem e na referência histórica da célula. A projeção aceita apenas a reconciliação explícita Nancy–Interlaken com o mesmo resumo disputado e a composição validada de 296 minutos a West; não altera REC10, não declara o mínimo reproduzido e não usa a composição em aritmética de mínimos. Teste de regressão revisado verifica delta de um par, nível C, paridade com comparação inline, preservação dos demais pares e rejeição de variantes inválidas. Ganho esperado 273/340 (80,29%), condicionado à CI. Dijon, Baden-Baden e Trier continuam candidatos, sem novas promoções.

## Rodada 4 — Dijon e revisão de Baden-Baden/Trier (06/12/2026)
- Dijon: opção alternativa de 07/12/2026, SNCF Connect https://www.sncf-connect.com/train/horaires/dijon/bale linhas 21–23/44–47, TGV Lyria 9211 12:01–13:23. Grade anual 2026 https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf p.4 e https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf p.4, legendas 500 pp.17–18/310 pp.12–13: ICE 279 Basel 13:58–Bern 14:56, Bern 15:04–West 15:53. Nota 58 de bicicleta não restringe o serviço. BLS confirma interrupção West–Ost https://www.bls.ch/de/unternehmen/medien/medienmitteilungen/2026/10-08-mm-bauarbeiten-interlaken. Espera 35 min, 232 min entre estações. Admissão proposta sob REC06 existente; 201 min histórico pendente preservado no manifesto data50b1a_dijon_admission_2026_12.json. Não é reprodução do JSON de 20/12 nem mínimo. Ganho projetado +1 condicionado à CI.
- Baden-Baden: DB https://www.bahn.de/reisen/view/verbindung/baden-baden/basel.shtml lista opções diretas de 14/12 (06:15–07:47, 18:15–19:47); TrainConnect https://trainconnect.co/routes/baden-baden-to-basel/ lista 07:16–08:47 em 15/12, não 20/12. Grade DB https://db.info/downloads/schedule/Regeltafel_371.pdf p.2 (visual) mostra ICE 271 06:14–Ost 09:59, segunda–sábado, mas obras BLS e mudança anual impedem uso como amostra de 20/12. SNCF https://www.sncf-connect.com/train/horaires/baden-baden/zurich apresenta trecho via Basel 07/12, não opção direta publicada do par de estações solicitado. Não promover a partir de horários intermediários ou datas misturadas; manter 246/252 min ferroviários West/Ost do JSON anterior como candidato.
- Trier: aviso DB https://db.info/en/trier-hbf/departure (resultado indexado, página dinâmica aberta não mostrou detalhes) e https://db.info/saarbruecken-hbf/abfahrt sinalizam obras Trier–Saarbrücken entre 15 e 20/12/2026, precisamente na data consultada. Não prova cancelamento do RE1 4102, mas impede tratá-lo como operacionalmente confirmado. Manter candidato de 446 min, sem promoção. Rever horário ajustado após atualização anunciada para 11/12. Nenhuma chamada adicional ao Transitous.
