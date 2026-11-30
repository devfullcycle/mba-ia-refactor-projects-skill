# Relatório de Auditoria Arquitetural — code-smells-project

================================
ARCHITECTURE AUDIT REPORT (INITIAL)
================================
Project: code-smells-project
Stack:   Python 3.13 + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 4 | LOW: 3

## Findings

### [CRITICAL] SQL Injection & Arbitrary Query Execution
File: app.py:59-78
Description: A rota `/admin/query` recebe uma string SQL arbitrária no corpo da requisição JSON e a executa diretamente no banco de dados via `cursor.execute(query)` sem validação ou sanitização. Além disso, múltiplas funções em `models.py` (linhas 28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299) constroem queries SQL através de interpolação e concatenação direta de strings.
Impact: Risco catastrófico de segurança; qualquer usuário ou invasor pode executar queries arbitrárias (DROP TABLE, exfiltração total de dados, alteração de saldos/estoque) ou contornar a autenticação de login injetando payload SQL.
Recommendation: Remover ou proteger restritamente a rota de execução de queries arbitrárias. Substituir todas as concatenações SQL por consultas parametrizadas usando placeholders (`?`) com passagem de tuplas de argumentos, ou adotar um ORM.

### [CRITICAL] Exposed Hardcoded Sensitive Credentials & Open Admin Endpoints
File: app.py:7-8
Description: A chave de sessão `SECRET_KEY` está hardcoded no arquivo de inicialização da aplicação (`"minha-chave-super-secreta-123"`), e também é exposta publicamente no retorno JSON do endpoint de health check (`controllers.py:289`). Adicionalmente, o endpoint `/admin/reset-db` (`app.py:47-57`) permite que qualquer requisição POST não autenticada apague todas as tabelas e dados da loja.
Impact: Comprometimento da assinatura de sessões/tokens e exposição de segredos em logs e rotas públicas; risco de negação de serviço e perda total de dados de produção devido a endpoint administrativo desprotegido.
Recommendation: Extrair todas as credenciais e configurações sensíveis para variáveis de ambiente via módulo desacoplado (`config/settings.py`). Remover dados sensíveis do retorno da rota `/health` e proteger ou eliminar endpoints administrativos destrutivos.

### [CRITICAL] Monolithic God File / Single Responsibility Violation
File: models.py:1-314
Description: O arquivo `models.py` funciona como um "God Module" com mais de 300 linhas, concentrando simultaneamente conexões com banco de dados, DDL, queries raw SQL, regras de negócio para 4 entidades distintas (Produtos, Usuários, Pedidos, Relatórios) e regras financeiras de cálculo de descontos. De forma análoga, `controllers.py:1-292` agrega todas as rotas e regras de fluxo de todos os recursos da aplicação em um único arquivo plano.
Impact: Violação frontal do Single Responsibility Principle (SRP); acoplamento extremo entre domínios que impede manutenibilidade, testes de unidade isolados e colaboração concorrente no código.
Recommendation: Decompor o monólito em camadas MVC limpas, separando entidades em módulos de modelos dedicados (`models/produto.py`, `models/usuario.py`, `models/pedido.py`), orquestradores em controllers por recurso (`controllers/produto_controller.py`, etc.) e rotas centralizadas em blueprints/views.

### [HIGH] Direct Database Operations in Controllers
File: controllers.py:266-275
Description: A função `health_check()` dentro do controlador obtém diretamente a conexão do banco via `get_db()`, instancia cursores e executa queries SQL (`SELECT 1`, `SELECT COUNT(*) FROM produtos`, etc.), em vez de delegar para a camada de persistência. A rota `reset_database` em `app.py:49-55` também executa operações diretas de banco de dados.
Impact: Acoplamento indevido entre a camada de transporte/controle HTTP e a camada de persistência, violando o isolamento de camadas do MVC e impedindo o reaproveitamento de regras de acesso a dados.
Recommendation: Mover todas as operações de banco e consultas de contagem para métodos utilitários na camada de Models ou serviços de infraestrutura, mantendo o controller restrito à orquestração de resposta HTTP.

### [HIGH] Broken Cryptography & Plaintext Password Exposure
File: models.py:72-103
Description: As senhas de usuários são salvas e verificadas em texto plano (`models.py:109-111, 126-129`), e as funções `get_todos_usuarios()` e `get_usuario_por_id()` retornam o campo sensível `"senha"` diretamente na estrutura serializada enviada aos clientes da API.
Impact: Exposição direta de credenciais de usuários e administradores em endpoints de consulta pública da API; ausência de qualquer proteção criptográfica em caso de vazamento do banco SQLite.
Recommendation: Implementar algoritmo seguro de hashing com salt (ex: `werkzeug.security.generate_password_hash` / `check_password_hash` ou `bcrypt`). Excluir obrigatoriamente o campo de senha do payload de serialização/retorno da API.

