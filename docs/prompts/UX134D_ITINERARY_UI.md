# UX134D — Meus roteiros, QA e rollout

## Pré-requisito

A/B/C aprovadas e testes verdes. Usar lifecycle único, status e contratos existentes; não criar segundo writer, lógica de calendário ou cálculo de orçamento.

## UX

- Sidebar compacta "Meus roteiros", nome do ativo e status, disponível em todas áreas públicas. Painel de gestão, não quarta área obrigatória. Listar nome, base se resumida, data de conteúdo confirmada, ativo/arquivado; metadata não prova save do conteúdo. Lista lazy, paginação, identidade por ID, sem download de todos arquivos.
- Criar nome/base válida: plano novo com decisões vazias, wishlist/favoritos globais disponíveis. Duplicar decisões aprovadas (datas, atrações, grupos, orçamento, Itália) com novo ID e rebind de A; não copiar estudos/propostas transitórias nem global profile. Se mudar base, sinalizar necessidade de reavaliar logística, não apagar datas/destinos sem ação.
- Renomear metadata privada; nomes iguais permitidos com ID curto/base para desambiguar. Abrir outro roteiro exige resolver editor pendente e alterações não salvas do plano de origem; perfil global tratado separadamente (não revertê-lo pela troca). Opções salvar e abrir / cancelar / descartar mudanças locais com confirmação; backup como saída. Falha mantém origem. Arquivar/restaurar reversível, não apagar; não arquivar ativo sem substituto selecionado ou criado. Se concorrência deixar todos arquivados, mostrar recuperação/criação explícita, não selecionar arquivado silenciosamente. 
- Status claro por roteiro e preferências da conta: quando ambos sujos, confirmação parcial explícita. "Tudo salvo" só se ambos confirmados. Autosave por sessão, default off, opt-in único, sem opção por roteiro; preservar segurança do save ao alternar. Login não é persistência. Sem bucket/owner, roteiro local e backup disponíveis. Sem publicar dados no GitHub; ferramenta avançada separada.
- Backup individual com nome seguro e ID, arquivo não criptografado, incluir perfil global apenas conforme contrato de A; recuperação por preview, opções de perfil explícitas. Expor legado/current.json como recuperação administrativa, sem reativar writer.
- Design system UX81/117; ações nativas acessíveis, sem excesso de botões/painéis, foco e feedback local. Preservar Explorar, Planejar e Orçamento e navegação legada.

## Testes e entrega

Cenário principal ponta a ponta: abrir A existente, duplicar B, alterar base/orçamento/visitas de B, adicionar interesse global, salvar, voltar A e verificar decisões originais e interesse comum, editar A, voltar B, abrir nova sessão e recuperar ambos. Renomear/arquivar/restaurar, verificar generation/metadata, erro concorrente, offline, cancelamento/descarte, import, logout; comparar fingerprints e JSON, não apenas UI. Confirmar status em todas as telas da matriz, UX127 orçamento, calendário, Itália e mapas. QA Streamlit real 1440/1024/768/390px, teclado, contraste e overflow; registrar capturas sintéticas e limitações; AppTest não equivale a QA visual.

Gate final: CI do HEAD exato (syntax, data contracts, arquitetura, suite unitária/AppTest), matriz de A com evidência de cada tela, migração e rollback comprovados em ambiente de teste, permissão GCS e ausência de outras instâncias com secrets de produção confirmadas pelo operador, revisão do procedimento Community Cloud, aprovação explícita para ativar flag e migrar. Não executar migração real no PR, não fazer merge automático. Se não houver acesso ao deployment/IAM/QA visual, declarar bloqueio e manter escrita nova off. Não mexer no suporte a Lille nesta etapa.
