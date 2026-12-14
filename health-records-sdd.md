# Health Records — Software Design Document (SDD)

**Versão:** 1.0 | **Status:** aprovado para implementação funcional | **Destino:** agente de desenvolvimento

## 1. Objetivo

Criar uma custom integration para Home Assistant que centralize registros de saúde familiares, com histórico cronológico, categorias globais, referências externas, campos personalizados e gráficos. Não é um prontuário clínico profissional, não interpreta resultados nem oferece diagnósticos. Todos os dados permanecem locais, salvo navegação explícita do usuário para referências externas.

## 2. Escopo

- Descobrir automaticamente todas as entidades `person.*`, inclusive após instalação.
- Painel administrativo na sidebar, responsivo, com tema nativo e traduções pt-BR e en.
- CRUD de registros, categorias, campos personalizados e tags; busca, filtros, timeline familiar e individual.
- Referências externas com nome e URL, sem upload ou integração obrigatória com armazenamento externo.
- Template inicial de oftalmologia, gráficos de evolução numérica, dois sensores por pessoa.
- Importação/exportação integral em JSON, SQLite independente do Recorder.
- Exclusão definitiva de registros mediante confirmação, sem lixeira.

### 2.1 Backlog TODO

Lembretes, calendário, automações específicas de acompanhamento, comparação lado a lado de registros, upload de documentos, relatórios PDF e gerenciamento especializado de medicamentos. Não criar data de retorno no modelo V1. Compartilhamento/importação isolada de templates de categorias está fora do escopo.

## 3. Arquitetura

Python, `aiosqlite`, SQLite, Config Flow, WebSocket API do HA e frontend Lit/TypeScript compilado. Instância única da integração por HA. Sem container, servidor HTTP ou banco externo adicional. Distribuição HACS com bundle frontend incluído na release. Licença MIT sugerida. Agente deve verificar APIs oficiais e versões suportadas do HA antes de implementar; declarar versão mínima efetivamente testada e fixar dependências compatíveis.

```mermaid
flowchart TD
  P[Entidades person.*] --> S[Sincronizador de pessoas]
  UI[Painel Lit] --> WS[WebSocket autenticado e admin-only]
  WS --> SV[Serviços de domínio e validação]
  S --> SV
  SV --> DB[(SQLite independente)]
  SV --> E[Sensores agregados]
  SV --> B[Importação e exportação JSON]
  UI -. navegação explícita .-> R[Referências externas]
```

### 3.1 Estrutura sugerida

```text
custom_components/health_records/
  __init__.py
  manifest.json
  const.py
  config_flow.py
  sensor.py
  websocket.py
  coordinator.py
  models.py
  validators.py
  person_sync.py
  services.py
  database/
    __init__.py
    repository.py
    migrations.py
  frontend/
    health-records-panel.js
  translations/
    en.json
    pt-BR.json
frontend/
  src/
    components/
    views/
    api/
    i18n/
  package.json
  tsconfig.json
tests/
hacs.json
README.md
LICENSE
.github/workflows/
```

Separar UI, transporte, domínio e persistência. Não colocar SQL nos handlers WebSocket. `services.py` representa serviços internos, não serviços públicos do HA. Usar runtime data do config entry quando suportado. Registrar comandos uma vez, tratar integração indisponível após unload; remover painel, listeners e fechar conexão no unload. Remoção da integração não deve apagar dados automaticamente.

## 4. Persistência

Banco em `/config/.storage/health_records.db`, fora do diretório de código. Ativar foreign keys em cada conexão, busy timeout, WAL quando suportado. Usar uma conexão assíncrona gerenciada e lock de escrita para impedir interleaving de transações. SQL parametrizado; nenhuma operação bloqueante no event loop. Migrations sequenciais transacionais com `PRAGMA user_version`; nunca recriar banco em caso de erro. Criar backup consistente via API SQLite backup antes de migrations destrutivas; não copiar apenas o arquivo principal enquanto WAL estiver ativo. Em falha, rollback, preservar dados e sinalizar erro de setup. Backups do HA devem incluir banco e arquivos auxiliares necessários; documentar restauração consistente e recomendar exportação JSON adicional.

### 4.1 Modelo relacional

IDs UUID textuais gerados pelo backend; datas civis ISO `YYYY-MM-DD`, timestamps UTC ISO 8601. Campos de auditoria `created_at`, `updated_at` nas entidades mutáveis. Booleanos SQLite com CHECK 0/1. Aplicar NOT NULL e constraints conforme abaixo.

