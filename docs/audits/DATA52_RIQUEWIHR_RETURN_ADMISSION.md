# DATA52 — retorno regional Riquewihr

Fonte: [Fluo Grand Est](https://transport.data.gouv.fr/resources/83634), execução [48393597313](https://github.com/clevertondecker/europe-trip/actions/runs/48393597313), artefato 16330002497. Captura 2026-12-09, hash GTFS 16c45998ccf0a8f5d114101ea16b89f83a3620140c06f37de728af0cd9c0d994. Quatro amostras de sábado/domingo; admitimos apenas a de 20/12/2026, com extração dos registros originais.

- Linha 816, Riquewihr Poste 17:43 → Colmar Gare SNCF 18:10. Tipo 204 regional coach, embarque e desembarque permitidos.
- TER 20103, Colmar 18:31 → Mulhouse 18:51 (68 min totais, 21 min de troca).
- TER 96236, Colmar 18:36 → Strasbourg 19:09 (86 min totais, 26 min de troca).
- Exceções de calendário positivas para os três serviços; nenhum template de frequência; mesma estação-pai ST:139982 e regra direcionada tipo 0; mínimo de 20 min editorial, não publicado como garantia pelo operador.

A extensão REC11D é restrita aos dois retornos da linha 816, IDs exatos e evidência retida separadamente. Não muda admissões anteriores, não presume caminho inverso e não modifica preços ou ranking. Haut-Koenigsbourg continua pendente: ligação da plataforma da linha 500 não foi comprovada. Nenhum horário, conexão ou tarifa de 2027 é confirmado. O ganho de cobertura no produtor deve ser medido pela CI, não inferido da inserção.