### [HIGH] Uncontrolled Mutable Global State
File: database.py:4-10
Description: A conexão com o banco SQLite é mantida em uma variável global mutável compartilhada (`db_connection = None` e declaração `global db_connection`), inicializada com `check_same_thread=False`.
Impact: Condições de corrida (race conditions) em servidores WSGI multi-thread/multi-processo (como Gunicorn ou uWSGI), inconsistência transacional e potenciais vazamentos de memória ou conexões corrompidas entre requisições concorrentes.
Recommendation: Encapsular a gestão da conexão por contexto de requisição (utilizando o objeto `g` do Flask ou um gerenciador de contexto `with get_db():`) garantindo abertura e encerramento seguros a cada ciclo de vida de requisição HTTP.

### [HIGH] Unsafe Deletion & Broken Referential Integrity
File: models.py:65-70
Description: A exclusão de produtos (`deletar_produto`) executa um `DELETE FROM produtos WHERE id = ...` sem verificar previamente se existem registros vinculados na tabela `itens_pedido` e sem suporte a transações ou tratamento de integridade referencial. Além disso, as chaves estrangeiras não estão ativadas no SQLite.
Impact: Registros órfãos em tabelas associadas (`itens_pedido`), corrupção da integridade relacional do banco de dados e erros inesperados (`KeyError` ou dados inconsistentes) em relatórios de vendas e histórico de pedidos.
Recommendation: Habilitar integridade referencial com `PRAGMA foreign_keys = ON`, implementar validação prévia de vínculos antes da exclusão (ou soft-delete com flag `ativo = 0`) e encapsular operações em transações atômicas.

### [MEDIUM] N+1 Query Problem & Nested Queries in Loops
File: models.py:171-233
Description: Tanto em `get_pedidos_usuario` quanto em `get_todos_pedidos`, o código busca a lista de pedidos e, para cada pedido iterado em um loop, executa uma nova consulta para obter itens (`SELECT * FROM itens_pedido WHERE pedido_id = ...`), e dentro de outro loop aninhado executa mais uma consulta para obter o nome do produto (`SELECT nome FROM produtos WHERE id = ...`).
Impact: Explosão na quantidade de requisições de I/O ao banco de dados (1 + N + M queries), causando degradação exponencial de latência e consumo desnecessário de recursos à medida que o volume de pedidos cresce.
Recommendation: Reescrever a consulta utilizando `JOIN` (`pedidos LEFT JOIN itens_pedido ON ... LEFT JOIN produtos ON ...`) para recuperar todos os pedidos e seus respectivos itens em uma única viagem ao banco de dados.

### [MEDIUM] Heavy Health Check & Unnecessary Table Counts
File: controllers.py:266-275
Description: A rota `/health` executava contagens completas em lote (`SELECT COUNT(*) FROM produtos`, `usuarios`, `pedidos`) a cada requisição HTTP de verificação de integridade da aplicação.
Impact: Endpoints de health check são frequentemente consultados por orquestradores (Kubernetes, balanceadores de carga, probes de monitoramento) em intervalos de poucos segundos. Realizar leituras contínuas de contagem consome I/O, conexões e gera risco de degradação e cascading failures sob carga alta.
Recommendation: O health check deve realizar exclusivamente a validação atômica de conectividade com o banco (`SELECT 1;`), retornando HTTP 200 quando saudável ou 503 quando indisponível. Métricas analíticas ou contagens totais devem ser movidas para endpoints específicos de telemetria/dashboards (`/metrics`).

### [MEDIUM] High Cyclomatic Complexity & Deeply Nested Business Logic
File: controllers.py:24-63
Description: O método `criar_produto` (e análogo em `models.py:133-169` para `criar_pedido`) acumula múltiplas verificações manuais de campos nulos, ranges numéricos, comprimentos de string e checagem de listas literais em cascata, combinando validação de entrada, persistência e regra de negócio.
Impact: Dificuldade de compreensão e manutenção do código, elevada probabilidade de regressão e ausência de padronização nas validações dos contratos de entrada da API.
Recommendation: Adotar Guard Clauses com retorno antecipado, criar validadores de entrada dedicados ou schemas estruturados, e mover regras de cálculo e reserva de estoque para a camada de serviço/modelo.

### [MEDIUM] Inconsistent Error Handling & Console-only Logging
File: controllers.py:10-12
Description: Todas as funções do controller utilizam blocos genéricos `except Exception as e:` que capturam indiscriminadamente qualquer exceção, imprimem no console via `print("ERRO: " + str(e))` e retornam a mensagem crua da exceção para o cliente HTTP (`return jsonify({"erro": str(e)}), 500`).
Impact: Ausência de logging estruturado com rastreabilidade (traceback), exposição de detalhes internos de implementação e mensagens de infraestrutura para usuários externos, além de mascarar a raiz dos erros.
Recommendation: Implementar logging padronizado através do módulo `logging`, criar classes de erro específicas para regras de negócio e centralizar o tratamento de erros em um middleware/error handler global (`@app.errorhandler`).

### [LOW] Missing Explicit HTTP Methods & Inconsistent Routing
File: app.py:32-33
Description: A rota `@app.route("/")` é declarada sem especificar o parâmetro `methods=["GET"]`. Adicionalmente, o projeto mescla duas convenções diferentes de registro de rotas no mesmo arquivo: `app.add_url_rule` (linhas 11-30) e `@app.route` (linhas 32, 47, 59).
Impact: Ambiguidade no contrato da API e inconsistência de design no ponto de entrada, prejudicando a legibilidade e a padronização do código.
Recommendation: Padronizar o registro de rotas utilizando Blueprints com anotações explícitas de métodos HTTP (`methods=["GET"]`, etc.).

