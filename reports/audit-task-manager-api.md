================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python (3.9.6 na máquina; versão não declarada) + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 6 | LOW: 5

## Findings

### [CRITICAL] Nenhuma rota verifica identidade, e o token do login é falso
Pattern: AP-05
Principle: N/A
File: routes/user_routes.py:10-151, 153, 185-211; routes/task_routes.py:11-299; routes/report_routes.py:12-223
Description: O login devolve um texto fixo seguido do id do usuário (`user_routes.py:210`), sem assinatura, e nenhuma rota lê o token. O cliente também escolhe o próprio `role` ao criar (linha 52) ou atualizar (linhas 119-122) um usuário.
Impact: Qualquer pessoa com acesso à porta lê, altera e apaga tudo. Testado em uma cópia, sem token: criar um usuário `admin` retorna 201, e trocar a senha e o papel de outro usuário retorna 200. O login com a nova senha funciona.
Recommendation: Emitir um token assinado e com validade usando `URLSafeTimedSerializer` (itsdangerous, já instalado com o Flask) e verificá-lo em um middleware, que busca o usuário no banco a cada requisição. Aplicar as permissões listadas em Contract changes (T-05).

### [CRITICAL] Hash da senha devolvido nas respostas
Pattern: AP-03
Principle: N/A
File: models/user.py:16-25; routes/user_routes.py:33, 85, 129, 209
Description: `User.to_dict()` inclui o campo `password`, usado por `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`.
Impact: Qualquer cliente obtém o hash de qualquer usuário trocando o id na URL. Como o hash é MD5 sem salt, senhas comuns são recuperadas em tabelas prontas.
Recommendation: Remover `password` da serialização (T-03).

### [CRITICAL] Senhas protegidas com MD5 sem salt
Pattern: AP-04
Principle: N/A
File: models/user.py:27-32; seed.py:19, 26, 33
Description: `set_password` e `check_password` usam `hashlib.md5` direto. O seed grava três contas, incluindo uma `admin`, com senhas de 4 caracteres.
Impact: MD5 é rápido de testar por força bruta, e senhas iguais geram hashes iguais.
Recommendation: Usar `generate_password_hash(senha, method="pbkdf2:sha256")` e `check_password_hash`, do Werkzeug. O método é explícito porque o padrão, scrypt, não existe no Python desta máquina. Aceitar o MD5 antigo no login e gravar o novo hash em seguida, sem recriar o banco. As contas do seed servem só para desenvolvimento, e o README deve dizer isso (T-04).

### [CRITICAL] Credenciais fixas no código
Pattern: AP-02
Principle: N/A
File: app.py:13; services/notification_service.py:9-10
Description: A `SECRET_KEY` (`supe****`) e o usuário e a senha do SMTP (`senh****`) são literais.
Impact: Os valores estão no histórico do Git. Com a chave conhecida, qualquer pessoa poderia forjar os tokens assinados que a refatoração vai criar.
Recommendation: Ler `SECRET_KEY` do ambiente, com `load_dotenv()` e um `.env.example`. Sem a variável, gerar uma chave aleatória por execução e avisar no log. As credenciais de SMTP saem com o serviço não usado (ver AP-18). Trocar os valores atuais onde forem reais, porque removê-los do código não os tira do histórico (T-02).

### [CRITICAL] Módulos de rotas concentram cinco responsabilidades
Pattern: AP-06
Principle: MVC, SRP
File: routes/task_routes.py:11-299; routes/user_routes.py:10-211; routes/report_routes.py:12-223
Description: Cada arquivo reúne roteamento, validação, regras de negócio, acesso a dados e serialização. `report_routes.py` ainda mistura dois domínios: relatórios (12-155) e categorias (157-223). O login está no módulo de usuários.
Impact: Qualquer mudança mexe nos mesmos arquivos, e nada pode ser testado sem HTTP e banco.
Recommendation: Manter `routes/` só com os caminhos, criar `controllers/` e `validators/` e separar categorias e autenticação em arquivos próprios, conforme Proposed structure (T-06).

