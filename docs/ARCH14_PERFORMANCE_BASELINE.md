# ARCH 1.4 — Performance baseada em medição

> **Histórico:** ARCH-A removeu o adaptador `arch14_macro_coverage_cache.py` e seus quatro testes específicos após comprovar ausência de consumidores produtivos e de finalidade diagnóstica independente. A implementação original está preservada no [commit 12f3fa4](https://github.com/clevertondecker/europe-trip/blob/12f3fa452fb5d7806cd9854c102a5a24764f2352/arch14_macro_coverage_cache.py). As instruções e medições abaixo descrevem exclusivamente o mecanismo antigo; não se aplicam à UX133A.

A tela `Explorar → Comparar → Pesos das 30 cidades` construía as métricas
macro do DQ3.2 a cada rerun do Streamlit, carregando repetidamente fontes e
fazendo o join completo entre 30 cidades e destinos. Criamos um adaptador
`arch14_macro_coverage_cache.py` que lê os datasets uma vez por lote de
cidades e guarda **apenas** uma tabela determinística de pesquisa no
`st.cache_data(ttl=300)`. O cache não recebe `TripPlan`, credenciais,
estados de autenticação, seleções privadas ou mutações de sessão.

A mesma interface mantém as colunas e os valores anteriores. A chave do
cache é uma tupla ordenada dos IDs das cidades, de forma que filtro de 12
finalistas e lista das 30 cidades são entradas distintas. O TTL de 300s
limita desatualização quando os dados locais forem recarregados; o deploy
de código invalida a função no Streamlit.

Teste de paridade compara as 30 cidades, ordem/filtro e independência das
respostas cacheadas. Há medição simples com `perf_counter()` sem limiar
de velocidade frágil ao ambiente de CI. **Não afirmamos ganho porcentual**
sem observabilidade em runtime.

Sem exclusão de código legado, alterações em dados, TripPlan, CSS,
rede, login ou deploy. Investigação de outros gargalos (mapas, fluxo
Drive, cache de índices) fica para um pacote posterior com métricas.


## Invalidação e medições

`st.cache_data(ttl=300)` expira automaticamente cada resultado aproximadamente 300 segundos depois de criado. Além disso, a chave inclui a tupla ordenada de cidades; alterações nessa entrada obtêm outro valor. `cached_macro_coverage_rows.clear()` força invalidação manual (testada). Após um novo deploy de código, o cache de função pode ser invalidado; **não depende disso como única garantia**. A ausência de mudanças no código não invalida imediatamente um arquivo JSON alterado em disco antes do TTL; esse é um limite explícito do contrato.

O teste `test_cache_cold_warm_and_explicit_invalidation` emite `ARCH14_CACHE_BENCHMARK` com três durações em milissegundos para as 30 cidades (cache frio, cache quente e após `clear`). São amostras de CI, não latência em produção nem SLA. Registrar os valores verificados no relatório após o CI.

## Medição observada em CI — 30 cidades, 17/11/2026

Execução do teste `test_cache_cold_warm_and_explicit_invalidation`
na pipeline GitHub Actions do PR #98:

| Execução | Duração observada |
|---|---:|
| Cache frio | **92,301 ms** |
| Cache quente (mesma chave) | **0,248 ms** |
| Após invalidação manual com `.clear()` | **90,808 ms** |

São **três medições pontuais** no ambiente do GitHub Actions, sem
repetições estatísticas e sem comparação com tráfego real. Não constituem
SLA ou promessa de ganho de velocidade para todas as telas.

Para invalidar: aguardar TTL de 300 segundos, mudar a tupla de IDs das
cidades ou chamar `cached_macro_coverage_rows.clear()`. Dados de
fontes alterados fora do deploy podem ficar até o TTL no cache.

## Medições históricas adicionais (04/12/2026)

| CI | Frio (ms) | Quente (ms) | Após clear (ms) |
|---|---:|---:|---:|
| [Main 12f3fa4](https://github.com/clevertondecker/europe-trip/actions/runs/47252740371) | 195,463 | 0,303 | 271,117 |
| [Primeiro HEAD ARCH-A](https://github.com/clevertondecker/europe-trip/actions/runs/47343986390) | 118,803 | 0,252 | 217,175 |

O benchmark foi mantido como evidência histórica, não como código sem consumidor. Nenhuma destas amostras mede reruns de produção ou justifica novo cache.