### [LOW] Magic Numbers & Ad-Hoc Domain Literals
File: controllers.py:52-54
Description: Valores fixos e categorias são declarados como listas literais dispersas no código (ex.: `categorias_validas = [...]` em `controllers.py:52`, status válidos em `controllers.py:242` e regras de desconto com números mágicos `10000`, `5000`, `0.1` em `models.py:256-263`).
Impact: Fragilidade na manutenção das regras de negócio; adicionar uma nova categoria ou alterar percentuais de desconto exige buscar literais soltos em múltiplos pontos do código.
Recommendation: Centralizar listas de domínio, enums e constantes de negócio em arquivos de configuração ou constantes de modelo.

### [LOW] Dead Code & Unused Imports
File: database.py:2
Description: O módulo `import os` é importado no topo de `database.py` mas nunca é utilizado no restante do arquivo. De modo similar, `import sqlite3` em `models.py:2` é redundante, pois o arquivo utiliza apenas o wrapper `get_db()`.
Impact: Poluição do namespace, distração cognitiva para desenvolvedores e acoplamento desnecessário.
Recommendation: Remover todos os imports não referenciados e higienizar os módulos.

================================
Total: 14 findings
================================

---

# Re-Auditoria Pós-Refatoração

================================
ARCHITECTURE AUDIT REPORT (POST-REFACTOR)
================================
Project: code-smells-project
Stack:   Python 3.13 + Flask 3.1.1 (MVC Architecture)
Files:   26 analyzed | ~1220 lines of code

## Summary
RESOLVIDO: 14 | PARCIAL: 0 | NÃO RESOLVIDO: 0
Remaining: CRITICAL: 0 | HIGH: 0 | MEDIUM: 0 | LOW: 0

## Findings Status & Verification

### 1. [CRITICAL] SQL Injection & Arbitrary Query Execution (SEC-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| SEC-001.a | "Remover ou proteger restritamente a rota de execução de queries arbitrárias." | Endpoint `POST /admin/query` desativado explicitamente com retorno HTTP 403 e sem nenhuma execução de SQL | `views/system_routes.py:14`, `controllers/system_controller.py:22-28` | ✔ |
| SEC-001.b | "Substituir todas as concatenações SQL por consultas parametrizadas usando placeholders (`?`) com passagem de tuplas de argumentos, ou adotar um ORM." | Todas as queries nos Models usam placeholders `?` com passagem de tuplas de parâmetros | `models/produto_model.py:32,41-57,65-71,79-86,96-100`, `models/usuario_model.py:33,46-49,63`, `models/pedido_model.py:52-55,104-107,117,128-145,157-160`, `models/relatorio_model.py:11-26` | ✔ |

Verificação do Impact:
- Impact original: "Risco catastrófico de segurança; qualquer usuário ou invasor pode executar queries arbitrárias (DROP TABLE, exfiltração total de dados, alteração de saldos/estoque) ou contornar a autenticação de login injetando payload SQL."
- Varredura estática: `Select-String -Pattern 'execute\(\s*(f["'']|["''][^"'']*["'']\s*\+)'` em todos os `.py` (exceto `venv/`, `.agents/`, `__pycache__/`) → 0 ocorrências; `Select-String -Pattern 'cursor\.execute\(\s*(query|sql)\s*\)'` → 1 ocorrência (`models/pedido_model.py:87`, query estática constante sem entrada externa).
- Reprodução dinâmica: `POST /admin/query` com `{"query": "SELECT * FROM usuarios"}` → `403 Forbidden`; `POST /login` com `{"email": "' OR '1'='1", "senha": "' OR '1'='1"}` → `401 Unauthorized`; `GET /produtos/busca?q=' OR '1'='1` → `200 OK` com `total: 0` (nenhum vazamento).
- Conclusão: Impact não reproduzível.

### 2. [CRITICAL] Exposed Hardcoded Sensitive Credentials & Open Admin Endpoints (SEC-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| SEC-002.a | "Extrair todas as credenciais e configurações sensíveis para variáveis de ambiente via módulo desacoplado (`config/settings.py`)." | `SECRET_KEY` lida de `os.getenv("SECRET_KEY")` com fallback aleatório via `secrets.token_hex(32)`; `ADMIN_TOKEN` lida de `os.getenv("ADMIN_TOKEN")` sem default; `DB_PATH`, `PORT`, `HOST`, `DEBUG` via `os.getenv` | `config/settings.py:5-18` | ✔ |
| SEC-002.b | "Remover dados sensíveis do retorno da rota `/health`" | `GET /health` retorna exclusivamente `{"status": ..., "database": ...}`, sem `secret_key`, `db_path`, `versao`, `debug`, `ambiente` nem caminhos internos | `controllers/health_controller.py:11-18` | ✔ |
| SEC-002.c | "proteger ou eliminar endpoints administrativos destrutivos." | Opção B do Padrão 12: `POST /admin/reset-db` protegida por `require_admin_token` (`X-Admin-Token` comparado via `hmac.compare_digest` contra `ADMIN_TOKEN` sem default) **e** desabilitada por padrão via `ENABLE_ADMIN_RESET=false` (retorna `404` mesmo com token válido se flag desligada) | `config/settings.py:13-14`, `middlewares/auth.py:6-19`, `views/system_routes.py:11-13`, `controllers/system_controller.py:10-20` | ✔ |

