================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 7 | HIGH: 4 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] Endpoint runs arbitrary SQL sent in the request
Pattern: AP-01
Principle: N/A
File: app.py:59-78
Description: `POST /admin/query` takes `sql` from the JSON body and passes it straight to `cursor.execute(query)`. Statements that are not `SELECT` are committed. The route has no access control.
Impact: Anyone who can reach the port can read every table (including plain-text passwords), change data or drop tables.
Recommendation: Remove the endpoint (T-01).

### [CRITICAL] SQL built by string concatenation with request values
Pattern: AP-01
Principle: N/A
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155-166, 174, 188, 192, 220, 224, 279-281, 289-297
Description: Almost every query concatenates values into SQL. Values that come straight from the body or query string: `login_usuario` (email, senha, 109-111), `criar_produto`/`atualizar_produto` (nome, descricao, categoria), `criar_usuario` (nome, email, senha), `atualizar_status_pedido` (status, validated against a list first, so lower risk), `buscar_produtos` (`q`, `categoria`, 291-293), `criar_pedido` (`produto_id`, `quantidade` from JSON, which may be strings). The ids that come from `<int:...>` routes are already integers, so they carry lower risk, but they use the same pattern.
Impact: `POST /login` with `email = "x' OR 1=1 --"` logs in as the first user (the admin). `GET /produtos/busca?q=` can run `UNION SELECT` to read the `usuarios` table. A name containing `'` makes product creation fail with a 500.
Recommendation: Use `?` placeholders with separate parameters in every query (T-01).

