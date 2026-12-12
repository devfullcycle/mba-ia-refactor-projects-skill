# Análise Manual — task-manager-api

**Stack:** Python 3 + Flask 3.0.0 · Flask-SQLAlchemy 3.1.1 (SQLite `tasks.db`) · flask-cors, marshmallow, requests, python-dotenv (os 3 últimos sem uso)
**Domínio:** Task Manager (tasks, usuários, categorias, relatórios)
**Arquitetura atual:** separação parcial em `models/`, `routes/` (blueprints), `services/` e `utils/`. Na prática, as rotas concentram validação, regra de negócio, consultas e serialização. `services/` e `utils/` existem, mas quase não são usados.

Escala de severidade: a definida em [Definição de Severidades](../../README.md#definição-de-severidades) (CRITICAL, HIGH, MEDIUM, LOW). Critério de desempate: quando um problema se encaixa em mais de uma severidade, vale a mais alta (pior cenário).

## Resumo

| CRITICAL | HIGH | MEDIUM | LOW | Total |
|:-:|:-:|:-:|:-:|:-:|
| 5 | 1 | 5 | 2 | **13** |

## Problemas

| # | Severidade | Problema | Arquivo:linha | Justificativa |
|:-:|:-:|---|---|---|
| 1 | CRITICAL | Segredos hardcoded | `app.py:13`, `services/notification_service.py:7-10` | `SECRET_KEY = 'super-secret-key-123'` e a senha SMTP `'senha123'` estão no código. O `python-dotenv` está em `requirements.txt`, mas não é usado. |
| 2 | CRITICAL | Senhas com hash MD5 sem salt | `models/user.py:27-32` | MD5 é quebrável por rainbow table em segundos, e o seed usa senhas como `'1234'`/`'abcd'`. Deve usar `werkzeug.security.generate_password_hash` (scrypt/pbkdf2) ou bcrypt. |
| 3 | CRITICAL | Hash da senha exposto nas respostas da API | `models/user.py:16-25`; usado em `routes/user_routes.py:33, 85, 129, 209` | `User.to_dict()` inclui `password`. Por isso `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login` devolvem o hash MD5, que é reversível na prática (ver #2). |
| 4 | CRITICAL | Autenticação falsa e nenhuma autorização | `routes/user_routes.py:210`, `routes/user_routes.py:52, 71, 119-122` | O login devolve `'fake-jwt-token-' + id`, que é previsível e nunca é verificado. Nenhuma rota é protegida. Qualquer pessoa pode criar um usuário `role: admin` ou promover outro via `PUT`, e pode deletar usuários, tasks e categorias. |
| 5 | CRITICAL | Modo debug ligado e servidor exposto em `0.0.0.0` | `app.py:34` | O debugger do Werkzeug ativo em host público permite executar código e mostra stack traces com código-fonte e variáveis. No pior cenário é execução remota de código e vazamento de dados, por isso CRITICAL. Junto com o #1, mostra que a config não é separada por ambiente. |
| 6 | HIGH | Regras de negócio nas rotas, com camadas de serviço/utils ignoradas | `routes/task_routes.py:85-223`, `routes/report_routes.py:12-155`, `routes/user_routes.py:42-151`; não usados: `services/notification_service.py:4`, `utils/helpers.py:57-108, 110-116`, `models/task.py:50-60` | As rotas fazem validação, regra de domínio, consulta e serialização. Já existem `process_task_data`, as constantes `VALID_STATUSES` etc., `Task.is_overdue()` e `NotificationService`, mas **nenhum é chamado**. A organização em pastas é só aparente. Falta uma camada de controller/service entre a rota e o model. |
| 7 | MEDIUM | Queries N+1 | `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:53-68, 160-164` | `GET /tasks` faz `User.query.get` e `Category.query.get` por task. `GET /users` faz lazy-load de `u.tasks` por usuário. O relatório faz uma query por usuário e `/categories` um `count()` por categoria. O summary ainda dispara 12 `count()` separados (`report_routes.py:15-28`). Deveria usar `joinedload` / `GROUP BY`. |
| 8 | MEDIUM | Duplicação da regra "overdue", da serialização e das validações | overdue: `routes/task_routes.py:30-39, 71-80, 283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43, 132-135` (vs `models/task.py:50-60`); serialização: `routes/task_routes.py:17-28` (vs `Task.to_dict`); validação: `routes/task_routes.py:96-124` vs `166-198` | A mesma regra está copiada em 6 lugares, enquanto o método do model fica sem uso. Qualquer mudança na regra precisa ser replicada à mão, com risco de divergência. |
| 9 | MEDIUM | `except:` genérico e tratamento de erro não centralizado | `routes/task_routes.py:62, 137, 204, 236`; `routes/user_routes.py:130, 149`; `routes/report_routes.py:186, 207, 221`; `utils/helpers.py:46, 49, 88` | O `except:` sem tipo engole tudo, inclusive `KeyboardInterrupt`/`SystemExit`, e esconde a causa. `GET /tasks` envolve a função inteira e devolve só "Erro interno". Não há `errorhandler` global. |
| 10 | MEDIUM | Validação de entrada ausente ou frágil (gera 500) | `routes/task_routes.py:113, 182, 261, 264`; `routes/report_routes.py:196-197`; `routes/report_routes.py:180, 202` | `priority` como string → `TypeError` em `<`. `?priority=abc` → `ValueError` em `int()`. `PUT /categories/<id>` com body vazio → `'name' in None`. A cor não é validada (`is_valid_color` existe e não é usada). O `marshmallow` está nas dependências, mas não é usado. |
| 11 | MEDIUM | Uso de APIs deprecated | `Model.query.get()`: `routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227`, `routes/user_routes.py:29, 94, 136, 155`, `routes/report_routes.py:105, 192, 213`; `datetime.utcnow()`: `models/task.py:15, 16, 52`, `models/user.py:14`, `models/category.py:11`, `routes/*`, `services/notification_service.py:35`, `utils/helpers.py:38`, `seed.py:66-74` | `Query.get()` é legado no SQLAlchemy 2.x (`LegacyAPIWarning`); o equivalente moderno é `db.session.get(Model, id)`. `datetime.utcnow()` está deprecated desde o Python 3.12; o equivalente moderno é `datetime.now(timezone.utc)`. Vão quebrar em upgrades futuros. |
| 12 | LOW | Imports não usados | `app.py:7`; `routes/task_routes.py:7`; `routes/user_routes.py:6`; `routes/report_routes.py:7-8`; `utils/helpers.py:3-7`; `models/task.py:3` | `os, sys, json, time, hashlib, math`, além de `format_date`/`calculate_percentage`, são importados e nunca usados. Poluem a leitura e escondem dependências reais. |
| 13 | LOW | Magic numbers, `print` como log e condicionais verbosas | `routes/task_routes.py:96, 99, 113`, `routes/user_routes.py:64`, `routes/report_routes.py:45, 129`; `print` em `routes/task_routes.py:149, 153, 219, 234`, `routes/user_routes.py:83, 89, 147`; `models/user.py:34-38`, `models/task.py:38-60`; `routes/task_routes.py:141` | Os limites 3/200/1-5/4/7 dias estão literais, mesmo existindo constantes em `helpers.py:110-116`. Logging é feito com `print`. Há `if x: return True else: return False` aninhado e `type(tags) == list` em vez de `isinstance`. |

## Observações para a skill

- Projeto parcialmente organizado: a skill não deve se basear só nos nomes de pastas. Precisa verificar se `services/` e `utils/` são de fato importados pelas rotas (grep por uso).
- Sinais de detecção: `to_dict()` incluindo campo `password`; `hashlib.md5` aplicado a senha; token com prefixo `fake-`; `Model.query.get(`; `datetime.utcnow(`; `except:` sem tipo; a mesma sequência de `if due_date < utcnow()` repetida em vários arquivos.
- Este é o projeto que cobre o requisito de **detecção de APIs deprecated** (#11).
