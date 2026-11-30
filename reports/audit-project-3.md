# Relatório de Auditoria Arquitetural — task-manager-api

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.x + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1
Files:   15 analyzed | ~970 lines of code

## Summary
CRITICAL: 1 | HIGH: 3 | MEDIUM: 4 | LOW: 3

## Findings

### [CRITICAL] Exposed Hardcoded Sensitive Credentials & Application Secret
File: app.py:11-13
Description: A chave de criptografia de sessão `SECRET_KEY` está fixada no código (`'super-secret-key-123'`), e no arquivo `services/notification_service.py:7-10` as credenciais de autenticação SMTP (`email_user = 'taskmanager@gmail.com'` e `email_password = 'senha123'`) encontram-se expostas em texto puro. Além disso, a URI de banco de dados SQLite (`'sqlite:///tasks.db'`) está hardcoded no arquivo principal. O pacote `python-dotenv` consta no `requirements.txt`, mas não é inicializado nem utilizado na aplicação.
Impact: Comprometimento crítico de segurança e infraestrutura. Qualquer acesso ao repositório expõe credenciais de envio de e-mail e permite forjar tokens de sessão e cookies criptografados. Violação direta de conformidade (LGPD/GDPR e OWASP).
Recommendation: Extrair todas as credenciais, segredos e URIs para variáveis de ambiente via arquivo `.env`, criando um módulo centralizador `config/settings.py` responsável pelo carregamento seguro e validação das variáveis.

### [HIGH] Direct Database Operations in Routes / Missing Controller Layer
File: routes/task_routes.py:11-298
Description: As funções das rotas em `task_routes.py`, `user_routes.py` (linhas 10-210) e `report_routes.py` (linhas 12-223) realizam consultas diretas ao banco de dados via ORM (`Task.query`, `User.query`, `Category.query`), manipulam transações (`db.session.add()`, `db.session.commit()`, `db.session.rollback()`) e executam lógicas de negócio e formatação de dados diretamente no manipulador HTTP. Não existe a camada de Controllers no projeto.
Impact: Forte acoplamento entre o protocolo de transporte HTTP e a persistência de dados. Inviabiliza testes unitários isolados das regras de negócio sem mockar o ciclo de vida HTTP do Flask e impede o reaproveitamento de regras em outros fluxos (CLI, tarefas assíncronas, jobs agendados).
Recommendation: Implementar a camada `controllers/` (`task_controller.py`, `user_controller.py`, `category_controller.py`, `report_controller.py`), mantendo as rotas restritas à recepção de requisições HTTP, validação de schema e repasse para os controladores/modelos.

### [HIGH] Broken Cryptography & Password Exposure in DTO
File: models/user.py:17-32
Description: O método `set_password` utiliza o algoritmo obsoleto e vulnerável `hashlib.md5()` sem salt para armazenar as senhas dos usuários. Adicionalmente, o método `to_dict()` da classe `User` (linhas 17-25) inclui o campo `'password'` (o hash MD5) diretamente no dicionário retornado, o qual é exposto para os clientes nos endpoints de detalhe e criação de usuário (`user_routes.py:33-40, 85-86`) e no login (`user_routes.py:209`).
Impact: Vulnerabilidade severa à quebra de senhas por tabelas rainbow e ataques de dicionário. Exposição desnecessária de dados confidenciais do usuário em respostas da API REST, facilitando ataques de personificação e vazamento de identidade.
Recommendation: Migrar o hashing de senhas para `werkzeug.security.generate_password_hash` e `check_password_hash` (utilizando PBKDF2/scrypt com salt). Remover o campo `'password'` do método de serialização `to_dict()` e nunca retornar credenciais em payloads de saída.

### [HIGH] Unsafe Deletion & Manual Cascade without Database Constraint
File: routes/user_routes.py:140-146
Description: A exclusão de usuários na rota `delete_user` realiza a limpeza de tarefas associadas através de uma iteração manual (`tasks = Task.query.filter_by(user_id=user_id).all(); for t in tasks: db.session.delete(t)`), sem que a foreign key ou o relacionamento ORM em `models/task.py:13-20` declarem comportamento de deleção em cascata (`cascade="all, delete-orphan"` ou `ON DELETE CASCADE` no banco de dados).
Impact: Risco iminente de corrupção relacional e geração de registros órfãos na tabela `tasks` caso exclusões ocorram via outros pontos do sistema ou caso a execução falhe no meio da iteração.
Recommendation: Configurar cascade formal no relacionamento SQLAlchemy (`relationship('Task', cascade='all, delete-orphan')`) e aplicar integridade referencial nativa no banco de dados, delegando a regra de integridade para a camada de persistência.