### [HIGH] Regras de negócio e consultas dentro dos handlers
Pattern: AP-07
Principle: MVC, SRP
File: routes/task_routes.py:30-57, 247-266, 275-297; routes/report_routes.py:15-68, 109-135, 163; routes/user_routes.py:140-146
Description: Os handlers calculam atraso, taxa de conclusão e produtividade, montam filtros de busca e apagam as tasks do usuário removido. Todas as consultas ORM do projeto, fora o seed, estão nas rotas.
Impact: As regras não podem ser reutilizadas nem testadas isoladamente, e já foram copiadas entre arquivos (ver AP-13).
Recommendation: Mover consultas e regras de cada entidade para `models/`, e os cálculos e fluxos entre entidades para `services/` (T-07).

### [HIGH] Aplicação e dependências criadas sem possibilidade de troca
Pattern: AP-08
Principle: DIP
File: app.py:9-31; services/notification_service.py:5-10, 31-36
Description: Importar `app.py` já configura o banco fixo e executa `create_all()`. `NotificationService` define a própria configuração no construtor e guarda notificações em uma lista em memória.
Impact: Testes e scripts que importam a aplicação usam sempre o `tasks.db` real. A lista em memória se perde ao reiniciar e não é compartilhada entre processos.
Recommendation: Criar `create_app(settings)`, que monta services e controllers e passa as dependências a eles. Manter `app` disponível em `app.py`, para preservar `python app.py` e o seed (T-08).

### [HIGH] Modo debug fixo, servidor exposto e CORS aberto
Pattern: AP-09
Principle: N/A
File: app.py:11, 15, 34
Description: `debug=True` com `host='0.0.0.0'`, CORS liberado para qualquer origem, e banco e porta fixos no código.
Impact: Quem está na mesma rede acessa o debugger. Testado em uma cópia: `/console` responde 200 (a execução de código depende do PIN), um erro 500 devolve o stack trace, e uma origem desconhecida recebe permissão de CORS.
Recommendation: Ler `DEBUG`, `HOST`, `PORT`, `DATABASE_URL` e `CORS_ORIGINS` do ambiente. Padrões: debug desligado, `127.0.0.1`, porta 5000, banco atual e nenhuma origem externa (T-09).

### [MEDIUM] Validação ausente ou diferente entre criação e atualização
Pattern: AP-11
Principle: N/A
File: routes/task_routes.py:92-144, 166-213, 261, 264; routes/user_routes.py:49-72, 102-125, 191-201; routes/report_routes.py:173-180, 196-202
Description: Os tipos não são conferidos, `int()` recebe a query string sem tratamento, e as atualizações aceitam valores que a criação recusa.
Impact: Testado: `GET /tasks/search?priority=abc`, `priority` como texto, título nulo e senha numérica retornam 500. Dados inválidos são gravados: título só com espaços, `priority` 2.5, `user_id` 0, nome de usuário e de categoria vazios e uma cor qualquer.
Recommendation: Criar validadores por domínio, usados na criação e na atualização, que respondam 400 e mantenham as mensagens atuais (T-11).

### [MEDIUM] Consultas N+1 e contagens separadas
Pattern: AP-10
Principle: N/A
File: routes/task_routes.py:16-57, 275-283; routes/user_routes.py:14-22; routes/report_routes.py:15-68, 161-163
Description: As listagens consultam o banco dentro do loop. `GET /tasks` faz até 1 + 2N consultas; `GET /users` e `GET /categories`, 1 + N; `GET /reports/summary`, 16 + N (N = usuários).
Impact: Medido com o seed (10 tasks, 3 usuários, 4 categorias): 17 consultas em `/tasks`, 19 em `/reports/summary`, 6 em `/tasks/stats`, 5 em `/categories` e 4 em `/users`. Com 1000 tasks, `/tasks` pode chegar a 2001.
Recommendation: Usar `joinedload` para usuário e categoria e `func.count` com `group_by` nas contagens (T-10).