| Tabela | Colunas e regras |
|---|---|
| persons | id PK, ha_person_key UNIQUE (identidade estável do HA), entity_id, name, archived, timestamps |
| categories | id PK, name, normalized_name UNIQUE, icon, description nullable, archived, timestamps |
| records | id PK, person_id FK, category_id FK, date, title, description nullable, professional nullable, location nullable, timestamps |
| record_references | id PK, record_id FK ON DELETE CASCADE, name, url, sort_order |
| custom_fields | id PK, category_id FK, field_key, name, description nullable, type, unit nullable, required, sort_order, group_name nullable, chart_enabled, config_json, archived, timestamps; UNIQUE(category_id, field_key) |
| record_field_values | record_id FK ON DELETE CASCADE, field_id FK RESTRICT, value_json, PK(record_id, field_id) |
| tags | id PK, name, normalized_name UNIQUE |
| record_tags | record_id FK ON DELETE CASCADE, tag_id FK RESTRICT, PK(record_id, tag_id) |

Índices: records(person_id,date,id), records(category_id,date,id), records(date,id), custom_fields(category_id,sort_order), record_references(record_id), record_field_values(field_id), record_tags(tag_id). Validar no domínio que campo pertence à categoria do registro. Exclusão de categoria/campo com histórico proibida; arquivamento permitido. Tags vinculadas não podem ser removidas sem confirmação de desvinculação. Não apagar pessoas automaticamente.

### 4.2 Identidade das pessoas

Usar identificador estável fornecido pelo HA (por exemplo unique_id/identidade de registro da entidade person), não nome nem entity_id como chave primária. Verificar API real do HA. Sincronizar no startup e em eventos de criação, renomeação, alteração e remoção; atualizar nome e entity_id sem perder UUID. Só arquivar após confirmar remoção da configuração/registro, não por estado unavailable temporário. Reativar mesma identidade quando reaparecer; não fundir pessoas por nome. Se identidade estável não estiver disponível, preservar vínculo existente e exigir reconciliação administrativa explícita em caso ambíguo. Perfis arquivados continuam acessíveis no painel e exportação.

## 5. Contrato de registro

```json
{
  "id": "uuid",
  "person_id": "uuid",
  "category_id": "uuid",
  "date": "2026-12-10",
  "title": "Exame de vista",
  "description": "Consulta de rotina",
  "professional": null,
  "location": null,
  "tags": ["rotina"],
  "references": [{"name": "Receita", "url": "https://example.com/receita"}],
  "custom_values": {"uuid-do-campo": -1.25},
  "created_at": "2026-12-14T11:00:00Z",
  "updated_at": "2026-12-14T11:00:00Z"
}
```

Pessoa, categoria, data e título obrigatórios. Demais opcionais. Data válida; permitir registros históricos e não futuros (decisão técnica V1, sem agenda). Trim de nomes/títulos; título 1–200 caracteres, descrição até 20000, profissional/local até 200, referência nome até 200 e URL até 4096, até 50 referências e 50 tags por registro; tags até 80 caracteres. Limites sugeridos ajustáveis no código centralizado. Validar HTTP/HTTPS absoluto, sem credenciais embutidas, sem fetch, preview, iframe ou resolução de URL no backend. Não renderizar HTML fornecido pelo usuário. Links com `noopener noreferrer` e indicação de destino externo. CRUD transacional incluindo referências, tags e valores. Atualização integral do agregado, com `expected_updated_at` para detectar edição concorrente; conflito exige recarregar. Ordenar por date DESC, created_at DESC, id DESC. Excluir definitivamente com confirmação explícita na UI e cascata apenas dos filhos; backups anteriores podem conservar dados excluídos.

## 6. Categorias e campos personalizados

Categorias iniciais (seed idempotente apenas na criação inicial, sem sobrescrever personalizações): Consultas médicas (`mdi:stethoscope`), Exames laboratoriais (`mdi:test-tube`), Oftalmologia (`mdi:eye`), Odontologia (`mdi:tooth`), Vacinas (`mdi:needle`), Cirurgias (`mdi:hospital-box`), Tratamentos (`mdi:pill`), Outros (`mdi:folder`). Usar IDs estáveis e tradução inicial conforme idioma; nomes editáveis são dados, não chaves de tradução.

