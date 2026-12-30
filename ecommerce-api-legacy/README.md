# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

### Configuração

As variáveis são opcionais e lidas de um arquivo `.env` na raiz do projeto:

```bash
cp .env.example .env
```

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |
| `DATABASE_PATH` | `:memory:` | Arquivo do SQLite |
| `ADMIN_TOKEN` | nenhum | Token das rotas administrativas. Sem ele, elas respondem sempre 401 |
| `PAYMENT_GATEWAY_KEY` | nenhum | Chave do gateway (o pagamento atual é simulado) |

Requer Node.js 20.12 ou superior.

## Autenticação

- `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o cabeçalho `Authorization: Bearer <ADMIN_TOKEN>`.
- `POST /api/checkout` exige `pwd`: cria a senha de um email novo ou confere a de um email já cadastrado.

## Estrutura

```
routes → controllers → services → models → database
```

`src/app.js` cria as dependências, monta a aplicação e inicia o servidor.

Exemplos de requisições estão em `api.http`.
