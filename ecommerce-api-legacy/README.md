# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

## Configuração

A aplicação sobe sem configuração. Para mudar os padrões, copie `.env.example` para `.env`.

As rotas `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem `Authorization: Bearer <ADMIN_TOKEN>`. Sem `ADMIN_TOKEN` definido, elas sempre respondem 401.

Exemplos de requisições estão em `api.http`.
