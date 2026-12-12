# Relatório de Auditoria de Arquitetura — ecommerce-api-legacy

```
================================
RELATÓRIO DE AUDITORIA DE ARQUITETURA
================================
Projeto:   ecommerce-api-legacy
Stack:     JavaScript (Node.js) + Express ^4.18.2
Arquivos:  3 analisados | ~180 linhas de código
Data:      2026-12-12
================================
```

## Resumo

CRITICAL: 9 | HIGH: 3 | MEDIUM: 7 | LOW: 5

## Achados

### #1 [CRITICAL] Segredos e credenciais hardcoded (AP-02)
- **Arquivo:** `src/utils.js:2-5`
- **Descrição:** O objeto `config` traz literais de usuário e senha de banco (`dbPass`), chave do gateway de pagamento (`pk_live_...`) e usuário de SMTP.
- **Impacto:** Quem lê o repositório obtém as credenciais, que permanecem no histórico do git mesmo depois de removidas do código.
- **Recomendação:** Ler a configuração de variáveis de ambiente em `src/config/settings.js`, com `.env.example` versionado. Se os valores forem reais, trocá-los (PB-02).

### #2 [CRITICAL] Dados sensíveis expostos em log (AP-03)
- **Arquivo:** `src/AppManager.js:45`
- **Descrição:** Cada checkout grava no log o número completo do cartão e a chave do gateway.
- **Impacto:** Dados de cartão em claro para quem acessa os logs, o que viola o PCI-DSS. Confirmado em execução.
- **Recomendação:** Remover cartão e chave do log. `src/services/paymentService.js` registra só o resultado e os ids (PB-03).

### #3 [CRITICAL] Armazenamento inseguro de senha (AP-04)
- **Arquivo:** `src/utils.js:17-23`; `src/AppManager.js:18, 68`
- **Descrição:** `badCrypto` repete os 2 primeiros caracteres do base64 da senha e corta em 10. Sem `pwd`, o usuário é criado com a senha `"123456"` (`68`). O seed grava `'123'` em texto puro (`18`).
- **Impacto:** Senhas diferentes geram o mesmo valor. Confirmado em execução: `senhaforte` e `senha123` resultam em `c2c2c2c2c2`. O valor também revela o início da senha.
- **Recomendação:** bcrypt em `src/services/authService.js`, senha obrigatória e seed com hash (PB-04).

### #4 [CRITICAL] Endpoints sem autenticação/autorização (AP-05)
- **Arquivo:** `src/AppManager.js:80, 131`; `src/AppManager.js:40, 73-75`
- **Descrição:** O relatório financeiro e a exclusão de usuário não verificam identidade. No checkout, se o email já existe, a matrícula é feita nessa conta sem conferir `pwd`.
- **Impacto:** Qualquer pessoa lê nomes e valores pagos, apaga usuários e registra matrículas e pagamentos em contas alheias. Confirmado em execução.
- **Recomendação:** Token de admin em `src/middlewares/auth.js` nas rotas administrativas mantidas, e verificação da senha para emails já cadastrados em `src/services/checkoutService.js` (PB-05, PB-04).

### #5 [CRITICAL] God Class (AP-06)
- **Arquivo:** `src/AppManager.js:4-139`
- **Descrição:** `AppManager` abre a conexão (`7`), cria o schema e o seed (`10-23`), registra as rotas (`25-138`) e contém o SQL e as regras de checkout, pagamento e relatório.
- **Impacto:** Nenhuma parte pode ser testada isoladamente, e toda mudança mexe na mesma classe.
- **Recomendação:** Dividir nas camadas de `src/`, com `src/app.js` como composition root (PB-06).

### #6 [CRITICAL] Servidor exposto sem config de ambiente (AP-07)
- **Arquivo:** `src/app.js:12`; `src/utils.js:6`
- **Descrição:** `app.listen` não recebe host, então escuta em todas as interfaces, e a porta é fixa. Sem `NODE_ENV=production` nem middleware de erro, o Express devolve o stack trace ao cliente.
- **Impacto:** A API sem autenticação fica acessível pela rede. Confirmado em execução: um JSON malformado devolve o stack com caminhos internos do servidor.
- **Recomendação:** `HOST` (default `127.0.0.1`) e `PORT` (default `3000`) em `src/config/settings.js`, e erro genérico em `src/middlewares/errorHandler.js` (PB-02, PB-08).