### [MEDIUM] N+1 Query Problem in Entity Listings & Aggregations
File: routes/task_routes.py:41-58
Description: No endpoint `GET /tasks` (`task_routes.py:14-59`), a API busca todas as tarefas (`Task.query.all()`) e, dentro de um loop de iteração sobre os resultados, executa duas queries síncronas adicionais para cada tarefa: `User.query.get(t.user_id)` e `Category.query.get(t.category_id)`. O mesmo anti-pattern ocorre em `report_routes.py:53-68` (onde são disparadas queries de busca de tarefas para cada usuário) e em `report_routes.py:159-165` (onde `Task.query.filter_by(category_id=c.id).count()` é executado dentro do loop de categorias).
Impact: Explosão geométrica na quantidade de requisições enviadas ao banco de dados ($1 + 2N$ queries no caso de tarefas). Degradação severa de latência de rede e consumo excessivo de I/O de banco de dados conforme o volume de registros aumenta.
Recommendation: Utilizar `joinedload` ou queries com `JOIN` e agregações agrupadas (`GROUP BY`) via SQLAlchemy para recuperar os dados relacionados em uma única consulta otimizada.

### [MEDIUM] Swallowed Exceptions & Silent Bare Except Blocks
File: routes/task_routes.py:62-63
Description: Múltiplos trechos do sistema utilizam blocos genéricos `except:` sem tipagem e sem registrar logs com traceback, retornando apenas mensagens de erro genéricas como `{'error': 'Erro interno'}` ou `{'error': 'Erro ao deletar'}`. O padrão repete-se em `task_routes.py:236-238`, `user_routes.py:130-132, 149-151`, `report_routes.py:186-188, 207-209, 221-223` e `utils/helpers.py:46-50`.
Impact: Supressão silenciosa de falhas de sistema, impedindo observabilidade, diagnóstico de falhas e auditoria pós-incidente em ambientes de produção.
Recommendation: Capturar classes de exceção específicas, registrar o traceback completo via módulo `logging` e unificar o tratamento de erros em um middleware/error handler global (`@app.errorhandler`).

### [MEDIUM] High Cyclomatic Complexity & Deeply Nested Conditionals
File: models/task.py:50-60
Description: O método `is_overdue` na classe `Task` implementa múltiplos níveis de condicionais aninhadas (`if self.due_date: if self.due_date < datetime.utcnow(): if self.status != 'done'...`). Lógica semelhante de verificação de atraso é duplicada de forma dispersa em `task_routes.py:30-39`, `task_routes.py:71-80` e `report_routes.py:33-43, 119-136`.
Impact: Código difícil de ler e manter, com caminhos de execução redundantes, duplicação de regras de negócio entre modelos e controladores e maior propensão a erros sutis.
Recommendation: Refatorar o método utilizando Guard Clauses e expressões booleanas diretas (`return bool(self.due_date and self.due_date < now and self.status not in ('done', 'cancelled'))`), centralizando essa lógica no Model e eliminando duplicações nas rotas.

### [MEDIUM] Destructive Cascade Deletion on Optional Categories & Missing Prior Disassociation
File: routes/report_routes.py:212-225 / models/category.py:13
Description: No endpoint de remoção de categorias (`DELETE /categories/<id>`), a exclusão do registro de categoria apagava em cascata todas as tarefas associadas (via `cascade='all, delete-orphan'`), em vez de validar dependências e desvincular as tarefas dependentes. Como a associação entre tarefa e categoria é puramente opcional (`category_id` anulável), a exclusão de uma categoria secundária não deve destruir o histórico e o ciclo de vida das tarefas pertencentes aos usuários.
Impact: Perda acidental de dados de tarefas dos usuários por efeito colateral imprevisto na remoção de uma categoria organizatória.
Recommendation: Remover `cascade='all, delete-orphan'` do modelo `Category`, implementar a desvinculação prévia explícita no controller (`task.category_id = None`) e declarar `ondelete='SET NULL'` na foreign key de `Task`.