### [CRITICAL] Destructive and administrative routes have no authentication
Pattern: AP-05
Principle: N/A
File: app.py:47-57; app.py:28; app.py:14-16, 18, 24, 26; controllers.py:167-186
Description: `POST /admin/reset-db` deletes every table with no check. `GET /relatorios/vendas`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status` and product create/update/delete are open. `POST /login` checks the password but issues no token, so no route can verify who is calling. `POST /pedidos` creates an order for any `usuario_id` sent in the body.
Impact: Any client can wipe the database, read every user and order, change prices or approve and cancel orders.
Recommendation: Make `/login` return a signed, expiring token (`itsdangerous`, already installed with Flask). Add an auth middleware that requires `Authorization: Bearer <token>`: admin role for the admin routes, owner or admin for user-scoped routes (T-05).

### [CRITICAL] Passwords and the secret key exposed in responses
Pattern: AP-03
Principle: N/A
File: models.py:83, 99; controllers.py:284-289
Description: `get_todos_usuarios` and `get_usuario_por_id` serialize the `senha` column, so `GET /usuarios` and `GET /usuarios/<id>` return every password. `GET /health` returns `secret_key`, `db_path` and `debug`.
Impact: One unauthenticated GET discloses every user's credentials and the Flask signing key.
Recommendation: Use a user serializer without `senha`. Remove `secret_key`, `db_path` and `debug` from `/health` (T-03).

### [CRITICAL] Passwords stored and compared in plain text
Pattern: AP-04
Principle: N/A
File: models.py:109-111, 126-129; database.py:75-83
Description: `criar_usuario` inserts the password as received. `login_usuario` compares it in SQL (`senha = '...'`). The seed inserts plain-text passwords (`admi****`, `1234****`, `senh****`).
Impact: Any read access to the database (see the two findings above) discloses reusable passwords.
Recommendation: Hash with `werkzeug.security.generate_password_hash` (installed with Flask). Check with `check_password_hash` in the model or service, not in SQL. Accept existing plain-text rows and rehash them on the next successful login (T-04).

### [CRITICAL] Hardcoded secret key
Pattern: AP-02
Principle: N/A
File: app.py:7; controllers.py:289
Description: `SECRET_KEY = "minh****"` is a literal in the code, and the health check repeats it.
Impact: The key is in the Git history. Anyone who has it can forge signed data, including the tokens recommended above.
Recommendation: Read `SECRET_KEY` from the environment in a config module. Use a random development default and log a warning when it is missing. Add `.env.example` (T-02).

### [CRITICAL] God modules: app, controllers and models each mix layers and domains
Pattern: AP-06
Principle: MVC, SRP
File: app.py:1-88; controllers.py:1-292; models.py:1-314
Description: `app.py` holds configuration (7-9), routing (11-30), inline handlers with data access and serialization (32-78), and startup. `models.py` serves 4 domains (products, users, orders, reports) and mixes SQL, record → dict serialization and business rules (order total and stock deduction 133-169, discount policy 256-262). `controllers.py` serves 5 domains and mixes validation, business lists (categories, statuses), notifications and direct SQL (health_check).
Impact: You cannot change or test one domain or one rule without touching the shared files. Every change risks the others.
Recommendation: Split per domain into `models/`, `services/`, `controllers/` and `routes/` (Blueprints). Assemble them in `create_app()`, and keep `python app.py` as the entry point (T-06).

### [HIGH] Business logic, SQL and notifications in the wrong layer
Pattern: AP-07
Principle: MVC, SRP
File: app.py:47-78; controllers.py:264-292, 208-210, 247-250, 52-54, 242; models.py:133-169, 256-262
Description: Route handlers in `app.py` and `health_check` in the controller run SQL directly. `criar_pedido` (model) computes the order total and deducts stock. `relatorio_vendas` (model) applies the discount policy. The controllers "send" email, SMS and push notifications inline. Valid categories and statuses are defined in the controllers.
Impact: The pricing, stock and discount rules cannot be tested without a database and HTTP. Notifications cannot be replaced or mocked.
Recommendation: Move SQL into models and create `pedido_service` (total, stock, transaction), `relatorio_service` (discount) and an injected `notification_service`. Put the domain constants next to their model (T-07).

### [HIGH] Global shared connection and hard-wired dependencies
Pattern: AP-08
Principle: DIP
File: database.py:4-11; models.py:1; controllers.py:3; app.py:4
Description: A single module-level `db_connection` with `check_same_thread=False` is shared by every request and thread. Every module imports `get_db` directly, so nothing can be replaced in tests.
Impact: Concurrent requests share one connection and one transaction. An uncommitted write left by a failed request is committed by the next request that calls `commit()`. Tests cannot use another database.
Recommendation: Open a connection per request (`flask.g`), close it in `teardown_appcontext`, and take the database path from config through `create_app()` (T-08).

### [HIGH] Debug mode always on, exposed on 0.0.0.0, open CORS, scattered configuration
Pattern: AP-09
Principle: N/A
File: app.py:8-9, 88; database.py:5; controllers.py:285-288
Description: `DEBUG = True` and `app.run(host="0.0.0.0", debug=True)` enable the Werkzeug interactive debugger on every network interface. `CORS(app)` allows any origin. The port, database path, version and environment are literals spread across 3 files.
Impact: With the debugger on, any exception page can become remote code execution. Any website can call the API from a visitor's browser.
Recommendation: Centralize in `config.py` from environment variables (`FLASK_DEBUG` off by default, `PORT`, `DATABASE_PATH`, `CORS_ORIGINS`). Keep `0.0.0.0` and port 5000 as the defaults so the run command is unchanged (T-09).

### [HIGH] Missing and inconsistent input validation that corrupts data
Pattern: AP-11
Principle: N/A
File: controllers.py:64-96, 43-50, 111-121, 167-174, 188-201, 237-245, 146-158; models.py:139-146
Description: `POST /pedidos` does not validate `quantidade`: a negative value passes the stock check, produces a negative total and **increases** stock. `usuario_id` is never checked to exist. A missing `produto_id` key raises KeyError (500). `PUT /produtos/<id>` skips the name-length and category rules that `POST` applies. `preco` and `estoque` are not type-checked (`"abc" < 0` raises TypeError, 500). `float(preco_min)` with an invalid value causes a 500. `login` and `atualizar_status_pedido` call `dados.get` on a missing body (500). `PUT /pedidos/<id>/status` returns 200 for an order that does not exist.
Impact: Clients can corrupt stock and revenue figures. Invalid input returns 500 instead of 4xx.
Recommendation: Add validators per domain, shared by create and update. Check types and ranges (`quantidade` an integer > 0), check that the user and order exist, and return 400 or 404 (T-11).

### [MEDIUM] N+1 queries in order listings and repeated counts in the report
Pattern: AP-10
Principle: N/A
File: models.py:171-201, 203-233, 239-254, 139-160
Description: `get_todos_pedidos` and `get_pedidos_usuario` run 1 query for orders, 1 per order for items and 1 per item for the product name. `relatorio_vendas` runs 5 separate aggregate queries. `criar_pedido` reads each product twice.
Impact: 100 orders with 3 items each generate 1 + 100 + 300 = 401 queries per `GET /pedidos`.
Recommendation: Fetch items with a single `JOIN` on `produtos` for all listed orders and group them in Python. Compute the report with one `COUNT/SUM ... GROUP BY status` query (T-10).

### [MEDIUM] Repeated try/except, internal errors returned to clients, false success
Pattern: AP-12
Principle: N/A
File: controllers.py:6-12, 15-22, 25-62, 65-96, 99-109, 112-126, 129-134, 137-144, 147-165, 168-186, 189-220, 223-227, 230-235, 238-255, 258-262, 265-292; app.py:77-78; models.py:63, 70, 283
Description: All 16 handlers repeat `except Exception as e: return {"erro": str(e)}, 500`. There is no `errorhandler`. Raw exception text (including SQL errors) goes to the client. `/health` uses a different error format (`status`/`detalhes`). `atualizar_produto`, `deletar_produto` and `atualizar_status_pedido` always return `True`, even when no row changed.
Impact: Internal details (SQL, table names) leak, and clients see inconsistent error shapes.
Recommendation: Use a central error handler (domain errors mapped to 4xx, unexpected errors logged and returned as a generic 500 with the same `{"erro": ...}` shape). Models return the affected row count (T-12).

### [MEDIUM] Duplicated mapping, queries and validation
Pattern: AP-13
Principle: N/A
File: models.py:12-21, 31-40, 304-313; models.py:79-86, 95-102; models.py:171-201 vs 203-233; controllers.py:28-50 vs 72-90
Description: The product row → dict mapping appears 3 times and the user mapping twice. `get_pedidos_usuario` and `get_todos_pedidos` are identical except for the WHERE clause. The product validation is copied between create and update, and the copies have already diverged (update lacks the name-length and category checks).
Impact: Fixes are applied in one copy and missed in the others, as the validation drift shows.
Recommendation: Write one serializer per entity, one order query with an optional filter, and one product validator (T-13).

### [MEDIUM] Order creation has no transaction or stock guard; deletes leave orphans
Pattern: AP-14
Principle: N/A
File: models.py:133-169, 65-70; database.py:36-53
Description: `criar_pedido` reads stock, then inserts the order, its items and the stock updates in separate statements. There is no rollback on failure, and `UPDATE estoque = estoque - n` has no `estoque >= n` condition. `deletar_produto` removes products referenced by `itens_pedido`. The schema has no foreign keys.
Impact: Two concurrent orders can oversell stock. A failure halfway leaves a partial order on the shared connection. Deleted products show up as "Desconhecido" in past orders.
Recommendation: Run the order in one transaction (`with conn:`) in `pedido_service`, use a conditional stock update with a row-count check, and roll back on error. Keep product deletion as it is (changing it would change the contract) and document it (T-14).

### [LOW] Magic numbers and strings
Pattern: AP-16
Principle: N/A
File: models.py:257-262, 150, 247-253; controllers.py:47-50, 52, 242
Description: Discount thresholds (10000/5000/1000) and rates (0.1/0.05/0.02), the name limits 2 and 200, the category list and the status list are literals inside the logic. Status strings are repeated in models and controllers.
Impact: Changing a policy means finding every literal.
Recommendation: Use named constants next to the model or service that owns them (T-16).

### [LOW] Built-in shadowing and numbered names
Pattern: AP-17
Principle: N/A
File: controllers.py:14, 56, 64, 98, 136, 160; models.py:24, 54, 65, 89, 187, 191, 219, 223
Description: Parameters and locals named `id` shadow the built-in. `cursor2` and `cursor3` are numbered names.
Impact: Readability suffers, and `id()` is unusable in those scopes.
Recommendation: Rename the internal variables (`produto_id`, `usuario_id`, `itens_cursor`). Route parameter names stay internal and JSON fields do not change (T-17).

### [LOW] Unused imports
Pattern: AP-18
Principle: N/A
File: database.py:2; models.py:2
Description: `import os` (database.py) and `import sqlite3` (models.py) are never used.
Impact: Noise that misleads readers about dependencies.
Recommendation: Remove them (T-18).

### [LOW] print used as logging, including personal data
Pattern: AP-19
Principle: N/A
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86
Description: 19 `print` calls with no level or context. Lines 161, 179 and 182 log user emails, and the "notifications" are only prints.
Impact: Logs cannot be filtered or routed, and personal data ends up on stdout.
Recommendation: Use the `logging` module with module loggers and levels, without logging emails. Notifications go through `notification_service`, which logs (T-19).

## Deprecated APIs
No deprecated APIs identified. (Searched the catalog list. Importing with `python -W default` under Flask 3.1.1 produced no warnings.)

## Contract changes
1. `POST /admin/query`: **removed** (now 404). It runs arbitrary SQL.
2. `GET /usuarios`, `GET /usuarios/<id>`: field `senha` removed from each user.
3. `GET /health`: fields `secret_key`, `db_path` and `debug` removed. `status`, `database`, `counts`, `versao` and `ambiente` stay.
4. `POST /login`: response `dados` gains a `token` field (added; existing fields unchanged).
5. Authentication required (`Authorization: Bearer <token>`; 401 without or with an invalid token, 403 without permission):
   - Admin only: `POST /admin/reset-db`, `GET /relatorios/vendas`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`.
   - Owner or admin: `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `POST /pedidos` (the `usuario_id` in the body must match the token unless the caller is an admin).
   - Still public: `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login`.
6. Input previously accepted now rejected with 400 or 404: `PUT /produtos/<id>` applies the same name-length and category rules as `POST`. `POST /pedidos` rejects a `quantidade` that is not an integer > 0, a missing `produto_id`, and a `usuario_id` that does not exist. `PUT /pedidos/<id>/status` returns 404 for an order that does not exist (was 200).
7. Invalid input that caused a 500 now returns 400 (non-numeric `preco`/`estoque`/`preco_min`/`preco_max`, missing body on `/login` and the status update). Unexpected 500s return a generic `{"erro": "Erro interno do servidor"}` instead of the exception text, and `/health` errors use the same shape.
8. CORS: allowed origins come from `CORS_ORIGINS` (default: `http://localhost:3000,http://localhost:5000`). Browsers on other origins are blocked. Non-browser clients are unaffected.
9. Passwords are stored hashed. Existing plain-text passwords keep working and are rehashed on the next login. No response change beyond item 2.
10. Direct result of the parameterized queries (AP-01), recorded during Phase 3: `POST /login` with an SQL-injection payload in `email` now returns 401 (it used to log in as the admin). Text containing `'` (for example `"Livro D'Avila"`) is now stored correctly (201) instead of failing with a 500.

