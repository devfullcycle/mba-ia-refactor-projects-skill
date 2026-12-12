# Relatório de Auditoria de Arquitetura — task-manager-api

```
================================
RELATÓRIO DE AUDITORIA DE ARQUITETURA
================================
Projeto:   task-manager-api
Stack:     Python + Flask 3.0.0
Arquivos:  15 analisados | ~1158 linhas de código
Data:      2026-12-12
================================
```

## Resumo

CRITICAL: 6 | HIGH: 3 | MEDIUM: 10 | LOW: 6

## Achados

### #1 [CRITICAL] Segredos e credenciais hardcoded (AP-02)
- **Arquivo:** `app.py:13`; `services/notification_service.py:9-10`
- **Descrição:** A `SECRET_KEY` e o usuário e a senha do SMTP estão escritos no código.
- **Impacto:** Quem lê o repositório conhece as credenciais, que permanecem no histórico do git.
- **Recomendação:** Ler de variáveis de ambiente em `src/config/settings.py`, com `.env.example`, e considerar os valores atuais comprometidos (PB-02).

### #2 [CRITICAL] Hash de senha exposto em respostas (AP-03)
- **Arquivo:** `models/user.py:21`; `routes/user_routes.py:33, 85, 129, 209`
- **Descrição:** `User.to_dict()` inclui `password`, e quatro rotas devolvem esse dicionário, inclusive o login.
- **Impacto:** Confirmado em execução: `GET /users/1`, sem autenticação, devolve o hash MD5 da senha do administrador.
- **Recomendação:** Serializar por lista de campos públicos em `src/views/serializers.py` (PB-03).

### #3 [CRITICAL] Armazenamento inseguro de senha (AP-04)
- **Arquivo:** `models/user.py:27-32`; `seed.py:19, 26, 33`
- **Descrição:** As senhas são gravadas como MD5 sem salt. As do seed são triviais (`1234`, `abcd`, `pass`).
- **Impacto:** Os hashes são revertidos em segundos. Somado a #2, qualquer pessoa obtém a senha do administrador.
- **Recomendação:** Hash com bcrypt em `src/services/auth_service.py`, com o seed gravando hashes (PB-04).

### #4 [CRITICAL] Endpoints sem autenticação e auth falsa (AP-05)
- **Arquivo:** `routes/user_routes.py:210, 52, 78, 119-125, 10, 27, 42, 92, 134, 153`; `routes/task_routes.py:11, 85, 156, 225`; `routes/report_routes.py:12, 103, 167, 190, 211`
- **Descrição:** O login devolve `'fake-jwt-token-' + id`, que nenhuma rota verifica. O `role` vem do corpo no cadastro e na edição. Nenhuma escrita ou leitura de dados pessoais exige identidade.
- **Impacto:** Confirmado em execução: um anônimo cadastra um `admin`, promove outro usuário a `admin` e exclui o administrador original. Também é possível trocar a senha de qualquer conta.
- **Recomendação:** JWT assinado e token de admin em `src/middlewares/auth.py`, aplicados conforme as decisões abaixo. `role` e `active` só podem ser definidos por administrador (PB-05).

### #5 [CRITICAL] Debug ligado e servidor exposto (AP-07)
- **Arquivo:** `app.py:34`
- **Descrição:** `debug=True` e `host='0.0.0.0'` estão fixos no código.
- **Impacto:** O debugger do Werkzeug fica acessível pela rede, com stack traces e possível execução remota de código.
- **Recomendação:** `DEBUG=False` e `HOST=127.0.0.1` como defaults em `src/config/settings.py` (PB-02).

### #6 [CRITICAL] Rotas, regras de negócio e consultas no mesmo arquivo (AP-06, AP-10)
- **Arquivo:** `routes/task_routes.py:1-299`; `routes/user_routes.py:1-211`; `routes/report_routes.py:1-223`
- **Descrição:** Cada arquivo reúne handlers HTTP, consultas ORM com `commit`, validação de domínio, cálculos e serialização. Exemplos: `create_task` (`routes/task_routes.py:86-154`), `update_task` (`157-223`) e `summary_report` (`routes/report_routes.py:13-101`). O CRUD de categorias está dentro do arquivo de relatórios (`routes/report_routes.py:157-223`).
- **Impacto:** Nenhuma regra pode ser testada sem HTTP e banco, e cada mudança afeta várias responsabilidades. A severidade é CRITICAL porque banco, regra e rotas estão no mesmo arquivo.
- **Recomendação:** Dividir por entidade em `src/repositories/`, `src/services/`, `src/controllers/` e `src/views/routes.py` (PB-06, PB-07).