### [MEDIUM] Erros engolidos e sem tratamento central
Pattern: AP-12
Principle: N/A
File: routes/task_routes.py:62, 137, 151, 204, 221, 236; routes/user_routes.py:87, 130, 149; routes/report_routes.py:186, 207, 221; utils/helpers.py:46, 49, 88
Description: Cada handler repete o próprio `try/except`, quase sempre sem tipo e sem log. Não há `errorhandler`: os erros tratados são JSON, e os demais (400, 404, 415, 500) são HTML.
Impact: Falhas como a de `GET /tasks` não deixam registro da causa, e o cliente precisa lidar com dois formatos de erro.
Recommendation: Registrar handlers para erros da aplicação, `HTTPException` e `Exception`, com resposta `{"error": ...}`, rollback e log (T-12).

### [MEDIUM] Regras duplicadas, com versões prontas sem uso
Pattern: AP-13
Principle: N/A
File: routes/task_routes.py:17-39, 71-80, 96-114, 166-184, 283-287, 296; routes/user_routes.py:61, 106, 162-180; routes/report_routes.py:34-37, 67, 132-135, 151; models/task.py:50-60; utils/helpers.py:14-23, 57-116
Description: A regra de atraso aparece seis vezes nas rotas, embora `Task.is_overdue()` exista. A taxa de conclusão aparece três vezes, embora `calculate_percentage` exista. Serialização da task, regex de email e listas de status também se repetem.
Impact: As cópias já divergiram: criação e atualização têm mensagens diferentes para data e senha, e `process_task_data` aceita um formato de data que as rotas recusam.
Recommendation: Usar `is_overdue()`, `calculate_percentage` e um único serializador, e reunir a validação nos validadores. As mensagens atuais de cada endpoint são mantidas (T-13).

### [MEDIUM] APIs descontinuadas
Pattern: AP-15
Principle: N/A
File: models/task.py:15, 16, 52; models/user.py:14; models/category.py:11; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; services/notification_service.py:35; utils/helpers.py:38; seed.py:66-70, 74
Description: `datetime.utcnow()` é descontinuado desde o Python 3.12. O projeto não declara a versão da linguagem. Além disso, 16 chamadas a `Query.get()` usam uma interface legada, ainda suportada no SQLAlchemy 2.0.
Impact: No Python 3.9 desta máquina não há aviso. Executado em uma cópia com Python 3.12, `utcnow` emite `DeprecationWarning`, e a API será removida em uma versão futura.
Recommendation: Criar uma função única com `datetime.now(timezone.utc).replace(tzinfo=None)`, que mantém o formato gravado e devolvido hoje. Trocar `Query.get()` por `db.session.get()` ao mover as consultas (T-15).

### [MEDIUM] Seed apaga e recria os dados em transações separadas
Pattern: AP-14
Principle: N/A
File: seed.py:11-14, 37, 63, 92
Description: O script apaga as três tabelas e confirma. Depois grava usuários, categorias e tasks em três commits diferentes.
Impact: Uma falha no meio deixa o banco vazio ou incompleto, sem os dados anteriores.
Recommendation: Usar uma única transação, com `flush()` para obter os ids e rollback em caso de erro (T-14).

### [LOW] Código e dependências sem uso
Pattern: AP-18
Principle: N/A
File: services/notification_service.py:1-48; utils/helpers.py:3-116; app.py:7; models/task.py:3, 38-60; models/user.py:34-38; routes/task_routes.py:7; routes/user_routes.py:6; routes/report_routes.py:7-8; requirements.txt:4-6
Description: Nada chama `NotificationService`, as funções de `helpers.py`, `validate_status`, `validate_priority`, `is_overdue` ou `is_admin`. Há imports sem uso, e `marshmallow`, `requests` e `python-dotenv` não são importados.
Impact: Quem lê supõe que emails são enviados e que as validações existentes são aplicadas.
Recommendation: Aproveitar `is_overdue`, `is_admin`, `calculate_percentage`, as constantes e `python-dotenv`. Remover o restante, incluindo `NotificationService`, `marshmallow` e `requests`. Ativar o envio de emails seria um comportamento novo (T-18).

