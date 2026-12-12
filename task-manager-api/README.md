# task-manager-api

API de Task Manager em Python/Flask, usada como entrada do desafio `refactor-arch` e refatorada para MVC com camadas de services e repositories (`src/`).

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

A configuração vem de variáveis de ambiente, todas opcionais em desenvolvimento. Veja `.env.example`.

## Autenticação

- **Token de login:** `POST /login` devolve um JWT, enviado em `Authorization: Bearer <token>`. É exigido em todas as rotas, exceto `/`, `/health`, `POST /login`, `POST /users`, `GET /tasks/<id>`, `GET /tasks/search`, `GET /tasks/stats` e `GET /categories`.
- **Token de admin:** `DELETE /users/<id>` exige `Authorization: Bearer <ADMIN_TOKEN>`. Sem a variável `ADMIN_TOKEN`, a rota responde sempre 401.

Usuário administrador do seed: `joao@email.com`, com a senha definida em `SEED_USER_PASSWORD` ao rodar o `seed.py`. Sem essa variável, a senha é aleatória e não é possível entrar com os usuários de exemplo.