### #7 [CRITICAL] Exceção não tratada que derruba o processo (AP-08)
- **Arquivo:** `src/AppManager.js:46, 68, 92-93`; `src/utils.js:20`
- **Descrição:** `cc.startsWith` (`46`) e `Buffer.from(pwd)` (`utils.js:20`, chamado em `68`) lançam TypeError dentro de callbacks do banco quando `card` ou `pwd` chegam como número. Em `92-93`, `enrollments.length` é lido sem verificar `err`.
- **Impacto:** Uma única requisição anônima, como `{"card": 4111222233334444, ...}`, derruba a API e, como o banco é em memória, apaga todos os dados. Confirmado em execução para `card` e para `pwd`; o caso de `92-93` foi identificado só por leitura.
- **Recomendação:** async/await com `asyncHandler`, `src/middlewares/errorHandler.js` e validação de tipos no controller (PB-08, PB-11, PB-14).

### #8 [CRITICAL] Regra de negócio fora da camada de serviços (AP-10)
- **Arquivo:** `src/AppManager.js:28-78, 80-129`
- **Descrição:** Os handlers decidem a aprovação do pagamento (`46-48`), criam conta e matrícula (`50-75`) e calculam a receita (`108-115`). Sobe de HIGH para CRITICAL porque se soma ao #5 (banco, regra e rotas no mesmo arquivo).
- **Impacto:** As regras não podem ser testadas nem reutilizadas sem HTTP e banco.
- **Recomendação:** Mover para `checkoutService`, `paymentService`, `reportService` e `userService` em `src/services/`, com controllers finos (PB-07).

### #9 [CRITICAL] Operação composta sem transação (AP-13)
- **Arquivo:** `src/AppManager.js:50, 54, 57, 69`
- **Descrição:** O checkout grava usuário, matrícula, pagamento e auditoria em INSERTs separados, sem `BEGIN/COMMIT/ROLLBACK`. O usuário é criado (`69`) antes da decisão do pagamento (`46-48`). Sobe de HIGH para CRITICAL porque a falha parcial envolve pagamento.
- **Impacto:** Uma falha no meio deixa matrícula sem pagamento, e um pagamento recusado deixa a conta criada.
- **Recomendação:** Decidir o pagamento antes das escritas e envolver todas em `withTransaction` no `checkoutService` (PB-10).

### #10 [HIGH] Estado global mutável (AP-11)
- **Arquivo:** `src/utils.js:9-10, 14, 25`
- **Descrição:** `globalCache` e `totalRevenue` são estado de módulo exportado. O cache recebe uma chave por usuário a cada checkout e nunca é lido nem limpo.
- **Impacto:** A memória cresce com o número de usuários, e o estado é compartilhado entre requisições e testes.
- **Recomendação:** Remover os dois, já que nada os lê (PB-09).

### #11 [HIGH] Acoplamento forte sem injeção de dependência (AP-12)
- **Arquivo:** `src/AppManager.js:2, 7`; `src/app.js:8`
- **Descrição:** O construtor cria o próprio `sqlite3.Database` e importa `config` diretamente de `utils`.
- **Impacto:** Não há como trocar o banco ou o gateway por um dublê de teste.
- **Recomendação:** Criar o banco no composition root e injetar em cadeia repositories → services → controllers (PB-09).

### #12 [HIGH] Callback hell (AP-14)
- **Arquivo:** `src/AppManager.js:37-77, 83-128`
- **Descrição:** O checkout aninha até 5 callbacks de banco. O relatório aninha 4 consultas e controla o fim com contadores manuais (`86, 93, 97, 117, 120`).
- **Impacto:** Fluxo difícil de seguir, erros tratados de forma desigual e risco de resposta que nunca chega.
- **Recomendação:** Promises com async/await e guard clauses nos services (PB-11).

### #13 [MEDIUM] Queries N+1 (AP-15)
- **Arquivo:** `src/AppManager.js:83, 92, 104, 106`
- **Descrição:** O relatório faz 1 consulta de cursos, 1 por curso e 2 por matrícula.
- **Impacto:** O número de consultas cresce com os dados: 1.000 matrículas geram mais de 2.000 consultas.
- **Recomendação:** Um `JOIN` único em `src/repositories/reportRepository.js` (PB-12).