### #7 [HIGH] Camadas fantasmas (AP-10)
- **Arquivo:** `models/task.py:38-60`; `models/user.py:34-38`; `utils/helpers.py:9-116`; `services/notification_service.py:4-48`
- **Descrição:** `is_overdue`, `validate_status`, `validate_priority`, `is_admin`, todos os helpers e constantes e o `NotificationService` não são usados pelas rotas, que reimplementam as mesmas regras. `routes/report_routes.py:7` importa dois helpers e não chama nenhum.
- **Impacto:** A separação em camadas é só aparente. Corrigir uma regra no model não muda a API, e ninguém é notificado.
- **Recomendação:** Reaproveitar as regras em `src/models/` e `src/services/` e apagar o que sobrar. O `NotificationService` passa a ser chamado na atribuição de tasks e só envia email se o SMTP estiver configurado (PB-07).

### #8 [HIGH] Acoplamento forte sem injeção de dependência (AP-12)
- **Arquivo:** `app.py:3-6`; `routes/task_routes.py:2-5`; `routes/user_routes.py:2-4`; `routes/report_routes.py:2-5`; `services/notification_service.py:5-10, 15`
- **Descrição:** As rotas importam diretamente o `db` global e os models. O serviço de notificação cria o próprio cliente SMTP.
- **Impacto:** Testar exige banco e servidor de email reais.
- **Recomendação:** Injetar repositories nos services e services nos controllers, em `src/app.py` (PB-09).

### #9 [HIGH] Aninhamento profundo com regra de negócio (AP-14)
- **Arquivo:** `routes/task_routes.py:30-39, 71-80, 283-287`; `routes/user_routes.py:171-180`; `routes/report_routes.py:33-43, 132-135`; `models/task.py:50-60`
- **Descrição:** A regra de atraso usa três níveis de `if`, em alguns casos dentro de `for` e `try`.
- **Impacto:** O fluxo é difícil de seguir e favorece erros na manutenção.
- **Recomendação:** Uma única expressão em `Task.is_overdue()`, em `src/models/task_model.py` (PB-11).

### #10 [MEDIUM] Queries N+1 e consultas em loop (AP-15)
- **Arquivo:** `routes/task_routes.py:16-57, 275-281`; `routes/user_routes.py:14-22`; `routes/report_routes.py:15-30, 46-56, 161-163`
- **Descrição:** As listagens consultam usuário, categoria ou contagem para cada item, e os relatórios fazem várias contagens em sequência.
- **Impacto:** Medido com o seed: `GET /tasks` faz 17 consultas para 10 tasks, e `GET /reports/summary` faz 19. O número cresce com os dados.
- **Recomendação:** `joinedload` e agregações com `GROUP BY` em `src/repositories/` (PB-12).

### #11 [MEDIUM] Listagens sem paginação (AP-16)
- **Arquivo:** `routes/task_routes.py:14, 266, 281`; `routes/user_routes.py:12, 35, 159`; `routes/report_routes.py:30, 159`
- **Descrição:** Listagens, busca e relatórios carregam a tabela inteira.
- **Impacto:** Resposta e uso de memória sem limite.
- **Recomendação:** `page`/`limit` opcionais. Sem os parâmetros, a resposta continua completa (PB-12).

### #12 [MEDIUM] Duplicação de código e de regras (AP-17)
- **Arquivo:** regra de atraso nas linhas de #9; serialização em `routes/task_routes.py:17-28` e `routes/user_routes.py:15-23, 162-169`; validação em `routes/task_routes.py:96-114, 134-144, 166-184, 200-213`, `routes/user_routes.py:61-72, 105-122` e `utils/helpers.py:57-108`; percentual em `routes/task_routes.py:296` e `routes/report_routes.py:67, 151`
- **Descrição:** A regra de atraso tem sete cópias. A validação de `POST` e `PUT` é copiada e já divergiu: o mesmo erro tem mensagens diferentes, e o `PUT` de usuário e de categoria aceita nome vazio.
- **Impacto:** Confirmado em execução: `PUT /users/2` e `PUT /categories/1` com `name: ""` respondem 200.
- **Recomendação:** Um schema por entidade, um serializer por entidade e a regra de atraso só no model (PB-13).