### [LOW] Deprecated APIs (datetime.utcnow)
File: models/user.py:14
Description: O método `datetime.utcnow()` é utilizado como default nos modelos (`user.py:14`, `category.py:11`, `task.py:15-16`) e em cálculos de tempo em `task_routes.py:31, 72, 215, 285`, `report_routes.py:35, 43, 45, 71, 133`, `services/notification_service.py:35` e `utils/helpers.py:38`. Desde o Python 3.12, `datetime.utcnow()` foi formalmente marcado como obsoleto (deprecated).
Impact: Emissão contínua de `DeprecationWarning` nos logs da aplicação e inconsistências no manuseio de fuso horário por gerar objetos de data ingênuos (sem timezone explícito).
Recommendation: Substituir todas as chamadas a `datetime.utcnow()` por `lambda: datetime.now(timezone.utc)` nos modelos e `datetime.now(timezone.utc)` nas rotas e utilitários.

### [LOW] Missing Explicit HTTP Methods on Root Endpoints
File: app.py:22-28
Description: Os endpoints `@app.route('/health')` e `@app.route('/')` em `app.py` não especificam o parâmetro de métodos aceitos (`methods=['GET']`), dependendo do comportamento padrão implícito do Flask.
Impact: Falta de clareza nos contratos da API, permitindo que verbos não intencionais sejam processados ou rejeitados sem semântica explícita.
Recommendation: Declarar explicitamente `methods=['GET']` em todas as rotas da aplicação.

### [LOW] Dead Code & Unused Imports
File: app.py:7
Description: Imports não utilizados estão presentes em diversos arquivos: `import os, sys, json` em `app.py:7`, `import json` em `models/task.py:3`, `import json, os, sys, time` em `routes/task_routes.py:7`, `import json` em `routes/user_routes.py:6` e `routes/report_routes.py:8`, além de `import os, json, sys, math, hashlib` em `utils/helpers.py:3-8`.
Impact: Poluição do escopo global, aumento desnecessário do tempo de carga de módulos e distração durante a leitura e revisão do código.
Recommendation: Remover todos os imports não referenciados e higienizar os módulos.

================================
Total: 11 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]


---

# Re-Auditoria Pós-Refatoração

================================
ARCHITECTURE AUDIT REPORT (POST-REFACTOR)
================================
Project: task-manager-api
Stack:   Python 3.13 + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1 (MVC Architecture)
Files:   26 analyzed (25 aplicação + 1 testes) | ~1749 lines of code

## Summary
RESOLVIDO: 11 | PARCIAL: 0 | NÃO RESOLVIDO: 0
Remaining: CRITICAL: 0 | HIGH: 0 | MEDIUM: 0 | LOW: 0

## Findings Status & Verification

### 1. [CRITICAL] Exposed Hardcoded Sensitive Credentials & Application Secret (SEC-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| SEC-002.a | "Extrair todas as credenciais, segredos e URIs para variáveis de ambiente via arquivo `.env`" | Removidas todas as credenciais literais (`SECRET_KEY`, `SMTP_USER`, `SMTP_PASSWORD`, `DATABASE_URL`) e o fallback estático `default-dev-secret-key-change-me`; `SECRET_KEY` lê `os.getenv('SECRET_KEY')` com chave efêmera (`secrets.token_hex(32)`) apenas em desenvolvimento; `.env.example` documentado sem segredo estático | `config/settings.py:10-44`, `services/notification_service.py:11-15`, `.env.example:1-21` | ✔ |
| SEC-002.b | "criando um módulo centralizador `config/settings.py` responsável pelo carregamento seguro" | Módulo centralizador `config/settings.py` carregando `.env` via `python-dotenv` (`load_dotenv`) e expondo classe `Config` carregada na Application Factory (`create_app`) com `FLASK_DEBUG` padrão `False` | `config/settings.py:5-11,26-44`, `app.py:21-27` | ✔ |
| SEC-002.c | "e validação das variáveis" | Implementado `Config.validate()` e `_parse_int_env()` validando `SECRET_KEY` obrigatória (>= 16 caracteres) em `FLASK_ENV=production`, `SQLALCHEMY_DATABASE_URI` não vazia e faixas válidas (`1..65535`) para `PORT` e `SMTP_PORT`, invocado no boot em `create_app()` | `config/settings.py:16-23,46-75`, `app.py:23-24` | ✔ |

Verificação do Impact:
- Impact original: "Qualquer acesso ao repositório expõe credenciais de envio de e-mail e permite forjar tokens de sessão e cookies criptografados."
- Varredura estática: `re.search(r'super-secret-key-123|taskmanager@gmail\.com|senha123|default-dev-secret-key')` em todos os 25 arquivos `.py` da aplicação → 0 ocorrências (`.env` não rastreado no git; apenas `.env.example` com placeholders vazios).
- Reprodução dinâmica: `InvalidProdConfig.validate()` com `FLASK_ENV='production'` e `SECRET_KEY=''` em `test_12_config_validation_and_zero_deprecation_warnings` → levantou `ValueError`; boot em `PORT=5102` com `SECRET_KEY` via ambiente → `GET /health` HTTP 200.
- Conclusão: Impact não reproduzível — nenhuma credencial hardcoded presente no código-fonte e boot em produção falha explicitamente sem `SECRET_KEY` forte.

