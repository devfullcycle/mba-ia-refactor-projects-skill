# task-manager-api

API de Task Manager em Python/Flask + SQLAlchemy refatorada para arquitetura **MVC** (`config/`, `models/`, `controllers/`, `routes/`, `middlewares/`, `services/`, `utils/`).

## Configuração (.env)

Copie `.env.example` para `.env` e ajuste as variáveis conforme necessário:

| Variável | Obrigatória | Descrição |
|---|---|---|
| `FLASK_ENV` | Não (padrão: `development`) | Ambiente da aplicação (`development` ou `production`). |
| `FLASK_DEBUG` | Não (padrão: `False`) | Habilita modo debug do Flask. |
| `PORT` | Não (padrão: `5000`) | Porta HTTP (`1`–`65535`). |
| `HOST` | Não (padrão: `0.0.0.0`) | Endereço de bind do servidor. |
| `SECRET_KEY` | **Sim em `production`** (>= 16 chars) | Segredo da aplicação. Em desenvolvimento, se omitida, uma chave efêmera é gerada a cada boot. |
| `DATABASE_URL` | Não (padrão: `sqlite:///tasks.db`) | URI SQLAlchemy do banco de dados. |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` | Não | Credenciais SMTP para envio de notificações por e-mail. |
| `SEED_ADMIN_PASSWORD` / `SEED_USER_PASSWORD` / `SEED_MANAGER_PASSWORD` | Não | Senhas dos usuários iniciais criados por `seed.py`. Se omitidas, são geradas aleatoriamente e exibidas no console local. |

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000` (ou na porta configurada em `PORT`). O `seed.py` popula o banco SQLite com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Mudanças de Contrato e Segurança

- **Exposição de senhas removida**: o campo `password` nunca é incluído nas respostas JSON de `/users`, `/users/<id>` ou `/login`.
- **Criptografia forte obrigatória**: senhas utilizam `werkzeug.security` (scrypt/PBKDF2 com salt). Hashes MD5 legados não são mais aceitos.
- **Seed sem senhas triviais hardcoded**: `seed.py` lê `SEED_*_PASSWORD` do ambiente ou gera senhas aleatórias seguras no boot local.
- **Validação de configuração no boot**: `Config.validate()` impede inicialização em `FLASK_ENV=production` sem `SECRET_KEY` forte configurada via ambiente.
- **Integridade referencial nativa no SQLite**: `PRAGMA foreign_keys=ON` é habilitado em todas as conexões SQLite (`ON DELETE CASCADE` em `tasks.user_id` e `ON DELETE SET NULL` em `tasks.category_id`).
- **Health check atômico**: `GET /health` valida conectividade ativa via `SELECT 1` e retorna `{"status": "ok", "database": "connected", "timestamp": "..."}` (HTTP 200) ou HTTP 503 se degradado.