Tipos: short_text, long_text, integer, decimal, date, boolean, single_select, multi_select. Agrupamento visual por `group_name`, sem aninhamento arbitrário na V1. `config_json` define opções com IDs estáveis, labels, limites numéricos e precisão quando aplicável. Validar tipo real, valores finitos, datas, opções e obrigatoriedade no backend. Ausente/null não equivale a zero ou false. Campos numéricos podem ser habilitados para gráficos. Campo arquivado continua legível no histórico e não é exigido em novos registros. Alteração de nome, descrição, ordem e label de opção permitida; tipo e unidade imutáveis após uso. Não remover opções usadas: arquivar. Não tornar registros antigos inválidos ao adicionar campo obrigatório; exigir em novos registros e em edições que alterem os campos relevantes, preservando valores legados. Mudança de categoria de registro deve solicitar confirmação se houver valores incompatíveis e removê-los apenas mediante consentimento explícito, na mesma transação.

### 6.1 Oftalmologia

Criar campos opcionais iniciais com chaves estáveis:

| Chave | Grupo | Nome | Tipo | Unidade | Gráfico |
|---|---|---|---|---|---|
| od_sphere | OD | Esférico | decimal | D | sim |
| od_cylinder | OD | Cilíndrico | decimal | D | sim |
| od_axis | OD | Eixo | integer | ° | sim |
| od_add | OD | Adição | decimal | D | sim |
| oe_sphere | OE | Esférico | decimal | D | sim |
| oe_cylinder | OE | Cilíndrico | decimal | D | sim |
| oe_axis | OE | Eixo | integer | ° | sim |
| oe_add | OE | Adição | decimal | D | sim |
| pupillary_distance | Geral | Distância pupilar total | decimal | mm | sim |

Eixo 0–180; distância pupilar positiva quando informada. Aceitar sinal positivo/negativo para dioptrias, preservar precisão e distinguir vazio de zero. UI com OD e OE lado a lado quando houver espaço. Não converter automaticamente convenções de cilindro positivo/negativo nem interpretar mudança como melhora/piora. Eixo é angular; gráfico bruto não representa distância angular clínica. Campos adicionais podem ser criados pelo administrador.

## 7. WebSocket API

Prefixo `health_records/`. Todos os comandos, inclusive leitura, exportação e gráficos, exigem usuário administrador validado no backend a cada chamada; usar mecanismo admin oficial do HA. Nenhuma rota de dados pública. Schemas estritos, rejeitar campos desconhecidos, IDs inválidos e payloads excessivos. Respostas via protocolo padrão HA (`send_result`/`send_error`). Erros estáveis: unauthorized, invalid_input, not_found, conflict, in_use, storage_error; não incluir dados médicos em mensagens de log. Não expor SQL.

| Comando | Entrada principal | Resultado |
|---|---|---|
| overview | nenhuma | perfis, contagens e registros recentes |
| persons/list | include_archived | perfis |
| categories/list | include_archived | categorias e definições |
| categories/create | name, icon, description | categoria |
| categories/update | id, alterações, expected_updated_at | categoria |
| categories/delete | id | sucesso ou in_use |
| fields/create | category_id, definição | campo |
| fields/update | id, alterações, expected_updated_at | campo |
| fields/delete | id | sucesso ou in_use |
| tags/list | query | tags |
| tags/update | id, name | tag |
| tags/delete | id, confirm_unlink | sucesso |
| records/list | filtros, limit, offset | items, total, next_offset |
| records/get | id | registro completo |
| records/create | registro sem metadados | registro completo |
| records/update | id, expected_updated_at, registro | registro completo |
| records/delete | id, confirm=true | sucesso |
| charts/query | person_id, category_id, field_ids, from, to | séries |
| backup/export | nenhuma | envelope JSON |
| backup/validate | envelope | resumo e erros |
| backup/import | envelope, mode, confirm | resumo |

Listagem: filtros person_id, category_id, tags (AND), from/to inclusivos, query (título, descrição, profissional, local, tags), include_archived_persons. Busca case-insensitive Unicode (normalização casefold, opcionalmente sem acentos), escape de LIKE; sem interpolação SQL. Paginação padrão 50, máximo 200, ordenação determinística. Não retornar links ou detalhes desnecessários na visão geral. Charts: somente campos numéricos da categoria e perfil solicitado; pontos `{date, record_id, value}`, ordenados por data, sem interpolação de ausentes; permitir séries compatíveis na mesma unidade. Limitar volume e oferecer filtro de período. Após mutação bem-sucedida atualizar sensores e UI; sem eventos públicos com payload médico. Frontend refaz consultas após alterações; opcional notificação privada autenticada.

## 8. Painel

Registrar painel customizado na sidebar com ícone `mdi:heart-pulse`, rota `health-records`, título Health Records e `require_admin` ou equivalente oficial. A restrição visual não substitui autorização backend. Usar componentes/variáveis CSS do HA quando estáveis, sem dependência de CDN. Layout responsivo, acessível por teclado, estados de carregamento, vazio, erro, confirmação e sucesso. Não persistir dados médicos em localStorage, service worker ou cache próprio. Não incluir dados sensíveis em URLs.