---

### 2. [HIGH] Direct Database Operations in Routes / Missing Controller Layer (ARCH-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-002.a | "Implementar a camada `controllers/` (`task_controller.py`, `user_controller.py`, `category_controller.py`, `report_controller.py`)" | Criados os 4 controllers dedicados (`TaskController`, `UserController`, `CategoryController`, `ReportController`) exportados em `controllers/__init__.py` | `controllers/task_controller.py:24-267`, `controllers/user_controller.py:18-201`, `controllers/category_controller.py:12-109`, `controllers/report_controller.py:11-149`, `controllers/__init__.py:1-6` | ✔ |
| ARCH-002.b | "mantendo as rotas restritas à recepção de requisições HTTP, validação de schema e repasse para os controladores/modelos" | Blueprints em `routes/` (`task_routes.py`, `user_routes.py`, `category_routes.py`, `report_routes.py`) sem nenhuma query ou operação `db.session`; rotas extraem JSON com `request.get_json(silent=True)` e delegam integralmente aos controllers; `/health` usa `check_connection()` de `database.py` | `routes/task_routes.py:1-58`, `routes/user_routes.py:1-49`, `routes/category_routes.py:1-30`, `routes/report_routes.py:1-16`, `app.py:37-50` | ✔ |

Verificação do Impact:
- Impact original: "Forte acoplamento entre o protocolo de transporte HTTP e a persistência de dados. Inviabiliza testes unitários isolados das regras de negócio sem mockar o ciclo de vida HTTP do Flask."
- Varredura estática: `re.search(r'\.query\b|db\.session\b')` em `routes/*.py` → 0 ocorrências.
- Reprodução dinâmica: Todos os 22 endpoints registrados nos 4 Blueprints e em `app.py` validados via HTTP em `PORT=5102` e via `unittest` (12/12 testes passaram); payload vazio `POST /tasks {}` retorna HTTP 400 `{'error': 'Dados inválidos'}`.
- Conclusão: Impact não reproduzível — camada de rotas completamente desacoplada da persistência de dados.

---

### 3. [HIGH] Broken Cryptography & Password Exposure in DTO (SEC-003)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| SEC-003.a | "Migrar o hashing de senhas para `werkzeug.security.generate_password_hash` e `check_password_hash` (utilizando PBKDF2/scrypt com salt)" | Removido `import hashlib` e eliminado totalmente o fallback MD5 legado de `check_password()`; `set_password()` rejeita senha vazia (`ValueError`) e gera hash seguro com salt via `generate_password_hash`; `check_password()` valida exclusivamente prefixos `scrypt:`/`pbkdf2:` via `check_password_hash` | `models/user.py:2,30-42` | ✔ |
| SEC-003.b | "Remover o campo `'password'` do método de serialização `to_dict()` e nunca retornar credenciais em payloads de saída" | Campo `'password'` removido de `User.to_dict()`; todos os endpoints de usuário e login serializam exclusivamente via `user.to_dict()` | `models/user.py:19-28`, `controllers/user_controller.py:31,42,86,134,199` | ✔ |
| SEC-003.c | "Eliminar senhas triviais hardcoded no seed (Padrão 13)" | Substituídas senhas literais `'1234'`, `'abcd'`, `'pass'` em `seed.py` por `_resolve_seed_password()`, que lê `SEED_*_PASSWORD` do ambiente ou gera senha aleatória segura via `secrets.token_urlsafe(12)` | `seed.py:11-23,35,42,49` | ✔ |

Verificação do Impact:
- Impact original: "Vulnerabilidade severa à quebra de senhas por tabelas rainbow e ataques de dicionário. Exposição desnecessária de dados confidenciais do usuário em respostas da API REST."
- Varredura estática: `re.search(r'hashlib|md5')` em todos os arquivos da aplicação → 0 ocorrências; `re.search(r"'password'\s*:\s*self\.password")` → 0 ocorrências; `re.search(r"set_password\(\s*['\"](1234|abcd|pass|123456)['\"]\s*\)")` → 0 ocorrências.
- Reprodução dinâmica: `GET /users` (`has_password_field=False`), `GET /users/1` (`has_password_field=False`), `POST /users` (`has_password_field=False`), `POST /login` com credencial válida (`HTTP 200`, `has_password_field=False`), `POST /login` com antiga senha trivial `'1234'` (`HTTP 401`); em `test_08_login_and_password_hashing`, usuário com hash MD5 legado `81dc9bdb52d04dc20036dbd8313ed055` retorna `check_password('1234') == False` e `set_password('')` levanta `ValueError`.
- Conclusão: Impact não reproduzível — MD5 e exposição de senha em DTOs totalmente eliminados.

