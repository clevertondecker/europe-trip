# DATA52 — revisão da coleta regional (09/12/2026)

Run 48387879180, jobs SNCF 148603222643 / Fluo 148603223205: sucesso. Arquivos JSON descompactados e examinados. Artefatos 16326769614 e 16327560031. SNCF hash 28bf847c768431c2c6e95df4287f307bfdaca6695df05d82769867db64c0a197; Fluo hash 16c45998ccf0a8f5d114101ea16b89f83a3620140c06f37de728af0cd9c0d994. Hashes de arquivos GTFS informados pelo coletor, não dos ZIPs dos artefatos. Dois feeds, 4 dias, 16 amostras selecionadas, 2 pares únicos encontrados de 6 pesquisados; 4 pares sem amostra integral. Não são 16 novas direções.

| Data | Obernai→Strasbourg (ambos) | Strasbourg→Mulhouse SNCF | Strasbourg→Mulhouse Fluo |
|---|---|---|---|
| 12/12 | 831659 16:31–17:00 | 9580 16:15–17:05 | 9580 16:15–17:09 |
| 13/12 | 831675 15:00–15:30 | 96227 16:21–17:14 | 96281 18:21–19:14 |
| 19/12 | 831659 16:29–16:57 | 96225 15:51–16:44 | 96225 15:51–16:46 |
| 20/12 | 831675 15:00–15:30 | 96227 16:21–17:14 | 96281 18:21–19:14 |

Obernai→Strasbourg: amostra sábado 12/12 admitida sob contrato explícito current_gtfs (dois formatos revisados, IDs de estação exatos, relógios/serviço/data, hash e artefatos). Corroboração adicional Trayn https://trayn.fr/train/831659/ L17–36 lista 12/12, Obernai intermediária 16:31 e Strasbourg terminus 17:00. Não confundir ausência no dia 09/12 com ausência sábado. Outra ficha 831675 limita calendário a 12/12, não confirma domingo 13/12. Três publicações com origem comum SNCF. Não atribuir independência. Ganho esperado +1, sujeito à CI.

Strasbourg→Mulhouse: não promover amostras discordantes ou de serviços distintos. SNCF Connect página aberta 10/12; Trayn 96227 página aberta com circulação 08/12, não combinar. Novo scan retém todas as opções diretas da janela para cruzar serviços exatos, sem escolher menor de cada feed. Riquewihr/Haut-Koenigsbourg: ambos mapeados, sem candidato integral; 7 links rail→bus retidos, não inverter. Exportar regras de transferência e diagnóstico de linhas 500/816 para revisão antes de qualquer alteração de contrato.

CI anterior e9e3699: todos os shards, checks, agregador, Visual QA comparison e benchmark aprovados; nenhuma promoção automática. Novo HEAD precisa de validação. Permanecem preços, moradia e rotina pendentes. Não mergear.
