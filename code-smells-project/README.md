# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.


## Configuração

Copie `.env.example` para `.env` e ajuste os valores. As rotas administrativas exigem `Authorization: Bearer <ADMIN_TOKEN>` e respondem 401 enquanto `ADMIN_TOKEN` não for definido.

Os usuários de exemplo recebem a senha de `SEED_USER_PASSWORD` quando o banco é criado. Sem essa variável, a senha é aleatória. Para trocá-la depois, apague `loja.db` e suba a aplicação de novo.