---

### 4. [HIGH] Unsafe Deletion & Manual Cascade without Database Constraint (DATA-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| DATA-001.a | "Remover limpeza manual iterativa de tarefas em `delete_user`" | `UserController.delete_user` executa apenas `db.session.delete(user)` + `db.session.commit()` em transação atômica, sem loop manual | `controllers/user_controller.py:141-155` | ✔ |
| DATA-001.b | "Configurar cascade formal no relacionamento SQLAlchemy (`relationship('Task', cascade='all, delete-orphan')`)" | Relacionamento `User.tasks` configurado com `cascade='all, delete-orphan'` | `models/user.py:17` | ✔ |
| DATA-001.c | "e aplicar integridade referencial nativa no banco de dados, delegando a regra de integridade para a camada de persistência" | Declarado `db.ForeignKey('users.id', ondelete='CASCADE')` em `Task.user_id` **e** ativado `PRAGMA foreign_keys=ON` via `@event.listens_for(Engine, 'connect')` em `database.py` para todas as conexões SQLite | `models/task.py:14`, `database.py:12-19` | ✔ |

Verificação do Impact:
- Impact original: "Risco iminente de corrupção relacional e geração de registros órfãos na tabela `tasks` caso exclusões ocorram via outros pontos do sistema ou caso a execução falhe no meio da iteração."
- Varredura estática: `re.search(r'db\.session\.delete\(t\)')` → 0 ocorrências.
- Reprodução dinâmica: (1) Via HTTP em `PORT=5102`: criado usuário 4 + task 12 → `DELETE /users/4` (HTTP 200) → `GET /tasks/12` retorna HTTP 404; (2) Em `test_11_user_deletion_cascade_orm_and_native_sqlite`: confirmado `PRAGMA foreign_keys == 1`, executado SQL direto `DELETE FROM users WHERE id = :uid` (contornando ORM) → `Task.query.filter_by(user_id=uid).count() == 0`.
- Conclusão: Impact não reproduzível — tanto exclusão via ORM quanto exclusão SQL direta mantêm 0 registros órfãos.

---

### 5. [MEDIUM] N+1 Query Problem in Entity Listings & Aggregations (PERF-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| PERF-001.a | "Utilizar `joinedload` ou queries com `JOIN` em `GET /tasks`" | `TaskController.get_all_tasks()` usa `Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()` em consulta única | `controllers/task_controller.py:27-37` | ✔ |
| PERF-001.b | "e agregações agrupadas (`GROUP BY`) em `GET /categories`" | `CategoryController.get_all_categories()` usa `outerjoin(Task)` + `func.count(Task.id)` + `group_by(Category.id)` em consulta única | `controllers/category_controller.py:15-28` | ✔ |
| PERF-001.c | "Otimizar listagem de usuários e agregações de relatórios/estatísticas com `JOIN` e `GROUP BY`" | `UserController.get_all_users()` e `ReportController.get_summary_report()` usam `outerjoin(Task)` + `group_by(User.id)`; contagens por status/prioridade em `ReportController.get_summary_report()` e `TaskController.get_task_stats()` consolidadas com `GROUP BY` | `controllers/user_controller.py:21-34`, `controllers/report_controller.py:19-28,59-72`, `controllers/task_controller.py:238-245` | ✔ |

Verificação do Impact:
- Impact original: "Explosão geométrica na quantidade de requisições enviadas ao banco de dados (1 + 2N queries no caso de tarefas)."
- Varredura estática: `re.search(r'(User|Category|Task)\.query\.get\(')` → 0 ocorrências.
- Reprodução dinâmica: Listener SQLAlchemy `before_cursor_execute` contando instruções `SELECT` sobre base populada (3 usuários, 4 categorias, 10 tasks): `GET /tasks` → **1** SELECT (antes: $1 + 2N = 21$); `GET /categories` → **1** SELECT (antes: $1 + N = 5$); `GET /users` → **1** SELECT (antes: $1 + N = 4$); `GET /tasks/stats` → **2** SELECTs (antes: 6); `GET /reports/summary` → **8** SELECTs constantes $O(1)$ (zero queries em loop por usuário/categoria).
- Conclusão: Impact não reproduzível — crescimento de queries deixou de escalar com $N$.