### #14 [MEDIUM] Listagem sem paginação (AP-16)
- **Arquivo:** `src/AppManager.js:83, 92`
- **Descrição:** O relatório devolve todos os cursos e todas as matrículas, sem opção de limite.
- **Impacto:** Resposta e uso de memória crescem sem limite.
- **Recomendação:** Aceitar `page` e `limit` opcionais, por curso. Sem eles, a resposta continua completa (PB-12).

### #15 [MEDIUM] Tratamento de erro não centralizado (AP-18)
- **Arquivo:** `src/AppManager.js:38, 41, 51, 55, 57, 70, 84, 104, 106, 133`; `src/app.js:5-10`
- **Descrição:** Cada callback responde ao erro por conta própria e não há middleware de erro. O `err` é ignorado em `57, 104, 106, 133`, e uma falha de banco em `38` vira 404.
- **Impacto:** Falhas ficam invisíveis ou são informadas com a causa errada.
- **Recomendação:** Exceções em `src/utils/errors.js` e conversão única em `src/middlewares/errorHandler.js` (PB-08).

### #16 [MEDIUM] Respostas inconsistentes e status HTTP incorretos (AP-19)
- **Arquivo:** `src/AppManager.js:35, 38, 41, 48, 51, 55, 60, 70, 84, 135`
- **Descrição:** Os erros e a exclusão respondem texto puro, enquanto os demais sucessos respondem JSON. A exclusão devolve 200 mesmo com erro ou usuário inexistente (`135`), e o checkout cria recursos com 200 (`60`).
- **Impacto:** O cliente precisa tratar cada rota de um jeito e não percebe exclusões que falharam. Confirmado em execução com `DELETE /api/users/999`.
- **Recomendação:** JSON em todas as respostas, 201 na criação e 404/409 na exclusão (PB-08).

### #17 [MEDIUM] Validação de entrada frágil (AP-20)
- **Arquivo:** `src/AppManager.js:29-35, 132`
- **Descrição:** O checkout só verifica presença, e `pwd` nem isso. Tipo e formato de email, cartão e curso não são checados, nem o `id` da exclusão.
- **Impacto:** Dados inválidos são gravados e o cartão `"4"` é aceito como pago. O tipo errado leva à queda descrita no #7.
- **Recomendação:** Schemas `zod` em `src/controllers/schemas.js` (PB-14).

