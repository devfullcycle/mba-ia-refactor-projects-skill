# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express refatorada para a arquitetura **MVC** no desafio `refactor-arch`.

## Arquitetura

```text
src/
├── config/config.js                   # Configurações lidas de variáveis de ambiente (imutável)
├── models/
│   ├── database.js                    # Conexão SQLite promisificada, transações atômicas e seeds seguros
│   ├── userModel.js                   # Persistência e exclusão transacional de usuários
│   ├── courseModel.js                 # Consultas parametrizadas de cursos
│   ├── enrollmentModel.js             # Persistência de matrículas
│   └── paymentModel.js                # Pagamentos, auditoria e relatório financeiro (LEFT JOIN único)
├── services/
│   └── paymentGatewayService.js       # Regras de aprovação do gateway e log PCI-DSS mascarado
├── controllers/
│   ├── checkoutController.js          # Orquestração de checkout com validação estrita na fronteira
│   ├── reportController.js            # Orquestração do relatório financeiro
│   └── userController.js              # Orquestração da exclusão de usuários
├── routes/
│   ├── index.js                       # Agregador de rotas /api
│   ├── checkoutRoutes.js              # POST /api/checkout
│   ├── reportRoutes.js                # GET /api/admin/financial-report
│   └── userRoutes.js                  # DELETE /api/users/:id
├── middlewares/
│   └── errorHandler.js                # Tratamento centralizado de erros em JSON estruturado
├── utils/
│   └── security.js                    # PBKDF2 com salt aleatório, verifyPassword e maskCardNumber
└── app.js                             # Composition Root Express
```

## Variáveis de Ambiente

Veja `.env.example`:

- `PORT` (padrão `3000`): porta HTTP da aplicação.
- `NODE_ENV` (padrão `development`): ambiente de execução (`development` | `production`).
- `DB_USER`, `DB_PASS`, `PAYMENT_GATEWAY_KEY`, `SMTP_USER`: credenciais e chaves configuradas externamente.
- `SEED_USER_PASSWORD` (opcional): senha para o usuário seed (`leonan@fullcycle.com.br`). Se omitida, uma senha aleatória segura é gerada via `crypto.randomBytes` no boot local (sem senha literal trivial).

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000` (ou na porta definida em `PORT`). O banco SQLite é em memória e carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Mudanças de Contrato (Correções de Segurança e Padronização)

- **`POST /api/checkout` — Senha obrigatória (sem fallback padrão):**
  - Os campos `password` (ou alias legado `pwd`) passaram a ser **obrigatórios** e devem ter **no mínimo 8 caracteres**.
  - Requisições sem senha ou com senha inferior a 8 caracteres retornam **HTTP `400`** com JSON `{ "error": "Bad Request", "message": "..." }` e **não** criam nenhum usuário no banco (eliminando o fallback legado `password || "123456"`).
  - Aceita nomes semânticos (`username`, `email`, `password`, `courseId`, `cardNumber`) mantendo retrocompatibilidade com os aliases legados (`usr`, `eml`, `pwd`, `c_id`, `card`).
- **Padronização de respostas de erro em JSON:**
  - Todas as respostas de erro (`400`, `404`, `500`) retornam JSON padronizado no formato `{ "error": "...", "message": "..." }` em vez de texto puro.
- **`DELETE /api/users/:id`:**
  - Retorna JSON `{ "message": "Usuário e dados associados deletados com sucesso." }` com remoção transacional em cascata de `payments`, `enrollments` e `users` (sem registros órfãos).
