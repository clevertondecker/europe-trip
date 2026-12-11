# Nossa Europa 2027 — Streamlit + Drive

Aplicativo pessoal para planejar a lua de mel Itália → França, escolher uma cidade-base para trabalho remoto, organizar passeios e comparar custos. Os documentos oficiais continuam no Google Drive; pesquisa versionada, hipóteses e decisões privadas têm responsabilidades distintas.

Consulte o [índice vigente e histórico](docs/INDEX_VIGENTE_HISTORICO.md) para contratos e mapa de domínios. Os registros de 2026 não garantem horários, preços ou disponibilidade em 2027.

A pesquisa logística segue a [política de conectividade habitual e restrições temporárias](docs/POLITICA_CONECTIVIDADE_HABITUAL.md): obras pontuais fora da viagem não vetam a conectividade estrutural; horários e restrições das datas reais serão verificados na execução.

## Navegação vigente

| Área | Atividades públicas | Finalidade |
|---|---|---|
| Explorar | Descobrir · Minha lista · Comparar bases · Cobertura dos dados · Mapa | Conhecer destinos, selecionar interesses e investigar alternativas sem alterar o plano oficial |
| Planejar | Visão geral · Meus destinos · Organizar | Escolher e organizar visitas, revisar o plano |
| Orçamento | Visão financeira · Simulações | Revisar estimativas, cotações, hipóteses e orçamento |

A navegação anterior permanece acessível em **Fontes e ferramentas**, para compatibilidade. Os rótulos públicos são definidos em `ux64_navigation_model.py`; o roteador legado está em `ux_navigation.py`.

- Compare cidades pelo escopo de destinos selecionado; uma sugestão ou cidade exploratória não é uma decisão oficial.
- A cobertura dos dados (UX133A) distingue diagnóstico e pendências, com recortes próprios de cidades-base, transporte e atrações. Cobertura documental não equivale à suficiência para decisão, qualidade ou viabilidade. Tempo ferroviário de ida não comprova retorno, última milha, janela da atração ou passeio realizável.
- No orçamento, diferencie estimativas, referências, cotações e compromissos. Valores desconhecidos não equivalem a zero, caução não é automaticamente despesa, e simular não significa contratar.
- O `TripPlan` é o plano oficial da aplicação; mudanças exigem ação explícita. O salvamento privado está disponível na barra lateral. Estudos, cotações e backup têm contratos próprios; o aplicativo não confirma reservas ou pagamentos.

## O que sincroniza

| Informação | Fonte | Tipo |
|---|---|---|
| Decisões (acesso anterior) | 01_ESTADO_ATUAL (Google Doc) | Leitura Drive, até 5 min de cache |
| Pendências (acesso anterior) | 03_PENDENCIAS (Google Doc) | Leitura Drive, até 5 min de cache |
| Orçamento e cenários | 03 PREMISSAS do XLSM, validando 02 ORÇAMENTO | Recalcula a partir das premissas, até 5 min |
| Roteiro | 04 ROTEIRO E TRABALHO do XLSM | Leitura Drive, até 5 min |
| Mapa | Catálogo geográfico local; status da cidade-base D-004 do Doc | Híbrido; cidades não são reservas |

Em cada seção aparece a origem, data da fonte e/ou aviso de fallback. Simulações **não são cotações reais para 2027**. A sincronização com os documentos do Drive é *somente leitura*; a persistência privada do plano é um fluxo separado.

## Ativar no Streamlit Community Cloud (uma vez)

1. Acesse seu app no [Streamlit Cloud](https://share.streamlit.io/), abra **Settings → Secrets** (ou **App settings → Secrets**).
2. Crie uma conta de serviço em [Google Cloud Console](https://console.cloud.google.com/), ative a **Google Drive API** no projeto e crie uma chave JSON dessa conta de serviço, se esse for o método de credenciais que você escolher. Proteja essa chave e **não a envie ao chat nem ao GitHub**.
3. No Drive, compartilhe como **Leitor** com o e-mail `client_email` da conta de serviço **somente** estes arquivos:
   - [Estado atual](https://docs.google.com/document/d/12O55HyOZsyv68qntsZbbVAeiw4tQnKrpG61i2_kZJBo/edit)
   - [Pendências](https://docs.google.com/document/d/1kFvDkGO8tGXoVGcBMisntyoVGZNTDHwUT7Me7vVH1pY/edit)
   - [Modelo financeiro XLSM](https://drive.google.com/file/d/1LeTrUWLLzIe_mZS26gMt_KMnnX4jelZ4/view)
4. No painel de Secrets do Streamlit, crie a seção TOML `[gcp_service_account]` com os campos do JSON (`type`, `project_id`, `private_key_id`, `private_key`, `client_email`, `client_id`, `auth_uri`, `token_uri`, etc.). O campo `private_key` deve preservar os caracteres de quebra de linha `\n` conforme TOML. **Nunca cole Secrets em arquivos versionados.**
5. Salve, reinicie/reimplante o app, abra **Nossa Europa 2027** e use **Atualizar dados do Drive**. Confira os indicadores de origem (Drive versus snapshot) na barra lateral.

Para revogar acesso, remova a permissão da conta de serviço nos três arquivos e revogue a chave no Google Cloud. Configurar a integração da conta do Google com ChatGPT **não** dá automaticamente acesso à aplicação Streamlit.

## Falhas seguras

- Se não houver credenciais, exibe o snapshot local versionado, com a data indicada na interface.
- Se uma fonte falhar, preserva somente aquela parte no snapshot e exibe aviso específico.
- Se o cache do Excel divergir do cálculo reproduzido a partir das premissas, exibe alerta de divergência; não usa a cópia antiga como verdade.
- Se mudar a estrutura da planilha ou as datas fixas, bloqueia a atualização financeira até revisão.
- Alterações em layout e código ainda exigem commit no GitHub; mudanças nos documentos oficiais refletirão automaticamente após o cache de leitura.

**Segurança:** verifique tanto a visibilidade do repositório GitHub quanto a do app Streamlit; mesmo em repositórios privados, apps podem ser compartilhados separadamente.

## Testar

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
python tools/validate_research_data.py
python tools/audit_root_module_reachability.py
streamlit run app.py
```

O script usa apenas Python padrão para inspecionar o ZIP/OOXML do XLSM e o Google Drive API para buscar os arquivos. Ele nunca grava no XLSM.

A CI verifica compilação, contratos de pesquisa, alcance de módulos raiz e suíte de testes. Streamlit AppTest não substitui testes visuais em navegador desktop/mobile, nem a verificação de GCS real em ambiente autorizado.

## Documentação e histórico

- [Índice documental e mapa dos domínios](docs/INDEX_VIGENTE_HISTORICO.md).
- [Histórico de implementação e relatórios arquivados](docs/archive/README.md#histórico-de-implementação-novembro-de-2026).
- [Relatório do workspace anterior](RELATORIO_REDESIGN_WORKSPACE_ROTEIRO_2027.md), para referência histórica.