Verificação do Impact:
- Impact original: "Comprometimento da assinatura de sessões/tokens e exposição de segredos em logs e rotas públicas; risco de negação de serviço e perda total de dados de produção devido a endpoint administrativo desprotegido."
- Varredura estática: `Select-String -Pattern 'minha-chave-super-secreta-123|dev-secret-key-change-in-production'` → 0 ocorrências; `Select-String -Pattern '/admin/reset-db'` → 1 ocorrência (`views/system_routes.py:11`, envolvida por `require_admin_token`).
- Reprodução dinâmica (em cópia temporária do banco em `PORT=5101`):
  - Boot padrão (`ADMIN_TOKEN` ausente): contagens antes `{'produtos': 10, 'usuarios': 3, 'pedidos': 0, 'itens_pedido': 0}` → `POST /admin/reset-db` sem header → `401 Unauthorized` → contagens depois idênticas; com header `X-Admin-Token: any-token` → `401 Unauthorized` → contagens idênticas.
  - Boot com `ADMIN_TOKEN=test-admin-secret-999` e `ENABLE_ADMIN_RESET=false` (padrão): sem header → `401`; token errado → `401`; token válido → `404 Not Found`; contagens das 4 tabelas inalteradas (`{'produtos': 10, 'usuarios': 4, 'pedidos': 1, 'itens_pedido': 1}`).
  - Boot com `ADMIN_TOKEN=test-admin-secret-999` e `ENABLE_ADMIN_RESET=true`: sem header → `401` (contagens inalteradas); com token válido → `200 OK` (reset executado via Model).
  - `GET /health` → `200 OK`, payload exato `{"status": "ok", "database": "connected"}`.
- Conclusão: Impact não reproduzível.

### 3. [CRITICAL] Monolithic God File / Single Responsibility Violation (ARCH-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-001.a | "Decompor o monólito em camadas MVC limpas, separando entidades em módulos de modelos dedicados (`models/produto.py`, `models/usuario.py`, `models/pedido.py`)," | Models segregados por entidade e infraestrutura em `models/`, sem arquivos legados monolíticos na raiz (`models.py`, `controllers.py`, `database.py` removidos) | `models/database.py:1-149`, `models/produto_model.py:1-112`, `models/usuario_model.py:1-83`, `models/pedido_model.py:1-169`, `models/relatorio_model.py:1-53` | ✔ |
| ARCH-001.b | "orquestradores em controllers por recurso (`controllers/produto_controller.py`, etc.)" | Controllers dedicados por domínio + módulo de validadores em `controllers/` | `controllers/produto_controller.py:1-83`, `controllers/usuario_controller.py:1-47`, `controllers/pedido_controller.py:1-52`, `controllers/relatorio_controller.py:1-8`, `controllers/health_controller.py:1-45`, `controllers/system_controller.py:1-28`, `controllers/validators.py:1-76` | ✔ |
| ARCH-001.c | "e rotas centralizadas em blueprints/views." | Rotas isoladas em Flask Blueprints por domínio em `views/` e registradas via Application Factory em `app.py` | `views/produto_routes.py:1-11`, `views/usuario_routes.py:1-9`, `views/pedido_routes.py:1-9`, `views/relatorio_routes.py:1-6`, `views/system_routes.py:1-14`, `app.py:15-42` | ✔ |

Verificação do Impact:
- Impact original: "Violação frontal do Single Responsibility Principle (SRP); acoplamento extremo entre domínios que impede manutenibilidade, testes de unidade isolados e colaboração concorrente no código."
- Varredura estática: Verificação de existência de `controllers.py`, `models.py` e `database.py` na raiz → `False` para todos; maior arquivo de domínio tem 169 linhas (`models/pedido_model.py`), com responsabilidades segregadas em 5 camadas (`config/`, `models/`, `controllers/`, `views/`, `middlewares/`).
- Reprodução dinâmica: Boot da aplicação via `create_app()` em `app.py` com registro dos 5 Blueprints e execução integral de todas as rotas de negócio e infraestrutura sem regressão.
- Conclusão: Impact não reproduzível.

### 4. [HIGH] Direct Database Operations in Controllers (ARCH-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-002.a | "Mover todas as operações de banco e consultas de contagem para métodos utilitários na camada de Models ou serviços de infraestrutura," | Verificação atômica (`check_connection`) e reset transacional (`reset_all_tables`) isolados em `models/database.py`; contagens em `ProdutoModel.contar()`, `UsuarioModel.contar()` e `PedidoModel.contar()` | `models/database.py:28-52`, `models/produto_model.py:108-112`, `models/usuario_model.py:79-83`, `models/pedido_model.py:165-169` | ✔ |
| ARCH-002.b | "mantendo o controller restrito à orquestração de resposta HTTP." | Removido todo SQL direto de `views/system_routes.py`; views e controllers delegam 100% da persistência aos Models | `views/system_routes.py:1-14`, `controllers/system_controller.py:8-28`, `controllers/health_controller.py:9-29` | ✔ |