### #13 [MEDIUM] Tratamento de erro genérico e não centralizado (AP-18)
- **Arquivo:** `routes/task_routes.py:62, 137, 151, 204, 221, 236`; `routes/user_routes.py:87, 130, 149`; `routes/report_routes.py:186, 207, 221`; `utils/helpers.py:46, 49, 88`; `services/notification_service.py:23`
- **Descrição:** Há `except:` sem tipo em quase todos os handlers, e o `app.py` não registra nenhum error handler.
- **Impacto:** A causa real se perde, pois a maioria dos blocos nem registra o erro.
- **Recomendação:** Exceções de domínio em `src/utils/errors.py` e conversão única em `src/middlewares/error_handler.py` (PB-08).

### #14 [MEDIUM] Respostas inconsistentes e status incorretos (AP-19)
- **Arquivo:** `app.py:9-28`; `routes/task_routes.py:87, 113, 162, 182, 261, 264`; `routes/user_routes.py:44, 98, 187`; `routes/report_routes.py:169, 196, 209`
- **Descrição:** Parte dos erros sai como JSON `{"error": ...}` e parte como HTML do Flask (400, 404, 405, 415 e 500). Entradas inválidas terminam em 500.
- **Impacto:** Clientes precisam tratar dois formatos, e erros do cliente parecem falhas do servidor.
- **Recomendação:** Formato único `{"error": "..."}` para todos os erros e 400 para entrada inválida (PB-08).

### #15 [MEDIUM] Validação de entrada frágil (AP-20)
- **Arquivo:** `routes/task_routes.py:92-114, 140-144, 166-184, 209-213, 260-264`; `routes/user_routes.py:54-72, 102-125, 191-202`; `routes/report_routes.py:173-180, 196-202`
- **Descrição:** Não há checagem de tipo, e o formato de cor não é conferido. O `marshmallow` está declarado, mas não é usado.
- **Impacto:** Confirmado em execução: `priority: "alta"`, `title: 123`, `password: 1234` (número) e `?priority=abc` respondem 500. Título só com espaços e `color: "vermelho-gigante"` são gravados.
- **Recomendação:** Schemas marshmallow em `src/controllers/schemas.py` (PB-14).

### #16 [MEDIUM] Uso de APIs deprecated (AP-21)
- **Arquivo:** `models/user.py:14`; `models/task.py:15-16, 52`; `models/category.py:11`; `routes/task_routes.py:14, 31, 42`; `routes/user_routes.py:12, 29, 172`; `routes/report_routes.py:15, 35, 105`; `services/notification_service.py:35`; `utils/helpers.py:38`; `seed.py:11-13, 66` (lista completa na seção "APIs deprecated")
- **Descrição:** O código usa `datetime.utcnow()`, `Model.query.get()` e a interface legada `Model.query`.
- **Impacto:** Confirmado em execução: o Python 3.14 emite `DeprecationWarning`, e o SQLAlchemy emite `LegacyAPIWarning`. Há risco de quebra em upgrades.
- **Recomendação:** `datetime.now(timezone.utc)`, `db.session.get()` e `db.select()`, concentrados em `src/repositories/` e `src/utils/datas.py` (PB-15).

### #17 [MEDIUM] Integridade referencial não aplicada (AP-22)
- **Arquivo:** `models/task.py:13-14, 20-21`; `database.py:3`; `routes/user_routes.py:140-142`; `seed.py:11-13`
- **Descrição:** As FKs são declaradas sem `ON DELETE`, e o SQLite não as aplica porque `PRAGMA foreign_keys` está desligado (confirmado: valor 0). A exclusão das tasks do usuário é feita à mão na rota.
- **Impacto:** Qualquer exclusão fora dessa rota pode deixar tasks órfãs sem erro.
- **Recomendação:** Ativar o PRAGMA em `src/config/database.py` e declarar `CASCADE` para usuário e `SET NULL` para categoria, o que preserva o comportamento atual (PB-16).

### #18 [MEDIUM] CORS permissivo (AP-23)
- **Arquivo:** `app.py:15`
- **Descrição:** `CORS(app)` libera qualquer origem, e faltam cabeçalhos básicos de segurança.
- **Impacto:** Qualquer site pode chamar a API pelo navegador de quem tem acesso a ela.
- **Recomendação:** Origens em `CORS_ORIGINS`, lidas por `src/config/settings.py`, e `X-Content-Type-Options` (PB-02).

