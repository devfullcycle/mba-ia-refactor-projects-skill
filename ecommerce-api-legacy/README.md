# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

Requer Node.js 20.17 ou mais novo, exigência do driver `sqlite3` 6.

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot. A porta pode ser trocada pela variável de ambiente `PORT` (veja `.env.example`).

Exemplos de requisições estão em `api.http`.

## Estrutura

```
src/
  app.js         entry point: conecta as camadas e abre a porta
  errors.js      erros de negócio
  config/        variáveis de ambiente e logger
  models/        conexão, schema, seeds e acesso a dados por entidade
  services/      checkout, relatório financeiro e hash de senha
  controllers/   validação da entrada e resposta de cada caso de uso
  routes/        URL e método de cada endpoint
  middlewares/   handlers assíncronos e tratamento central de erros
```