Verificação do Impact:
- Impact original: "Acoplamento indevido entre a camada de transporte/controle HTTP e a camada de persistência, violando o isolamento de camadas do MVC e impedindo o reaproveitamento de regras de acesso a dados."
- Varredura estática: `Select-String -Pattern 'get_db|cursor\.execute|sqlite3|DELETE FROM|SELECT |INSERT |UPDATE '` em `controllers/*.py` e `views/*.py` → 0 ocorrências.
- Reprodução dinâmica: `GET /health` (`200 OK`), `GET /metrics` (`200 OK`) e `POST /admin/reset-db` (com token + flag `200 OK`) operam integralmente delegando à camada `models/`.
- Conclusão: Impact não reproduzível.

### 5. [HIGH] Broken Cryptography & Plaintext Password Exposure (SEC-003)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| SEC-003.a | "Implementar algoritmo seguro de hashing com salt (ex: `werkzeug.security.generate_password_hash` / `check_password_hash` ou `bcrypt`)." | `generate_password_hash` (scrypt com salt) na criação e seed; `check_password_hash` exclusivo na autenticação (removido fallback de comparação em texto puro `armazenada == senha`); seed lê variáveis de ambiente ou gera senhas aleatórias com `secrets.token_urlsafe(12)` sem literais triviais; senha obrigatória sem fallback | `models/usuario_model.py:2,38-49,57-76`, `models/database.py:5,127-143`, `controllers/validators.py:40-60` | ✔ |
| SEC-003.b | "Excluir obrigatoriamente o campo de senha do payload de serialização/retorno da API." | `_format_row` serializa apenas `id`, `nome`, `email`, `tipo`, `criado_em` (removido parâmetro morto `include_sensitive`); consultas `listar_todos` e `buscar_por_id` nem selecionam a coluna `senha` | `models/usuario_model.py:10-35,71-76` | ✔ |

Verificação do Impact:
- Impact original: "Exposição direta de credenciais de usuários e administradores em endpoints de consulta pública da API; ausência de qualquer proteção criptográfica em caso de vazamento do banco SQLite."
- Varredura estática: `Select-String -Pattern '"(123456|admin123|senha123|123)"|''(123456|admin123|senha123|123)'''` → 0 ocorrências; `Select-String -Pattern 'include_sensitive|armazenada == senha'` → 0 ocorrências.
- Reprodução dinâmica: `GET /usuarios` (`200 OK`) e `GET /usuarios/1` (`200 OK`) → nenhum campo `senha`/`password` no JSON; `POST /usuarios` sem senha → `400 Bad Request`; `POST /usuarios` válido → `201 Created` e valor gravado no SQLite inicia com hash `scrypt:...` (não texto puro); `POST /login` válido → `200 OK` sem `senha` no payload; em banco seed novo (`loja_seed_test.db`), tentativas de login com `"admin123"`, `"123456"` e `"senha123"` retornam `401 Unauthorized`.
- Conclusão: Impact não reproduzível.

### 6. [HIGH] Uncontrolled Mutable Global State (ARCH-003)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-003.a | "Encapsular a gestão da conexão por contexto de requisição (utilizando o objeto `g` do Flask ou um gerenciador de contexto `with get_db():`)" | Conexão SQLite criada sob demanda em `g.db` por requisição, sem variável global e sem `check_same_thread=False`, lendo `current_app.config["DB_PATH"]` | `models/database.py:11-18` | ✔ |
| ARCH-003.b | "garantindo abertura e encerramento seguros a cada ciclo de vida de requisição HTTP." | `close_db` faz `g.pop("db", None)` + `db.close()` registrado via `app.teardown_appcontext(close_db)` | `models/database.py:21-25,148-149` | ✔ |

Verificação do Impact:
- Impact original: "Condições de corrida (race conditions) em servidores WSGI multi-thread/multi-processo (como Gunicorn ou uWSGI), inconsistência transacional e potenciais vazamentos de memória ou conexões corrompidas entre requisições concorrentes."
- Varredura estática: `Select-String -Pattern 'db_connection|global |check_same_thread'` em todos os `.py` → 0 ocorrências; varredura AST por nós `ast.Global` → 0 ocorrências.
- Reprodução dinâmica: Múltiplas sequências de requisições concorrentes/sucessivas de leitura e escrita contra o servidor Flask em `PORT=5101` sem erro de thread SQLite ou vazamento de conexão.
- Conclusão: Impact não reproduzível.

### 7. [HIGH] Unsafe Deletion & Broken Referential Integrity (DATA-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| DATA-001.a | "Habilitar integridade referencial com `PRAGMA foreign_keys = ON`," | `PRAGMA foreign_keys = ON` executado em toda conexão aberta (`get_db` e `init_db`) com FKs definidas no schema | `models/database.py:17,60,92,102-103` | ✔ |
| DATA-001.b | "implementar validação prévia de vínculos antes da exclusão (ou soft-delete com flag `ativo = 0`)" | `ProdutoModel.deletar()` verifica `COUNT(*)` em `itens_pedido` e aplica soft-delete (`ativo = 0`) quando há vínculos ou hard-delete quando não há | `models/produto_model.py:91-102` | ✔ |
| DATA-001.c | "e encapsular operações em transações atômicas." | Operações de exclusão em `ProdutoModel.deletar()`, criação de pedido em `PedidoModel.criar()` e reset em `reset_all_tables()` envolvidas em `try / commit / except / rollback` | `models/produto_model.py:95-105`, `models/pedido_model.py:127-151`, `models/database.py:44-52` | ✔ |