### [LOW] Print no lugar de logging
Pattern: AP-19
Principle: N/A
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; services/notification_service.py:21, 24; utils/helpers.py:39, 41
Description: Eventos e erros usam `print`, sem nível. Os erros imprimem a exceção completa.
Impact: Não há como filtrar por gravidade. Testado: uma falha ao criar uma task imprime o SQL com os valores enviados. O mesmo `print` na criação de usuário pode expor email e hash.
Recommendation: Usar `logging` com ids no lugar de nomes e ativar `hide_parameters` no engine, para que os valores não apareçam nas exceções (T-19).

### [LOW] Números e textos mágicos
Pattern: AP-16
Principle: N/A
File: routes/task_routes.py:96, 99, 110, 113, 167, 169, 177, 182; routes/user_routes.py:64, 71, 115, 120; routes/report_routes.py:24-28, 45, 129, 180; models/task.py:39, 46; models/category.py:10
Description: Limites de tamanho, status, papéis, faixa de prioridade e o período de 7 dias estão escritos na lógica. As constantes de `utils/helpers.py:110-116` não são usadas.
Impact: Mudar um limite exige encontrar todas as cópias.
Recommendation: Mover as constantes para o model de cada entidade e usá-las em todos os pontos (T-16).

### [LOW] Condicionais verbosas
Pattern: AP-20
Principle: N/A
File: models/task.py:38-60; models/user.py:34-38; utils/helpers.py:21-23, 53-55; routes/task_routes.py:30-39, 71-80; routes/user_routes.py:171-180
Description: `if/else` que só devolvem `True` ou `False`, com até três níveis de aninhamento.
Impact: Regras de uma linha ocupam dez e são mais difíceis de conferir.
Recommendation: Retornar a expressão diretamente (T-20).

### [LOW] Nomes pouco descritivos
Pattern: AP-17
Principle: N/A
File: routes/report_routes.py:24-28, 33, 55, 161, 192; routes/task_routes.py:16, 51, 268; routes/user_routes.py:14, 37; models/task.py:45; models/category.py:14; seed.py:16-57
Description: Variáveis como `p1` a `p5`, `t`, `u`, `c`, `cat`, `p`, `d` e `u1` a `c4`.
Impact: O leitor precisa voltar à atribuição para saber o que cada uma contém.
Recommendation: Renomear as variáveis internas, sem alterar os campos do JSON (T-17).

## Deprecated APIs
- `datetime.utcnow()` → `datetime.now(timezone.utc)` (locais no achado AP-15) — /python/cpython, documentação da 3.12, e `DeprecationWarning` em execução com Python 3.12
- `Query.get()` → `Session.get()` (routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213) — legada, ainda suportada: /sqlalchemy/sqlalchemy e `LegacyAPIWarning` em execução
- `Model.query` também é legada, sem remoção prevista na documentação consultada. As consultas que mudarem de camada passam a usar `select()`.

