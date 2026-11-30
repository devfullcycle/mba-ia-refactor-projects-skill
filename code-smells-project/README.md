# code-smells-project

API de E-commerce em Python/Flask refatorada seguindo a arquitetura MVC desacoplada.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000` (ou na porta definida em `PORT`). O banco SQLite (`loja.db` ou o caminho definido em `DB_PATH`) é inicializado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Variáveis de Ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `HOST` | `0.0.0.0` | Endereço de bind do servidor HTTP |
| `PORT` | `5000` | Porta do servidor HTTP |
| `DEBUG` | `False` | Habilita modo debug do Flask (`true`/`1`/`yes`) |
| `DB_PATH` | `loja.db` | Caminho do arquivo de banco SQLite |
| `SECRET_KEY` | *(gerado aleatoriamente no boot)* | Chave secreta da aplicação Flask |
| `ADMIN_TOKEN` | *(nenhum — obrigatório para rotas admin)* | Token exigido no header `X-Admin-Token` para rotas administrativas. Se ausente, qualquer chamada retorna `401 Unauthorized` |
| `ENABLE_ADMIN_RESET` | `false` | Feature flag para habilitar `POST /admin/reset-db` (`true`/`1`/`yes`). Desabilitada por padrão (`404 Not Found`) mesmo com token válido |
| `SEED_ADMIN_PASSWORD` | *(gerada aleatoriamente no seed)* | Senha opcional para o usuário `admin@loja.com` quando o banco é semeado do zero |
| `SEED_DEFAULT_PASSWORD` | *(gerada aleatoriamente no seed)* | Senha opcional para os clientes de exemplo quando o banco é semeado do zero |

## Mudanças de Contrato e Segurança

- **`POST /admin/reset-db`**:
  - Passa a exigir autenticação via header `X-Admin-Token` validado em tempo constante (`hmac.compare_digest`) contra `ADMIN_TOKEN` (sem default no código; ausência ou divergência retorna `401 Unauthorized`).
  - Desabilitado por padrão via `ENABLE_ADMIN_RESET=false` (retorna `404 Not Found` quando a flag não está ativa).
- **`POST /admin/query`**:
  - Desativado permanentemente por segurança (`403 Forbidden`), sem execução de SQL arbitrário.
- **`GET /health`**:
  - Em conformidade com sondas de infraestrutura (*liveness/readiness*), executa apenas `SELECT 1` e retorna estritamente `{"status": "ok"|"degraded", "database": "connected"|"unreachable"}` (HTTP `200` ou `503`), sem expor `secret_key`, caminhos internos, flags de debug, versões ou contagens de tabelas.
- **`GET /metrics`**:
  - Endpoint dedicado para contagens operacionais (`produtos`, `usuarios`, `pedidos`), removidas de `/health`.
- **`GET /usuarios` e `GET /usuarios/<id>`**:
  - O campo `senha` nunca é serializado nas respostas da API. Senhas são armazenadas exclusivamente com hash seguro com salt (`werkzeug.security`) e nunca aceitam fallback de senha padrão.

## Arquitetura e Decisões Técnicas

- **MVC Desacoplado**:
  - `models/`: Entidades de domínio com queries 100% parametrizadas (proteção contra SQL Injection), `PRAGMA foreign_keys = ON`, joins consolidados (sem N+1) e exclusão transacional com soft delete seguro.
  - `controllers/`: Orquestradores de regras de negócio com validadores dedicados (`validators.py`) e Guard Clauses lineares.
  - `views/`: Registro explícito de rotas utilizando Flask Blueprints e verbos HTTP declarados, sem SQL direto.
  - `config/`: Centralização de variáveis de ambiente, flags administrativas e constantes de domínio (`settings.py`).
  - `middlewares/`: Guarda de acesso administrativo (`auth.py`) e tratamento centralizado de exceções de domínio e HTTP (`error_handler.py`).
