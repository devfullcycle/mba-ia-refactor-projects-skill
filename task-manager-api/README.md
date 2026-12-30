# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. O projeto segue o padrão MVC.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração

Todas as variáveis são opcionais em desenvolvimento. Para defini-las, copie o exemplo e edite o arquivo:

```bash
cp .env.example .env
```

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | gerada a cada inicialização | Assina os tokens. Defina-a em produção |
| `DATABASE_URL` | `sqlite:///tasks.db` | Banco de dados |
| `HOST` | `127.0.0.1` | Use `0.0.0.0` para aceitar conexões da rede (ex.: Docker) |
| `PORT` | `5000` | Porta |
| `DEBUG` | `false` | Nunca ative em produção |
| `CORS_ORIGINS` | nenhuma | Origens liberadas, separadas por vírgula |

## Autenticação

`POST /login` devolve um token válido por 1 hora. Envie-o nas demais rotas:

```bash
curl -X POST http://localhost:5000/login -H 'Content-Type: application/json' \
  -d '{"email": "joao@email.com", "password": "1234"}'
curl http://localhost:5000/tasks -H 'Authorization: Bearer <token>'
```

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `POST /login`, `POST /users` |
| Qualquer usuário autenticado | `/tasks`, `GET /categories` |
| Próprio usuário, `manager` ou `admin` | `GET /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` |
| Próprio usuário ou `admin` | `PUT /users/<id>` (`role` e `active`: só `admin`) |
| `manager` ou `admin` | `GET /users`, `GET /reports/summary`, criar, alterar e remover categorias |
| `admin` | `DELETE /users/<id>`, criar usuários com outro `role` |

O seed cria `joao@email.com` (admin), `maria@email.com` (user) e `pedro@email.com` (manager). As senhas estão em `seed.py` e servem **só para desenvolvimento**. O seed apaga os dados existentes.

## Estrutura

`routes/` → `controllers/` → `services/` → `models/`, com `validators/` para a entrada, `middlewares/` para autenticação e erros e `config/` para o ambiente. A aplicação é montada em `create_app`, em `app.py`.