### #19 [MEDIUM] Dependências declaradas sem uso (AP-24)
- **Arquivo:** `requirements.txt:4-6`
- **Descrição:** `marshmallow`, `requests` e `python-dotenv` não são importados em nenhum arquivo.
- **Impacto:** Maior superfície de ataque e instalação mais pesada.
- **Recomendação:** Remover `requests` e passar a usar `marshmallow` e `python-dotenv` (PB-17).

### #20 [LOW] Dados pessoais em log (AP-03)
- **Arquivo:** `routes/user_routes.py:83`; `services/notification_service.py:21`
- **Descrição:** O cadastro registra o nome do usuário, e o envio de email registra o endereço.
- **Impacto:** Dados pessoais de baixo risco espalhados nos logs.
- **Recomendação:** Registrar só o id do usuário (PB-03).

### #21 [LOW] `print` como logging (AP-25)
- **Arquivo:** `routes/task_routes.py:149, 153, 219, 234`; `routes/user_routes.py:83, 89, 147`; `services/notification_service.py:21, 24`; `utils/helpers.py:39, 41`
- **Descrição:** Eventos e erros da aplicação são escritos com `print`.
- **Impacto:** Não há nível, formato nem forma de desligar.
- **Recomendação:** Módulo `logging`, configurado em `src/app.py` (PB-18).

### #22 [LOW] Magic numbers e magic strings (AP-26)
- **Arquivo:** `routes/task_routes.py:96, 99, 103-104, 110, 113, 167, 169, 177, 182`; `routes/user_routes.py:64, 71, 115, 120`; `routes/report_routes.py:19-28, 45, 129, 180`; `models/task.py:39, 46`; `app.py:28`
- **Descrição:** Limites, status, papéis, prioridades, janela de 7 dias, cor padrão e versão são literais. As constantes equivalentes existem em `utils/helpers.py:110-116` e não são usadas.
- **Impacto:** Cada mudança exige procurar os valores em vários arquivos.
- **Recomendação:** Constantes nos models de cada entidade e em `settings` (PB-19).

### #23 [LOW] Nomenclatura ruim (AP-27)
- **Arquivo:** `routes/report_routes.py:24-28, 33, 55, 161`; `routes/task_routes.py:16, 268, 283`; `routes/user_routes.py:14, 37, 161`; `models/task.py:45`; `seed.py:16-61, 78-79`
- **Descrição:** Nomes como `p1` a `p5`, `t`, `u`, `c`, `p` e `td` não dizem o que representam.
- **Impacto:** Leitura mais difícil.
- **Recomendação:** Nomes descritivos só no código interno, sem mudar o contrato (PB-20).

### #24 [LOW] Imports não usados (AP-28)
- **Arquivo:** `app.py:7`; `models/task.py:3`; `routes/task_routes.py:7`; `routes/user_routes.py:6`; `routes/report_routes.py:7-8`; `utils/helpers.py:3-7`
- **Descrição:** `os`, `sys`, `json`, `time`, `math` e `hashlib` são importados sem uso nesses arquivos. Em `app.py:7` só `datetime` é usado, e em `routes/user_routes.py:6` só `re`.
- **Impacto:** Ruído que esconde as dependências reais.
- **Recomendação:** Remover na etapa de limpeza (PB-17).

### #25 [LOW] Construções não idiomáticas (AP-29)
- **Arquivo:** `models/task.py:40-43, 46-48`; `models/user.py:35-38`; `utils/helpers.py:21-23, 53-55, 103`; `routes/task_routes.py:141, 210, 287`; `routes/report_routes.py:37, 61, 121-135`
- **Descrição:** Há `if cond: return True else: return False`, `type(x) == list` e contadores manuais.
- **Impacto:** Código mais longo e menos claro.
- **Recomendação:** Retornar a expressão, usar `isinstance` e agregações (PB-20).

## APIs deprecated