## Documentation consulted
- Python (/python/cpython, 3.12): `utcnow` descontinuado e a substituição. `datetime.UTC` não será usado, porque não existe no Python 3.9.
- Flask 3.0.0 (/pallets/flask): nenhuma API removida ou descontinuada na 3.0 é usada; `errorhandler` para `HTTPException` e exceções genéricas.
- Flask-SQLAlchemy 3.1.1 (/pallets-eco/flask-sqlalchemy): `Model.query` é legada; uso de `db.session.execute(db.select(...))`.
- SQLAlchemy 2.0 (/sqlalchemy/sqlalchemy): `Session.get`, `joinedload`, `func.count` com `group_by`. `hide_parameters`: not confirmed, a consultar na Fase 3.
- Flask-Cors 4.0.0 (/corydolphin/flask-cors): opção `origins`, na documentação da 6.0.5. APIs descontinuadas na 4.0.0: not confirmed.
- Werkzeug 3.1.9 (/pallets/werkzeug, documentação da 3.0.6): scrypt é o padrão de `generate_password_hash`; só scrypt e pbkdf2 são aceitos.
- ItsDangerous 2.2.0 (/pallets/itsdangerous): `max_age`, `SignatureExpired` e `BadSignature`.
- python-dotenv 1.0.0 (/theskumar/python-dotenv, documentação da 1.0.1): `load_dotenv()` não sobrescreve variáveis já definidas.
- marshmallow e requests: não consultadas, porque nada as usa.

## Contract changes
**Autenticação**, com `Authorization: Bearer <token>`: 401 sem token válido e 403 sem permissão.

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `POST /login`, `POST /users` |
| Qualquer usuário autenticado | todas as rotas `/tasks`, `GET /categories` |
| Próprio usuário, `manager` ou `admin` | `GET /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` |
| Próprio usuário ou `admin` | `PUT /users/<id>` |
| `manager` ou `admin` | `GET /users`, `GET /reports/summary`, `POST`, `PUT` e `DELETE` em `/categories` |
| `admin` | `DELETE /users/<id>` |

- `POST /users` com `role` diferente de `user`, e `PUT /users/<id>` com `role` ou `active`: só com token de `admin`; caso contrário, 403.
- `POST /login`: o campo `token` continua um texto, agora assinado e válido por 1 hora. Usuários inativos ou removidos perdem o acesso imediatamente.
- O primeiro `admin` vem do seed ou do banco existente.

**Respostas**
- `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`: o campo `password` deixa de ser devolvido.
- Erros 400, 404, 405, 415 e 500 que hoje são HTML passam a ser JSON, `{"error": ...}`, com o mesmo status.

**Entradas hoje aceitas que passam a responder 400**
- Tasks: título só com espaços, `priority` não inteira, `description` ou `tags` de outro tipo, `user_id` ou `category_id` que não seja nulo nem inteiro positivo.
- Usuários: nome vazio ou que não seja texto, `active` nulo.
- Categorias: nome vazio ou que não seja texto, `description` de outro tipo, `color` fora do formato `#RRGGBB` (nulo continua aceito) e corpo que não seja um objeto JSON.

**Execução**
- O servidor passa a escutar só em `127.0.0.1` e sem debug. Para acesso pela rede, definir `HOST`.
- Navegadores em outras origens só acessam a API se estiverem em `CORS_ORIGINS`.

Sem mudança: qualquer usuário autenticado ainda altera tasks de outros, porque restringir isso é uma decisão de negócio. As senhas continuam com mínimo de 4 caracteres.

## Proposed structure
```
task-manager-api/
├── app.py                      # create_app e ponto de entrada
├── database.py
├── seed.py
├── requirements.txt
├── README.md
├── .env.example
├── config/
│   └── settings.py
├── models/                     # entidades, regras próprias e consultas
│   ├── task.py
│   ├── user.py
│   └── category.py
├── services/
│   ├── auth_service.py         # login, token e conversão do hash antigo
│   ├── user_service.py         # remoção do usuário e de suas tasks
│   └── report_service.py
├── controllers/
│   ├── auth_controller.py
│   ├── task_controller.py
│   ├── user_controller.py
│   ├── category_controller.py
│   └── report_controller.py
├── validators/
│   ├── task_validator.py
│   ├── user_validator.py
│   └── category_validator.py
├── routes/
│   ├── auth_routes.py
│   ├── task_routes.py
│   ├── user_routes.py
│   ├── category_routes.py
│   └── report_routes.py
├── middlewares/
│   ├── auth.py
│   └── error_handler.py
└── utils/
    ├── errors.py
    └── helpers.py              # data atual e percentual
```

================================
Total: 19 findings
================================