- Visão geral: cards por pessoa, total, último registro, registros recentes e botão Novo registro.
- Pessoas: seleção de perfil, timeline, categorias, gráficos, acesso aos arquivados.
- Registros: busca, filtros por pessoa/categoria/tag/período, paginação, detalhes, criação, edição e exclusão.
- Categorias: CRUD, arquivamento, editor de campos, opções, agrupamento, ordenação e flag de gráfico.
- Configurações: importação/exportação, idioma herdado do HA, informações da integração; sem ACL individual (somente admins).

Formulário dinâmico: pessoa, categoria, data (hoje no fuso HA por padrão), título, descrição, profissional, local, tags, campos personalizados e referências repetíveis. Mostrar erro de validação por campo, preservar rascunho em memória em caso de falha. Ao sair com mudanças não salvas, confirmar. Gráficos por pessoa/categoria, seletor de campos numéricos e período, tooltip com data/valor e unidade, acesso ao registro de origem. Sem gráficos clínicos interpretativos. Biblioteca de gráficos local e empacotada, licença compatível; agente escolhe implementação.

## 9. Entidades HA

Um dispositivo por pessoa ativa, dois sensores:

- `sensor.<pessoa>_health_records_total`: contagem de registros, inteiro, zero quando vazio.
- `sensor.<pessoa>_health_records_last_record`: data civil do registro mais recente pela data do acontecimento, device class DATE, unknown quando vazio.

Unique IDs baseados no UUID interno + sufixo; entity_id sugerido pelo HA, não renomear automaticamente se usuário personalizou. Atualizar após CRUD/importação e sincronização, sem polling periódico. Em falha de banco, unavailable em vez de zero. Pessoas arquivadas: desativar/remover entidades da plataforma sem apagar registros; recriar com mesmos unique IDs se reativadas. Nenhum título, descrição, categoria, link ou valor clínico nos atributos. Sensores desabilitados por padrão para reduzir exposição: administradores podem habilitar conscientemente. Documentar que estados agregados habilitados podem ser visíveis a outros usuários e registrados no Recorder; não há garantia de ACL por entidade no HA. Recomendar exclusão do Recorder quando necessário. Não criar calendário ou entidades por registro.

## 10. Backup e restauração

Envelope JSON versionado: `schema_version`, `exported_at`, `persons`, `categories`, `custom_fields`, `records`, `tags`, referências e valores (aninhados nos registros ou formato normalizado consistente). Preservar UUIDs, timestamps e arquivamento. Exportar via download local do navegador, sem envio externo. Aviso explícito de arquivo sensível não criptografado.

Importação com validação prévia de versão, tipos, tamanho (limite sugerido 20 MiB, verificar limites WebSocket HA), duplicatas, FKs, valores e URLs. Rejeitar versão futura desconhecida. Modo merge: inserir IDs ausentes, ignorar itens idênticos, abortar em conflitos divergentes; não sobrescrever silenciosamente. Modo replace: substituir conjunto completo somente após confirmação destacada e backup consistente prévio. Ambos atômicos; rollback em qualquer erro. Reconciliar pessoas com HA pela identidade estável, manter não correspondentes arquivadas; não mapear por nome. Atualizar UI/sensores após commit. Não implementar importação isolada de templates. Testar round-trip e falha parcial.

## 11. Segurança e privacidade

- Administradores HA são o único público autorizado para o painel e API; não implementar ACL por pessoa.
- Dados locais em SQLite sem criptografia em repouso na V1; restringir permissões do arquivo/diretório conforme ambiente, proteger volume, backups e acesso SSH. Administradores do host podem ler os dados.
- Não enviar telemetria, não usar serviços externos para análise, não registrar conteúdo de requests/responses, links, valores ou descrições em logs/diagnósticos.
- Não publicar conteúdo médico no barramento de eventos, Recorder, notificações ou atributos de entidades. Sensores agregados têm limitação descrita na seção 9.
- Validar autorização também em exportação, gráficos, erros e qualquer endpoint futuro. Testar usuário não admin diretamente pelo WebSocket.
- HTTPS recomendado para acesso ao HA; referências devem preferir URLs autenticadas e estáveis, sem tokens permanentes ou URLs públicas. A integração não controla permissões do servidor de documentos.
- Sem HTML arbitrário, SQL concatenado, SSRF (nenhuma busca remota), scripts de terceiros ou segredos no repositório. Não incluir dados reais de familiares em fixtures, screenshots ou documentação.
- Exclusão lógica não é usada para registros; exclusão SQL não garante apagamento forense de páginas, WAL ou backups. Documentar essa limitação.