---

### 6. [MEDIUM] Swallowed Exceptions & Silent Bare Except Blocks (CODE-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-002.a | "Capturar classes de exceção específicas" | Eliminados todos os `except:` genéricos, os `except Exception` em controllers/services e os `except ValueError: pass` silenciosos; controllers capturam `SQLAlchemyError`, `search_tasks` registra `logger.warning` para filtros inválidos, `NotificationService` captura `(smtplib.SMTPException, OSError)` e `parse_date` captura `ValueError` | `controllers/task_controller.py:72,111,147,186,202,225,231`, `controllers/user_controller.py:87,135,152`, `controllers/category_controller.py:53,83,106`, `services/notification_service.py:31`, `utils/helpers.py:40` | ✔ |
| CODE-002.b | "registrar o traceback completo via módulo `logging`" | Todos os blocos de erro registram stacktrace completo com `logger.error(..., exc_info=True)` | `controllers/task_controller.py:113,188,204`, `controllers/user_controller.py:89,137,154`, `controllers/category_controller.py:55,85,108`, `services/notification_service.py:32`, `middlewares/error_handler.py:24,33` | ✔ |
| CODE-002.c | "e unificar o tratamento de erros em um middleware/error handler global (`@app.errorhandler`)" | Middleware `middlewares/error_handler.py` registrado em `create_app()` tratando `HTTPException`, `SQLAlchemyError` (com rollback) e `Exception` com resposta JSON uniforme e sem vazar stacktrace quando `DEBUG=False` | `middlewares/error_handler.py:10-38`, `app.py:34` | ✔ |

Verificação do Impact:
- Impact original: "Supressão silenciosa de falhas de sistema, impedindo observabilidade, diagnóstico de falhas e auditoria pós-incidente."
- Varredura estática: `re.search(r'^\s*except\s*:')` → 0 ocorrências; `re.search(r'^\s*except\s+Exception\b')` fora de `middlewares/` → 0 ocorrências; `re.search(r'^\s*pass\s*$')` → 0 ocorrências.
- Reprodução dinâmica: Rota de teste levantando `RuntimeError('Simulated unexpected failure')` capturada pelo `@app.errorhandler(Exception)` → logou traceback completo em `middlewares.error_handler` e retornou HTTP 500 `{'details': 'Consulte os logs do servidor', 'error': 'Erro interno do servidor'}`; `GET /tasks/search?q=autenticacao&priority=abc` logou `WARNING` estruturado sem suprimir silenciosamente.
- Conclusão: Impact não reproduzível — exceções específicas tratadas com traceback completo e falhas inesperadas centralizadas no error handler global.

---

### 7. [MEDIUM] High Cyclomatic Complexity & Deeply Nested Conditionals (CODE-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-001.a | "Refatorar o método utilizando Guard Clauses e expressões booleanas diretas (`return bool(self.due_date and self.due_date < now and self.status not in ('done', 'cancelled'))`)" | `Task.is_overdue()` refatorado com Guard Clause linear e expressão booleana direta; cálculo de dias em atraso encapsulado em `Task.days_overdue()` com helper `_current_reference_time()` | `models/task.py:48-65` | ✔ |
| CODE-001.b | "centralizando essa lógica no Model e eliminando duplicações nas rotas" | Todas as verificações de atraso nos controllers delegam exclusivamente a `t.is_overdue()` e `t.days_overdue()`, com 0 duplicações em `routes/` | `controllers/task_controller.py:33,45,256`, `controllers/user_controller.py:174`, `controllers/report_controller.py:43,46,129` | ✔ |

Verificação do Impact:
- Impact original: "Código difícil de ler e manter, com caminhos de execução redundantes, duplicação de regras de negócio entre modelos e controladores."
- Varredura estática: `re.search(r'due_date\s*<\s*datetime')` em todos os arquivos da aplicação → 0 ocorrências.
- Reprodução dinâmica: `GET /tasks/1` → `overdue=True`; `GET /tasks/stats` → `overdue=2`; `GET /reports/summary` → `overdue.count=2` com `days_overdue` consistente em todas as rotas.
- Conclusão: Impact não reproduzível — regra de atraso centralizada no Model sem aninhamento excessivo nem duplicações.