| Uso deprecated | Ocorrências | Equivalente moderno | Desde | Achado |
|---|---|---|---|:-:|
| `datetime.utcnow()` | `models/user.py:14`; `models/task.py:15, 16, 52`; `models/category.py:11`; `routes/task_routes.py:31, 72, 215, 285`; `routes/user_routes.py:172`; `routes/report_routes.py:35, 42, 45, 71, 133`; `services/notification_service.py:35`; `utils/helpers.py:38`; `seed.py:66, 67, 69, 70, 74` | `datetime.now(timezone.utc)`, gravado sem fuso para manter o formato das datas na API | Python 3.12 | #16 |
| `Model.query.get(id)` | `routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227`; `routes/user_routes.py:29, 94, 136, 155`; `routes/report_routes.py:105, 192, 213` | `db.session.get(Model, id)` | SQLAlchemy 2.0 (legado) | #16 |
| `Model.query` (`filter_by`, `all`, `count`, `delete`) | `routes/task_routes.py:14, 247, 275-279, 281`; `routes/user_routes.py:12, 35, 67, 109, 140, 159, 197`; `routes/report_routes.py:15-17, 19-22, 24-28, 30, 46, 48, 53, 56, 109, 159, 163`; `seed.py:11-13, 94-96` | `db.session.execute(db.select(Model)...)` | SQLAlchemy 2.0 (legado) | #16 |

## Mudanças de contrato da API

| # | Endpoint | Antes | Depois | Achado |
|:-:|---|---|---|:-:|
| C1 | `GET /users/<id>`, `POST /users`, `PUT /users/<id>`, `POST /login` | Resposta inclui `password` (no login, dentro de `user`) | Campo `password` removido | #2 |
| C2 | `POST /login` | `token` = `fake-jwt-token-<id>` | `token` = JWT assinado (HS256) e com expiração | #4 |
| C3 | `DELETE /users/<id>` (E1) | Aberta | Exige `Authorization: Bearer <ADMIN_TOKEN>`; 401 sem o token ou se `ADMIN_TOKEN` não estiver definido | #4 |
| C4 | Todas as rotas de J1 a J13 | Abertas | Exigem `Authorization: Bearer <JWT>`; 401 sem ele | #4 |
| C5 | `POST /users` | Aceita qualquer `role` do corpo | `role` é ignorado, e o usuário é criado como `user` | #4 |
| C6 | `PUT /users/<id>` | Qualquer pessoa altera `role` e `active` | Os dois campos são ignorados, exceto se quem chama tem JWT de `admin` | #4 |
| C7 | `PUT /users/<id>` (J10) | Qualquer pessoa edita qualquer conta | 403 se a conta não for a de quem chama, exceto para `admin` | #4 |
| C8 | Rotas com corpo | Tipo inválido ou corpo `null` → 500 | 400 | #14, #15 |
| C9 | `GET /tasks/search` | `priority`/`user_id` não numérico → 500 | 400 | #15 |
| C10 | `POST`/`PUT` de tasks, usuários e categorias | Aceitam título ou nome em branco e cor fora do formato `#RRGGBB` | 400 | #12, #15 |
| C11 | `POST /users`, `PUT /users/<id>` | Aceitam senha de qualquer tamanho acima de 4 | 400 para senha acima de 72 bytes (limite do bcrypt) | #3 |
| C12 | Todas | Erros em JSON ou HTML, com textos diferentes para a mesma falha | `{"error": "..."}` em todos, com texto unificado e o status HTTP original | #12, #13, #14 |
| C13 | Listagens | Sem paginação | `page`/`limit` opcionais; sem eles, a resposta não muda | #11 |
| C14 | Todas | Servidor em `0.0.0.0` e CORS para qualquer origem | `127.0.0.1` e origens locais por padrão, configuráveis por ambiente | #5, #18 |

## Endpoints perigosos

| # | Endpoint | Risco | Opções |
|:-:|---|---|---|
| E1 | `DELETE /users/<id>` | Qualquer pessoa exclui qualquer usuário, inclusive o administrador, e todas as tasks dele | (a) manter e proteger com token de admin · (b) remover |

## Escopo do JWT

| # | Rota sem autenticação | Motivo para exigir JWT |
|:-:|---|---|
| J1 | `POST /tasks` | Altera dados |
| J2 | `PUT /tasks/<id>` | Altera dados |
| J3 | `DELETE /tasks/<id>` | Apaga dados |
| J4 | `POST /categories` | Altera dados |
| J5 | `PUT /categories/<id>` | Altera dados |
| J6 | `DELETE /categories/<id>` | Apaga dados |
| J7 | `GET /users` | Expõe nome e email de todos os usuários |
| J8 | `GET /users/<id>` | Expõe dados pessoais e tasks |
| J9 | `GET /users/<id>/tasks` | Expõe as tasks de uma pessoa |
| J10 | `PUT /users/<id>` | Altera dados pessoais, email e senha |
| J11 | `GET /reports/user/<id>` | Expõe nome, email e produtividade |
| J12 | `GET /reports/summary` | Expõe nome e produtividade de todos |
| J13 | `GET /tasks` | Expõe o nome do responsável por cada task |