## 12. Configuração e lifecycle

Config Flow de instância única, sem credenciais nem seleção de pessoas. Setup cria banco/migrations, seed, sincroniza pessoas, registra painel/API e sensores. Se banco falhar, não criar banco vazio silenciosamente. Unload fecha recursos, cancela tarefas e remove listeners. Reload não duplica seeds, painéis, comandos ou entidades. Desinstalação preserva banco; remoção manual documentada. Traduções do Config Flow, mensagens e frontend em en e pt-BR; formatos de data e número locais, armazenamento canônico.

## 13. Testes e critérios de aceite

Backend pytest e fixtures HA compatíveis; banco temporário real para testes de migrations, transações e constraints. Frontend testes unitários e de componentes, build TypeScript, teste manual ou E2E em HA real de desenvolvimento. CI GitHub Actions com lint Python (Ruff), pytest, lint/typecheck/test/build frontend e validação HACS/hassfest conforme suporte. Sem exigir acesso ao ambiente pessoal do usuário.

| ID | Critério verificável |
|---|---|
| AC01 | Instalação por HACS e Config Flow cria painel e banco sem seleção manual de pessoas; reload não duplica dados. |
| AC02 | Nova person aparece automaticamente; rename preserva histórico; remoção arquiva; unavailable temporário não arquiva. |
| AC03 | Admin cria, consulta, edita e exclui registro com tags, múltiplos links e campos; exclusão exige confirmação e remove filhos. |
| AC04 | Usuário não admin não acessa painel nem qualquer comando WebSocket, inclusive exportação. |
| AC05 | Categorias iniciais são criadas uma vez; CRUD e arquivamento preservam histórico. |
| AC06 | Campos dinâmicos validam tipos e opções; mudança incompatível após uso é rejeitada. |
| AC07 | Oftalmologia possui OD/OE e distância pupilar; valores negativos, zero e ausência permanecem distintos. |
| AC08 | Gráficos filtram perfil/categoria/período e não misturam unidades; dados ausentes não viram zero. |
| AC09 | Busca, filtros combinados, paginação e ordenação funcionam com dados Unicode. |
| AC10 | Dois sensores por pessoa ativa, atualizados após mutação, sem conteúdo clínico; estados vazios corretos. |
| AC11 | Exportação/importação round-trip preserva histórico; conflito, arquivo inválido ou erro parcial não corrompem banco. |
| AC12 | Reinício preserva dados; migration testada e falha não apaga banco; concorrência não perde alterações. |
| AC13 | Painel funciona em desktop/mobile, temas claro/escuro, pt-BR/en, sem CDN. |
| AC14 | URLs perigosas e HTML malicioso não executam; nenhum fetch remoto; logs não contêm dados médicos. |
| AC15 | Não existem funcionalidades de retorno, calendário, comparação ou compartilhamento de templates na V1. |

## 14. Plano de implementação para o agente

1. Inspecionar repositório e convenções existentes, confirmar APIs HA atuais, identidade person, painel admin, distribuição HACS e versão mínima. Registrar decisões técnicas em README/ADR; não modificar outras integrações.
2. Criar scaffold, Config Flow, migrations, repositórios, modelos e testes de persistência.
3. Implementar sincronização de pessoas, seeds, domínio CRUD, campos e tags com validações e testes.
4. Implementar WebSocket admin-only, paginação, gráficos e importação/exportação; testes de autorização e atomicidade.
5. Implementar sensores e atualização após commit; lifecycle e reload.
6. Construir frontend com cinco abas, formulários dinâmicos, gráficos, traduções e acessibilidade.
7. Integrar build/release HACS, CI, documentação de instalação, backup, privacidade e limitações. Executar testes e validar em instância HA de desenvolvimento.
8. Entregar relatório final com arquivos alterados, comandos executados, resultados dos testes, limitações e pendências. Não afirmar testes que não foram executados.

## 15. Decisões técnicas delegadas e limites

O usuário aprovou SQLite, categorias globais, painel admin-only, exclusão direta, campos personalizados e gráficos. Este SDD adota adicionalmente: sensores agregados desabilitados por padrão (privacidade), estado do último registro como data, agrupamento visual simples, tags globais, limites de payload, importação merge/replace explícita, controle otimista de concorrência e rejeição de datas futuras. São defaults técnicos revisáveis, não requisitos clínicos. A versão mínima do HA, API exata de registro de painel/person e biblioteca de gráficos dependem da verificação pelo agente. Nenhuma implementação ou teste foi realizado na elaboração deste SDD.