---

### 8. [MEDIUM] Destructive Cascade Deletion on Optional Categories & Missing Prior Disassociation (DATA-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| DATA-002.a | "Remover `cascade='all, delete-orphan'` do modelo `Category`" | Relacionamento `Category.tasks` declarado sem `cascade` destrutivo | `models/category.py:15` | ✔ |
| DATA-002.b | "implementar a desvinculação prévia explícita no controller (`task.category_id = None`)" | `CategoryController.delete_category()` consulta tarefas vinculadas, registra log e atribui `task.category_id = None` antes de `db.session.delete(cat)` | `controllers/category_controller.py:89-105` | ✔ |
| DATA-002.c | "e declarar `ondelete='SET NULL'` na foreign key de `Task`" | `Task.category_id` declara `db.ForeignKey('categories.id', ondelete='SET NULL')` com `nullable=True`, efetivamente aplicado no SQLite via `PRAGMA foreign_keys=ON` | `models/task.py:15`, `database.py:12-19` | ✔ |

Verificação do Impact:
- Impact original: "Perda acidental de dados de tarefas dos usuários por efeito colateral imprevisto na remoção de uma categoria organizatória."
- Varredura estática: `re.search(r'cascade\s*=')` em `models/category.py` → 0 ocorrências.
- Reprodução dinâmica: (1) Via HTTP em `PORT=5102`: criada categoria 5 + task 11 vinculada → `DELETE /categories/5` (HTTP 200) → `GET /tasks/11` retorna HTTP 200 com `category_id=None`; (2) Via SQL direto no SQLite (`PRAGMA foreign_keys=1`): `DELETE FROM categories WHERE id = 1` (que possuía 6 tarefas) → todas as 10 tarefas permanecem preservadas e as 6 tarefas recebem `category_id IS NULL`.
- Conclusão: Impact não reproduzível — remoção de categoria nunca apaga tarefas, nem via API nem via SQL direto.

---

### 9. [LOW] Deprecated APIs (datetime.utcnow) (DEP-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| DEP-001.a | "Substituir todas as chamadas a `datetime.utcnow()` por `lambda: datetime.now(timezone.utc)` nos modelos" | Todos os defaults `created_at`/`updated_at` em `User`, `Category` e `Task` usam `lambda: datetime.now(timezone.utc)` | `models/user.py:15`, `models/category.py:13`, `models/task.py:16-21` | ✔ |
| DEP-001.b | "e `datetime.now(timezone.utc)` nas rotas e utilitários" | Todas as chamadas de timestamp/cálculo em `app.py`, `controllers/`, `services/`, `models/` e `seed.py` utilizam `datetime.now(timezone.utc)` | `app.py:49`, `models/task.py:49`, `controllers/task_controller.py:180`, `controllers/report_controller.py:16`, `services/notification_service.py:43`, `seed.py:81` | ✔ |

Verificação do Impact:
- Impact original: "Emissão contínua de `DeprecationWarning` nos logs da aplicação e inconsistências no manuseio de fuso horário."
- Varredura estática: `re.search(r'utcnow')` em todos os 26 arquivos `.py` do projeto → 0 ocorrências.
- Reprodução dinâmica: Execução do servidor em `PORT=5102` com `python -W default app.py` e suíte `python -W default -m unittest` (incluindo `test_12_config_validation_and_zero_deprecation_warnings` capturando `DeprecationWarning`) → 0 `DeprecationWarning` emitidos.
- Conclusão: Impact não reproduzível — APIs deprecated totalmente removidas.

---

### 10. [LOW] Missing Explicit HTTP Methods on Root Endpoints (ARCH-004)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-004.a | "Declarar explicitamente `methods=['GET']` em `/health` e `/`" | Ambas as rotas raiz em `app.py` declaram `methods=['GET']` explicitamente | `app.py:42,52` | ✔ |
| ARCH-004.b | "em todas as rotas da aplicação" | Todas as 22 rotas (`app.py` + `routes/task_routes.py`, `user_routes.py`, `category_routes.py`, `report_routes.py`) declaram `methods=[...]` explicitamente | `app.py:42,52`, `routes/task_routes.py:7,13,19,26,33,39,55`, `routes/user_routes.py:7,13,19,26,33,39,45`, `routes/category_routes.py:7,13,20,27`, `routes/report_routes.py:7,13` | ✔ |

