# Revisão de aderência ao SDD

Revisão em 2026-12-14. Referência: `health-records-sdd.md` versão 1.0.

| Critério | Estado | Evidência ou lacuna |
| --- | --- | --- |
| AC01 | Parcial | Config Flow, banco e painel existem; instalação HACS e reload não foram validados ponta a ponta. |
| AC02 | Parcial | Sincronização usa unique_id do registro de entidade; atualização por evento existe. Casos de rename, remoção e unavailable não têm cobertura automatizada. |
| AC03 | Parcial | Fluxo real WebSocket de criar, editar, consultar e excluir registro com link passou no HA local. Formulário completo ainda precisa de teste no navegador. |
| AC04 | Parcial | Painel exige admin e comandos WebSocket conferem `is_admin`; falta teste com usuário não admin. |
| AC05 | Parcial | Seed, CRUD e arquivamento de categorias implementados; faltam testes completos de histórico e conflitos. |
| AC06 | Parcial | CRUD de campos, opções, arquivamento e validação de tipos implementados; preservar opções usadas e legado requer cobertura adicional. |
| AC07 | Parcial | Nove campos oftalmológicos iniciais e validações de eixo/distância existem; layout OD/OE específico falta. |
| AC08 | Parcial | Comando de gráficos e gráfico SVG por pessoa/categoria/campo numérico implementados; filtro de período na interface e teste visual faltam. |
| AC09 | Parcial | Busca, filtros por pessoa/categoria/tag/período e paginação implementados; falta teste de Unicode e combinações. |
| AC10 | Parcial | Sensores desabilitados por padrão, atualizados após mutação e adicionados para novas pessoas; falta teste de ciclo de vida no HA. |
| AC11 | Parcial | Exportação, validação, merge/replace e round-trip implementados; testes cobrem URL inválida e conflito de merge. Falta validação de falha parcial em instância HA. |
| AC12 | Parcial | Persistência e transação de registro têm teste; concorrência e migração destrutiva com backup ainda não. |
| AC13 | Parcial | Painel responsivo e sem CDN; textos principais pt/en e teste de montagem em Chrome headless existem. Tradução completa, teste visual e build Lit/TypeScript faltam. |
| AC14 | Parcial | Escape de HTML, links externos protegidos e validação de URL existem; testes de segurança faltam. |
| AC15 | Conforme | Funcionalidades excluídas do escopo V1 não estão presentes. |

## Lacunas estruturais principais

- O frontend é JavaScript nativo, enquanto o SDD especifica Lit/TypeScript compilado e cinco abas.
- A API WebSocket agora cobre CRUD de categorias, campos e tags, gráficos e importação/exportação; há necessidade de testes mais amplos de autorização e payloads.
- A listagem ainda retorna detalhes completos dos registros; o SDD pede dados mínimos na visão geral.
- O painel ainda precisa de tradução pt-BR/en completa, refinamento visual do editor de categorias/campos e testes em desktop/mobile.
- A API foi exercitada no HA local com autenticação de administrador, registro descartável, catálogo, gráfico e validação de backup; os objetos de teste foram removidos.
- O validador da skill falha porque `docs/local-home-assistant.md` omite uma senha da instância de desenvolvimento. O segredo não foi incluído no repositório.