### #18 [MEDIUM] Integridade referencial ausente (AP-22)
- **Arquivo:** `src/AppManager.js:14-15, 133`
- **Descrição:** `enrollments` e `payments` não têm `FOREIGN KEY`, e o usuário é apagado sem tratar os registros ligados a ele. A própria resposta (`135`) admite isso.
- **Impacto:** Registros órfãos. Confirmado em execução: depois da exclusão, o relatório mostra `"Unknown"`.
- **Recomendação:** FKs com `ON DELETE RESTRICT` e `PRAGMA foreign_keys = ON` em `src/config/database.js`. Excluir usuário com matrícula passa a responder 409 (PB-16). Ajustado depois da Fase 3: ver [Decisões do usuário](#decisões-do-usuário).

### #19 [MEDIUM] Cabeçalhos de segurança ausentes (AP-23)
- **Arquivo:** `src/app.js:5-10`
- **Descrição:** A aplicação não define `X-Content-Type-Options` nem similares, e mantém o `X-Powered-By` padrão do Express. Não há CORS habilitado, portanto não existe liberação indevida de origens.
- **Impacto:** Menos proteção no navegador e divulgação da tecnologia usada.
- **Recomendação:** `helmet` no composition root (PB-02).

### #20 [LOW] `console.log` como logging (AP-25)
- **Arquivo:** `src/utils.js:13`; `src/app.js:13`
- **Descrição:** Mensagens sem nível nem formato. O log com dados sensíveis está no #2.
- **Impacto:** Não é possível filtrar ou redirecionar por severidade.
- **Recomendação:** `src/utils/logger.js` com nível vindo da config (PB-18).

### #21 [LOW] Magic numbers e magic strings (AP-26)
- **Arquivo:** `src/utils.js:19, 20, 22`; `src/AppManager.js:46, 48, 108`
- **Descrição:** Os literais `10000`, `2`, `10`, o prefixo de cartão `"4"` e os status `"PAID"`/`"DENIED"` aparecem soltos.
- **Impacto:** Significado obscuro e mudanças em vários pontos.
- **Recomendação:** Status em `src/models/paymentModel.js` e regra do cartão em `src/services/paymentService.js` (PB-19).

### #22 [LOW] Nomenclatura ruim (AP-27)
- **Arquivo:** `src/AppManager.js:4, 29-33, 89, 102`; `src/utils.js:17`; `src/app.js:13`
- **Descrição:** Variáveis `u`, `e`, `p`, `cid`, `cc`, `c`, `enr`; nomes `AppManager` e `badCrypto`; mensagem "Frankenstein LMS". O contrato usa `usr`, `eml`, `pwd`, `c_id`.
- **Impacto:** Código e API mais difíceis de ler.
- **Recomendação:** Renomear só os nomes internos. Os campos da API são mantidos e mapeados no controller (PB-20).

### #23 [LOW] Imports não usados e código morto (AP-28)
- **Arquivo:** `src/AppManager.js:2, 26, 104`; `src/utils.js:2, 3, 5, 10, 14`
- **Descrição:** `totalRevenue` é importado e nunca usado; `dbUser`, `dbPass` e `smtpUser` não têm leitores; `globalCache` só é escrito; `email` é consultado e descartado (`104`); `self = this` (`26`) é dispensável.
- **Impacto:** Ruído que esconde as dependências reais.
- **Recomendação:** Remover. As credenciais sem uso não vão para a nova config (PB-17).

### #24 [LOW] Construções não idiomáticas (AP-29)
- **Arquivo:** `src/AppManager.js:29-33, 43, 46, 52, 68, 81, 90, 132`; `src/utils.js:9, 18-21`
- **Descrição:** `let` em variáveis nunca reatribuídas e concatenação de string em um laço de 10.000 voltas para usar só 10 caracteres.
- **Impacto:** Intenção menos clara e processamento desperdiçado.
- **Recomendação:** `const` por padrão e remoção do laço junto com `badCrypto` (PB-20).

## APIs deprecated

Nenhuma API deprecated encontrada para as versões declaradas (Node.js sem versão declarada, testado na v26.13.1 com `--trace-deprecation`, e Express ^4.18.2).

## Mudanças de contrato da API

| # | Endpoint | Antes | Depois | Achado |
|:-:|---|---|---|:-:|
| C1 | `POST /api/checkout` | Sem `pwd`, cria usuário com a senha `123456` | 400 | #3 |
| C2 | `POST /api/checkout` | Email já cadastrado é aceito com qualquer senha, ou sem senha | 401 se a senha não conferir. A senha do usuário do seed vem de `SEED_USER_PASSWORD` (aleatória se não definida) | #4 |
| C3 | `POST /api/checkout` | `card` ou `pwd` numéricos derrubam o processo; formatos inválidos são aceitos | 400 com detalhes. `card` deve ser string de 13 a 19 dígitos e `eml` um email válido | #7, #17 |
| C4 | `POST /api/checkout` | Sucesso responde 200 | 201, com o mesmo corpo (`msg`, `enrollment_id`) | #16 |
| C5 | `POST /api/checkout` | Pagamento recusado deixa o usuário criado | 400 como antes, sem gravar nada | #9 |
| C6 | Todos | Erros em texto puro ou HTML, com stack trace em JSON malformado | JSON `{"error": "..."}`, com `details` na validação e sem stack. Vale também para rota inexistente (404) | #6, #15, #16 |
| C7 | `GET /api/admin/financial-report` | Público | 401 sem `Authorization: Bearer <ADMIN_TOKEN>` (decisão E1: manter com token) | #4 |
| C8 | `GET /api/admin/financial-report` | Ordem de cursos e alunos variável | Ordem fixa por id; `page` e `limit` opcionais (valores inválidos → 400) | #13, #14 |
| C9 | `DELETE /api/users/:id` | Público | 401 sem `Authorization: Bearer <ADMIN_TOKEN>` (decisão E2: manter com token) | #4 |
| C10 | `DELETE /api/users/:id` | Sempre 200 em texto puro | 200 em JSON; 400 para id inválido; 404 se não existir. Com matrículas: 200 com anonimização (o plano original era 409; ver "Ajuste posterior" em [Decisões do usuário](#decisões-do-usuário)) | #16, #18 |
| C11 | Todos | Escuta em todas as interfaces, sem cabeçalhos de segurança | Escuta em `127.0.0.1` (configurável por `HOST`), com cabeçalhos do `helmet` e sem `X-Powered-By` | #6, #19 |

## Endpoints perigosos

| # | Endpoint | Risco | Opções |
|:-:|---|---|---|
| E1 | `GET /api/admin/financial-report` | Qualquer pessoa lê nomes de alunos, valores pagos e receita por curso | (a) manter e proteger com token de admin · (b) remover |
| E2 | `DELETE /api/users/:id` | Qualquer pessoa apaga qualquer usuário, percorrendo os ids | (a) manter e proteger com token de admin · (b) remover |

## Escopo do JWT

Não se aplica: o projeto não tem login com token.

## Dependências novas

| Pacote | Versão | Motivo | Achado |
|---|---|---|:-:|
| `bcryptjs` | `^3.0.2` | Hash de senha | #3 |
| `dotenv` | `^16.4.7` | Carregar `.env` em desenvolvimento | #1, #6 |
| `zod` | `^3.24.1` | Validação de entrada | #7, #17 |
| `helmet` | `^8.0.0` | Cabeçalhos de segurança | #19 |

## Plano da Fase 3

**Estrutura proposta:**

```
ecommerce-api-legacy/
├── package.json                    # "start" continua "node src/app.js"
├── .env.example                    # HOST, PORT, DB_PATH, ADMIN_TOKEN, PAYMENT_GATEWAY_KEY, LOG_LEVEL
└── src/
    ├── app.js                      # composition root e entry point
    ├── config/
    │   ├── settings.js             # variáveis de ambiente
    │   ├── database.js             # conexão, schema com FKs, transação
    │   └── seed.js                 # dados iniciais com senha em hash
    ├── models/                     # user, course, enrollment, payment, auditLog
    ├── repositories/               # user, course, enrollment, payment, auditLog, report
    ├── services/
    │   ├── authService.js          # hash e verificação de senha
    │   ├── checkoutService.js      # caso de uso de checkout, com transação
    │   ├── paymentService.js       # decisão do pagamento, com chave injetada
    │   ├── reportService.js        # receita por curso
    │   └── userService.js          # exclusão de usuário
    ├── controllers/                # checkout, report, user e schemas
    ├── views/
    │   ├── routes.js               # rotas originais
    │   └── serializers.js          # formato JSON das respostas
    ├── middlewares/
    │   ├── errorHandler.js         # exceções → JSON
    │   └── auth.js                 # token de admin
    └── utils/
        ├── errors.js               # exceções de domínio
        └── logger.js               # log com níveis
```

**Etapas** (cada uma seguida de verificação de boot):

1. Config — corrige #1, #6
2. Banco — corrige #18
3. Models — corrige #21
4. Repositories — corrige #13, #14
5. Services — corrige #2, #3, #8, #9, #12
6. Controllers — corrige #17
7. Views — corrige #16
8. Middlewares — corrige #4, #7, #15
9. Composition root e entry point — corrige #5, #11, #19
10. Limpeza — corrige #10, #20, #22, #23, #24

**Arquivos removidos ao final:** `src/AppManager.js`, `src/utils.js` (`src/app.js` é reescrito no mesmo lugar)
**Comando de execução mantido:** `npm start`
**Banco de dados:** SQLite em memória, recriado pelo seed a cada boot. Não há arquivo a apagar.

```
================================
Total: 24 achados
================================
```

## Decisões do usuário

- **Endpoints perigosos:** E1 `GET /api/admin/financial-report` → (a) manter com token; E2 `DELETE /api/users/:id` → (a) manter com token
- **Escopo do JWT:** não se aplica
- **Prosseguir com a Fase 3:** sim (2026-12-12)
- **Ajuste posterior à Fase 3 (2026-12-12):** em C10 e no achado #18, excluir um usuário com matrículas não responde mais 409. Responde 200 e anonimiza nome, email e senha, preservando matrículas e pagamentos. Um usuário já anonimizado responde 404.