Verificação do Impact:
- Impact original: "Falta de clareza nos contratos da API, permitindo que verbos não intencionais sejam processados ou rejeitados sem semântica explícita."
- Varredura estática: Busca por `@\w+\.route\(` sem `methods=` em todos os 25 arquivos `.py` da aplicação → 22 rotas declaradas, 0 sem `methods=`.
- Reprodução dinâmica: `GET /` → HTTP 200; `GET /health` → HTTP 200; `POST /health` → HTTP 405 Method Not Allowed.
- Conclusão: Impact não reproduzível — 100% das rotas possuem métodos HTTP explícitos.

---

### 11. [LOW] Dead Code & Unused Imports (CODE-003)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-003.a | "Remover todos os imports não referenciados" | Removidos todos os imports não utilizados em toda a base (incluindo os residuais `db`/`logging` em `report_controller.py`, `hashlib` em `models/user.py`, `re` em `user_controller.py` e `os`/`datetime`/`db` em `tests/test_api.py`) | Verificação AST em todos os 26 arquivos `.py` | ✔ |
| CODE-003.b | "e higienizar os módulos" | Removidas funções mortas sem chamadores de `utils/helpers.py` (`format_date`, `generate_id`, `log_action`, `process_task_data`) e integrados validadores/constantes de domínio (`VALID_STATUSES`, `VALID_ROLES`, `MIN_TITLE_LENGTH`, `MAX_TITLE_LENGTH`, `MIN_PASSWORD_LENGTH`, `PRIORITY_MIN`, `PRIORITY_MAX`, `DEFAULT_PRIORITY`, `DEFAULT_COLOR`, `validate_email`, `sanitize_string`, `calculate_percentage`, `parse_date`, `is_valid_color`) em `models/` e `controllers/` | `utils/helpers.py:1-46`, `models/task.py:3`, `models/category.py:3`, `controllers/task_controller.py:10-19`, `controllers/user_controller.py:8-13`, `controllers/category_controller.py:7`, `controllers/report_controller.py:8` | ✔ |

Verificação do Impact:
- Impact original: "Poluição do escopo global, aumento desnecessário do tempo de carga de módulos e distração durante a leitura e revisão do código."
- Varredura estática: Análise AST (`ast.Import` / `ast.ImportFrom` vs `ast.Name`) nos 26 arquivos `.py` (incluindo `tests/`) → 0 imports não utilizados.
- Reprodução dinâmica: Execução completa da suíte de testes (`unittest`) e boot da aplicação sem erros de importação ou símbolos órfãos.
- Conclusão: Impact não reproduzível — todos os módulos higienizados com 0 imports não utilizados e sem código morto.

---

## Validação de Regressão
- Boot: `PORT=5102 HOST=127.0.0.1 DATABASE_URL=sqlite:///.../live_verify_tasks.db SECRET_KEY=... python -W default app.py` após `seed.py` → inicializou sem erros e sem `DeprecationWarning` (processo encerrado ao final).
- Endpoints principais (HTTP em `http://127.0.0.1:5102`):
  - `GET /` → 200 (`{"message": "Task Manager API", "version": "1.0"}`)
  - `GET /health` → 200 (`{"database": "connected", "status": "ok", "timestamp": "..."}`) | `POST /health` → 405
  - `GET /tasks` → 200 (10 tasks com `user_name`, `category_name`, `overdue`; 1 query SQL)
  - `GET /tasks/1` → 200 (`overdue=True`) | `GET /tasks/stats` → 200 | `GET /tasks/search?q=JWT` → 200 (1 resultado)
  - `POST /tasks` (payload vazio `{}`) → 400 (`{"error": "Dados inválidos"}`)
  - `GET /users` → 200 (3 usuários, sem campo `password`; 1 query SQL) | `GET /users/1` → 200 (sem `password`)
  - `POST /users` → 201 (sem `password`) | `DELETE /users/<id>` → 200 (task vinculada removida em cascata → `GET /tasks/<id>` 404)
  - `POST /login` (senha válida do seed) → 200 (sem `password`) | `POST /login` (senha trivial antiga `'1234'`) → 401
  - `GET /categories` → 200 (4 categorias; 1 query SQL) | `POST /categories` → 201 | `DELETE /categories/<id>` → 200 (task vinculada preservada com `category_id=None`)
  - `GET /reports/summary` → 200 (8 queries SQL constantes) | `GET /reports/user/1` → 200
- Testes automatizados: `task-manager-api\venv\Scripts\python.exe -W default -m unittest discover -s task-manager-api\tests -v` → `Ran 12 tests in 1.428s — OK` (0 `DeprecationWarning`).

================================
Total: 0 remaining findings
================================