`POST /login` e `POST /users` (cadastro) continuam públicas. Exceto em J10 (ver C7), o JWT só prova que a pessoa fez login: qualquer usuário autenticado continua podendo editar ou excluir tasks e categorias de outros, porque o projeto não define regra de propriedade.

## Dependências novas

| Pacote | Versão | Motivo | Achado |
|---|---|---|:-:|
| `bcrypt` | `5.1.0` | Hash de senha | #3 |
| `PyJWT` | `2.15.1` | Emitir e verificar o token de login | #4 |

`marshmallow` e `python-dotenv` já estão declarados e passam a ser usados. `requests` será removido.

`SQLAlchemy` (`2.1.10`) e `Werkzeug` (`3.1.9`) já eram instalados pelo Flask e pelo Flask-SQLAlchemy. Como o código passa a importá-los diretamente, as versões ficam fixadas no `requirements.txt`.

## Plano da Fase 3

**Estrutura proposta:**

```
task-manager-api/
├── app.py                              # entry point fino
├── seed.py                             # atalho para src/config/seed.py
├── .env.example                        # variáveis de ambiente documentadas
├── requirements.txt
└── src/
    ├── app.py                          # composition root (create_app)
    ├── config/
    │   ├── settings.py                 # variáveis de ambiente e defaults
    │   ├── database.py                 # extensão do ORM, PRAGMA e transação
    │   └── seed.py                     # dados iniciais (senhas com hash)
    ├── models/
    │   ├── task_model.py               # entidade, status, limites e is_overdue
    │   ├── user_model.py               # entidade, papéis e is_admin
    │   └── category_model.py           # entidade e cor padrão
    ├── repositories/
    │   ├── task_repository.py          # joinedload, filtros e agregações
    │   ├── user_repository.py
    │   └── category_repository.py
    ├── services/
    │   ├── auth_service.py             # login e bcrypt
    │   ├── task_service.py
    │   ├── user_service.py
    │   ├── category_service.py
    │   ├── report_service.py           # estatísticas e relatórios
    │   └── notification_service.py     # email com SMTP injetado
    ├── controllers/
    │   ├── schemas.py                  # validação de entrada
    │   ├── auth_controller.py
    │   ├── task_controller.py
    │   ├── user_controller.py
    │   ├── category_controller.py
    │   └── report_controller.py
    ├── views/
    │   ├── routes.py                   # as 22 rotas
    │   └── serializers.py              # campos públicos
    ├── middlewares/
    │   ├── auth.py                     # JWT e token de admin
    │   └── error_handler.py            # exceções → resposta HTTP
    └── utils/
        ├── errors.py                   # exceções de domínio
        └── datas.py                    # data atual em UTC
```

**Etapas** (na ordem de `mvc-guidelines.md`, cada uma seguida de verificação de boot):

1. Config — corrige #1, #5 e prepara #18
2. Banco — corrige #17 e prepara #3
3. Models — corrige #9, #22
4. Repositories — corrige #10, #11, #16
5. Services — corrige #3, #7
6. Controllers — corrige #12, #15
7. Views — corrige #2
8. Middlewares — corrige #4, #13, #14
9. Composition root e entry point — corrige #6, #8, #18
10. Limpeza — corrige #19, #20, #21, #23, #24, #25

**Arquivos removidos ao final:** `database.py`, `models/`, `routes/`, `services/`, `utils/` (`app.py` e `seed.py` da raiz viram arquivos finos)
**Comando de execução mantido:** `python seed.py` e `python app.py`
**Banco de dados:** `instance/tasks.db` será apagado, se existir, e recriado pelo seed.

```
================================
Total: 25 achados
================================
```

## Decisões do usuário

- **Endpoints perigosos:** E1 `DELETE /users/<id>` → (a) manter e proteger com token de admin
- **Escopo do JWT:** todas (J1 a J13)
- **Prosseguir com a Fase 3:** sim (2026-12-12)
- **Ajuste posterior à Fase 3 (2026-12-12):** as senhas dos usuários do seed saíram do código. Elas vêm de `SEED_USER_PASSWORD` ao rodar o `seed.py`; sem a variável, a senha é aleatória. O login com as senhas originais do seed deixa de funcionar.