Verificação do Impact:
- Impact original: "Registros órfãos em tabelas associadas (`itens_pedido`), corrupção da integridade relacional do banco de dados e erros inesperados (`KeyError` ou dados inconsistentes) em relatórios de vendas e histórico de pedidos."
- Varredura estática: `Select-String -Pattern 'PRAGMA foreign_keys = ON'` → 2 ocorrências (`models/database.py:17,60`).
- Reprodução dinâmica: Criado pedido (`POST /pedidos`, `201`) vinculando produto `id=1`; executado `DELETE /produtos/1` (`200 OK`); verificado que `GET /produtos/1` retorna `404` (inativo) enquanto `GET /pedidos` retorna `200 OK` preservando o item com `produto_nome: "Notebook Gamer"` (zero órfãos); produto temporário sem pedidos foi removido em definitivo via `DELETE /produtos/<id>` (`200 OK`).
- Conclusão: Impact não reproduzível.

### 8. [MEDIUM] N+1 Query Problem & Nested Queries in Loops (PERF-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| PERF-001.a | "Reescrever a consulta utilizando `JOIN` (`pedidos LEFT JOIN itens_pedido ON ... LEFT JOIN produtos ON ...`) para recuperar todos os pedidos e seus respectivos itens em uma única viagem ao banco de dados." | `PedidoModel.listar_todos()` e `PedidoModel.listar_por_usuario()` executam uma única query com `LEFT JOIN itens_pedido` e `LEFT JOIN produtos` e agrupam em memória; `RelatorioModel.obter_resumo_vendas()` consolidado em 1 query agregada | `models/pedido_model.py:73-109`, `models/relatorio_model.py:11-26` | ✔ |

Verificação do Impact:
- Impact original: "Explosão na quantidade de requisições de I/O ao banco de dados (1 + N + M queries), causando degradação exponencial de latência e consumo desnecessário de recursos à medida que o volume de pedidos cresce."
- Varredura estática: `Select-String -Pattern 'LEFT JOIN itens_pedido'` → 2 ocorrências (`models/pedido_model.py:83,102`); nenhuma query dentro de loops de listagem em `listar_todos` ou `listar_por_usuario`.
- Reprodução dinâmica: `GET /pedidos` (`200 OK`) e `GET /pedidos/usuario/1` (`200 OK`) retornam pedidos já enriquecidos com lista `itens` e `produto_nome` a partir da consulta consolidada.
- Conclusão: Impact não reproduzível.

### 9. [MEDIUM] Heavy Health Check & Unnecessary Table Counts (PERF-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| PERF-002.a | "O health check deve realizar exclusivamente a validação atômica de conectividade com o banco (`SELECT 1;`), retornando HTTP 200 quando saudável ou 503 quando indisponível." | `HealthController.health_check()` chama `check_connection()` (`SELECT 1`) e retorna HTTP `200` (`ok`/`connected`) ou `503` (`degraded`/`unreachable`) | `models/database.py:28-37`, `controllers/health_controller.py:11-18` | ✔ |
| PERF-002.b | "Métricas analíticas ou contagens totais devem ser movidas para endpoints específicos de telemetria/dashboards (`/metrics`)." | Criado endpoint dedicado `GET /metrics` delegando para `HealthController.metrics()`, que retorna contagens de `produtos`, `usuarios` e `pedidos` | `views/system_routes.py:10`, `controllers/health_controller.py:20-29` | ✔ |

Verificação do Impact:
- Impact original: "Endpoints de health check são frequentemente consultados por orquestradores (Kubernetes, balanceadores de carga, probes de monitoramento) em intervalos de poucos segundos. Realizar leituras contínuas de contagem consome I/O, conexões e gera risco de degradação e cascading failures sob carga alta."
- Varredura estática: `Select-String -Pattern 'COUNT\(\*\)'` em `controllers/health_controller.py` → 0 ocorrências; `models/database.py:33` executa exclusivamente `SELECT 1`.
- Reprodução dinâmica: `GET /health` → `200 OK` com `{"status": "ok", "database": "connected"}` (sem contagens); `GET /metrics` → `200 OK` com `{"dados": {"produtos": 10, "usuarios": 3, "pedidos": 0}, "sucesso": true}`.
- Conclusão: Impact não reproduzível.

### 10. [MEDIUM] High Cyclomatic Complexity & Deeply Nested Business Logic (CODE-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-001.a | "Adotar Guard Clauses com retorno antecipado," | Guard clauses lineares aplicadas nos validadores e controllers (sem pirâmides de `if/else`) | `controllers/validators.py:5-76`, `controllers/produto_controller.py:14-83`, `controllers/usuario_controller.py:14-47` | ✔ |
| CODE-001.b | "criar validadores de entrada dedicados ou schemas estruturados," | Criado módulo dedicado `controllers/validators.py` com `validar_payload_produto`, `validar_payload_usuario` e `validar_payload_pedido` reutilizado em `criar_produto` e `atualizar_produto` | `controllers/validators.py:5-76`, `controllers/produto_controller.py:45,65`, `controllers/usuario_controller.py:22`, `controllers/pedido_controller.py:14` | ✔ |
| CODE-001.c | "e mover regras de cálculo e reserva de estoque para a camada de serviço/modelo." | Validação de estoque, cálculo de total e baixa transacional isolados em `PedidoModel._validar_e_calcular_itens()` e `PedidoModel.criar()` | `models/pedido_model.py:37-70,112-151` | ✔ |