## Proposed structure
```
code-smells-project/
├── app.py                         # entry point: `python app.py` unchanged; calls create_app()
├── .env.example                   # SECRET_KEY, FLASK_DEBUG, PORT, DATABASE_PATH, CORS_ORIGINS
├── requirements.txt
├── config.py                      # reads and validates environment variables
├── database.py                    # per-request connection, schema creation
├── seed.py                        # sample data (still runs automatically when the DB is empty)
├── models/
│   ├── produto_model.py
│   ├── usuario_model.py
│   ├── pedido_model.py
│   └── relatorio_model.py
├── services/
│   ├── auth_service.py            # password hashing, token issue/verify
│   ├── pedido_service.py          # total, stock, transaction
│   ├── relatorio_service.py       # discount policy
│   └── notification_service.py    # email/SMS/push (logs), injected
├── validators/
│   ├── produto_validator.py
│   ├── usuario_validator.py
│   └── pedido_validator.py
├── views/
│   └── serializers.py             # row → JSON, without sensitive fields
├── controllers/
│   ├── produto_controller.py
│   ├── usuario_controller.py
│   ├── pedido_controller.py
│   ├── relatorio_controller.py
│   ├── health_controller.py
│   └── admin_controller.py
├── routes/
│   └── *_routes.py                # one Blueprint per domain
└── middlewares/
    ├── error_handler.py
    └── auth.py
```

================================
Total: 19 findings
================================