Verificação do Impact:
- Impact original: "Dificuldade de compreensão e manutenção do código, elevada probabilidade de regressão e ausência de padronização nas validações dos contratos de entrada da API."
- Varredura estática: Releitura de `controllers/produto_controller.py` (83 linhas), `controllers/validators.py` (76 linhas) e `models/pedido_model.py:37-70,112-151` confirma profundidade máxima de condicional <= 2 e validação unificada entre criação e atualização de produtos.
- Reprodução dinâmica: `POST /produtos` com nome curto (`"A"`) → `400`; `POST /produtos` com `preco: true` (booleano) → `400`; `PUT /produtos/<id>` com categoria inválida → `400`; payloads válidos → `201`/`200`.
- Conclusão: Impact não reproduzível.

### 11. [MEDIUM] Inconsistent Error Handling & Console-only Logging (CODE-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-002.a | "Implementar logging padronizado através do módulo `logging`," | `logging.basicConfig` configurado na factory e loggers estruturados usados em `middlewares/error_handler.py`, `models/database.py`, `controllers/pedido_controller.py` e `controllers/system_controller.py` (zero `print()`) | `app.py:21-24`, `middlewares/error_handler.py:5,43,59,67`, `models/database.py:8,36,144`, `controllers/pedido_controller.py:8,20,51`, `controllers/system_controller.py:5,16` | ✔ |
| CODE-002.b | "criar classes de erro específicas para regras de negócio" | Criada hierarquia de exceções de domínio `AppError`, `ValidationError` (400), `NotFoundError` (404) e `ConflictError` (409) utilizada em controllers, validators e models | `middlewares/error_handler.py:8-35`, `controllers/validators.py:8-74`, `models/usuario_model.py:40,54`, `controllers/produto_controller.py:17,33,63,80` | ✔ |
| CODE-002.c | "e centralizar o tratamento de erros em um middleware/error handler global (`@app.errorhandler`)." | `register_error_handlers(app)` registra handlers globais para `AppError`, `HTTPException`, `ValueError` e `Exception` com resposta JSON uniforme e sem vazar mensagem crua de erro 500 | `middlewares/error_handler.py:38-72`, `app.py:33` | ✔ |

Verificação do Impact:
- Impact original: "Ausência de logging estruturado com rastreabilidade (traceback), exposição de detalhes internos de implementação e mensagens de infraestrutura para usuários externos, além de mascarar a raiz dos erros."
- Varredura estática: `Select-String -Pattern '\bprint\(|except\s*:'` em todos os `.py` → 0 ocorrências; varredura AST por `print` e bare `except` → 0 ocorrências.
- Reprodução dinâmica: `GET /produtos/99999` → `404` (`NotFoundError` padronizado); `POST /usuarios` com email duplicado → `409` (`ConflictError` padronizado em vez de 500 com `IntegrityError`); `POST /produtos` inválido → `400` (`ValidationError`).
- Conclusão: Impact não reproduzível.

### 12. [LOW] Missing Explicit HTTP Methods & Inconsistent Routing (ARCH-004)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-004.a | "Padronizar o registro de rotas utilizando Blueprints com anotações explícitas de métodos HTTP (`methods=["GET"]`, etc.)." | Todas as 20 rotas da aplicação registradas via Blueprints em `views/` com `methods=[...]` explícito e estilo uniforme | `views/system_routes.py:6-14`, `views/produto_routes.py:4-11`, `views/usuario_routes.py:4-9`, `views/pedido_routes.py:4-9`, `views/relatorio_routes.py:4-6` | ✔ |

Verificação do Impact:
- Impact original: "Ambiguidade no contrato da API e inconsistência de design no ponto de entrada, prejudicando a legibilidade e a padronização do código."
- Varredura estática: `Select-String -Pattern '\.route\((?!.*methods=)'` em `views/*.py` → 0 ocorrências.
- Reprodução dinâmica: Todas as rotas respondem apenas aos verbos HTTP declarados (ex.: `GET /`, `GET /health`, `GET /metrics`, `POST /admin/reset-db`, `POST /admin/query` e endpoints CRUD).
- Conclusão: Impact não reproduzível.

### 13. [LOW] Magic Numbers & Ad-Hoc Domain Literals (CODE-004)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-004.a | "Centralizar listas de domínio, enums e constantes de negócio em arquivos de configuração ou constantes de modelo." | Centralizadas em `Config`: `APP_VERSION`, `DEFAULT_CATEGORY`, `VALID_CATEGORIES`, `PRODUCT_NAME_MIN_LENGTH`, `PRODUCT_NAME_MAX_LENGTH`, `ORDER_STATUS_*`, `VALID_ORDER_STATUSES`, `DEFAULT_USER_ROLE`, `VALID_USER_ROLES` e `DISCOUNT_TIERS`, consumidas por models, controllers e validators | `config/settings.py:21-59`, `controllers/validators.py:18,24-29,48,52-53`, `controllers/pedido_controller.py:44`, `controllers/health_controller.py:35`, `models/pedido_model.py:130`, `models/relatorio_model.py:22-25,36` | ✔ |

Verificação do Impact:
- Impact original: "Fragilidade na manutenção das regras de negócio; adicionar uma nova categoria ou alterar percentuais de desconto exige buscar literais soltos em múltiplos pontos do código."
- Varredura estática: Releitura de `controllers/validators.py`, `controllers/produto_controller.py`, `controllers/pedido_controller.py`, `models/pedido_model.py` e `models/relatorio_model.py` confirma uso exclusivo das constantes de `Config` sem literais soltos de categorias, status, faixas de desconto ou tamanhos de nome.
- Reprodução dinâmica: Validações de categoria (`POST`/`PUT /produtos`), status (`PUT /pedidos/<id>/status`) e cálculo de desconto (`GET /relatorios/vendas`) operam corretamente a partir de `Config`.
- Conclusão: Impact não reproduzível.

### 14. [LOW] Dead Code & Unused Imports (CODE-003)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-003.a | "Remover todos os imports não referenciados e higienizar os módulos." | Removidos os 3 arquivos de facade mortos/sombreados na raiz (`controllers.py`, `models.py`, `database.py`), removidos imports não usados (`os` em `models/database.py`, `request` em `views/system_routes.py`), removido parâmetro morto `include_sensitive` em `UsuarioModel._format_row`, e `current_app` + métodos `contar()` passaram a ser efetivamente utilizados | Verificação de existência de `controllers.py`, `models.py`, `database.py` (`False`); `models/database.py:1-18`, `views/system_routes.py:1-14`, `models/usuario_model.py:10-19`, `controllers/health_controller.py:21-29` | ✔ |

Verificação do Impact:
- Impact original: "Poluição do namespace, distração cognitiva para desenvolvedores e acoplamento desnecessário."
- Varredura estática: Script de análise AST + `py_compile` em todos os 26 arquivos `.py` do projeto (excluindo `venv/`, `.agents/`, `__pycache__/`) → 0 imports não utilizados, 0 arquivos mortos na raiz, 0 erros de sintaxe.
- Reprodução dinâmica: Boot limpo da aplicação e execução de todos os endpoints sem `ImportError` ou regressão após remoção das facades legadas.
- Conclusão: Impact não reproduzível.

## Validação de Regressão
- Boot: `PORT=5101 HOST=127.0.0.1 DB_PATH=<scratch>\loja_test.db venv\Scripts\python.exe app.py` → inicialização limpa em 4 cenários (padrão sem `ADMIN_TOKEN`, `ADMIN_TOKEN` com `ENABLE_ADMIN_RESET=false`, `ADMIN_TOKEN` com `ENABLE_ADMIN_RESET=true`, e seed do zero em `loja_seed_test.db`); banco real `loja.db` preservado intacto (SHA-256 idêntico antes e depois).
- Endpoints principais:
  - `GET /` → `200 OK`
  - `GET /health` → `200 OK` (`{"status": "ok", "database": "connected"}`)
  - `GET /metrics` → `200 OK` (`{"dados": {"produtos": 10, "usuarios": 3, "pedidos": 0}, "sucesso": true}`)
  - `POST /admin/query` → `403 Forbidden`
  - `POST /admin/reset-db` → `401` (sem header / token inválido / `ADMIN_TOKEN` ausente), `404` (token válido + `ENABLE_ADMIN_RESET=false`), `200` (token válido + `ENABLE_ADMIN_RESET=true` em banco descartável)
  - `GET /produtos` → `200 OK`; `GET /produtos/99999` → `404`; `GET /produtos/busca?q=' OR '1'='1` → `200 OK` (`total: 0`); `POST /produtos` → `201` (válido) / `400` (inválido); `PUT /produtos/<id>` → `200` (válido) / `400` (inválido); `DELETE /produtos/<id>` → `200` (hard delete sem vínculo; soft delete com vínculo preservando pedidos)
  - `GET /usuarios` → `200 OK` (sem `senha`); `GET /usuarios/1` → `200 OK` (sem `senha`); `POST /usuarios` → `400` (sem senha) / `201` (válido, gravado com hash) / `409` (email duplicado)
  - `POST /login` → `200 OK` (credenciais válidas, sem `senha` no payload) / `401` (senha inválida ou payload SQLi)
  - `POST /pedidos` → `201`; `GET /pedidos` → `200 OK`; `GET /pedidos/usuario/1` → `200 OK`; `PUT /pedidos/<id>/status` → `200` (válido) / `400` (inválido)
  - `GET /relatorios/vendas` → `200 OK`
- Testes automatizados (se houver): Suite de verificação estática (AST + `py_compile` + `Select-String`) e dinâmica (`verify_runtime.py`, 50+ asserções HTTP/SQLite) → 100% aprovadas; servidor encerrado após execução.

================================
Total: 0 remaining findings
================================
