# Relatório de Auditoria Arquitetural — ecommerce-api-legacy

================================
ARCHITECTURE AUDIT REPORT (INITIAL)
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express (^4.18.2) + SQLite3 (^5.1.6)
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 2 | HIGH: 4 | MEDIUM: 2 | LOW: 2

## Findings

### [CRITICAL] Exposed Hardcoded Sensitive Credentials & Unmasked Credit Card Logging
File: src/utils.js:1-7
Description: Segredos críticos de infraestrutura e produção estão expostos diretamente no código-fonte no objeto `config`, incluindo senha de banco de dados (`dbPass: "senha_super_secreta_prod_123"`) e chave viva de gateway de pagamento (`paymentGatewayKey: "pk_live_1234567890abcdef"`). Adicionalmente, em `src/AppManager.js:45`, o número completo do cartão de crédito do cliente é impresso em texto claro no console junto à chave do gateway (`console.log("Processando cartão " + cc + " na chave " + config.paymentGatewayKey)`).
Impact: Violação direta de normas de segurança e compliance (PCI-DSS, LGPD/GDPR), permitindo que credenciais de produção sejam exfiltradas via repositório de código e que dados de cartão de crédito de clientes fiquem armazenados em logs abertos.
Recommendation: Extrair todas as credenciais sensíveis para variáveis de ambiente (`process.env`) acessíveis através de uma camada isolada `config/index.js` (ou `.env`). Mascarar permanentemente os dados de cartão de crédito antes de qualquer log (exibindo no máximo os 4 últimos dígitos).

### [CRITICAL] Monolithic God Class / God File
File: src/AppManager.js:4-139
Description: A classe `AppManager` concentra todas as responsabilidades do sistema em um único arquivo: inicialização e schema DDL do SQLite (`initDb`), injeção de sementes (seeds), instanciação de rotas HTTP do Express (`setupRoutes`), execução de queries raw SQL, regras de validação de payload, regras de negócio de checkout e pagamento, hashing de senhas, orquestração de matrículas, geração de relatórios e exclusão de entidades.
Impact: Violação gravíssima do Single Responsibility Principle (SRP) e da arquitetura em camadas; torna a aplicação praticamente intestável, com acoplamento rígido que inviabiliza manutenção, evolução e escalabilidade.
Recommendation: Decompor o monólito seguindo o padrão MVC limpo: segregar modelos e acesso ao banco em `models/`, regras e fluxo de negócio em `controllers/`, rotas e transporte HTTP em `routes/`, configurações em `config/` e tratamento de erros em `middlewares/`.

### [HIGH] Direct Database Operations in Controllers/Routes
File: src/AppManager.js:28-137
Description: Todas as interações com o banco de dados (`this.db.get`, `this.db.run`, `this.db.all`) são executadas diretamente dentro dos callbacks de rota do Express (nas rotas `/api/checkout`, `/api/admin/financial-report` e `/api/users/:id`), misturando a camada de transporte com lógica de persistência.
Impact: Forte acoplamento entre o protocolo HTTP e a camada de dados; impossibilita a reutilização de consultas e lógicas de dados em outros contextos (scripts, filas, testes unitários) e dificulta a troca ou evolução do motor de banco.
Recommendation: Encapsular todas as queries SQL em métodos de repositório/model dedicados (`models/Course.js`, `models/User.js`, `models/Enrollment.js`, `models/Payment.js`), deixando para os controllers apenas a orquestração do fluxo de requisição e resposta.

### [HIGH] Broken Cryptography & Weak Insecure Password Hashing
File: src/utils.js:17-23
Description: A função `badCrypto()` implementa um algoritmo caseiro baseado em loop de repetição com `Buffer.from(pwd).toString('base64')` truncando a string para apenas 10 caracteres. Além disso, em `src/AppManager.js:18`, senhas de seed são inseridas em texto puro (`'123'`), e em `src/AppManager.js:68`, é utilizado fallback para senha fraca (`p || "123456"`).
Impact: Os hashes gerados são previsíveis, facilmente reversíveis e vulneráveis a ataques de força bruta e colisão, violando os princípios fundamentais de segurança de armazenamento de senhas.
Recommendation: Substituir o algoritmo inseguro por uma biblioteca criptográfica padrão da indústria com salt (como `bcryptjs` ou o módulo nativo `crypto.scryptSync`/`pbkdf2`), e eliminar fallbacks de senhas triviais hardcoded.

### [HIGH] Unsafe Deletion & Broken Referential Integrity
File: src/AppManager.js:131-137
Description: O endpoint `DELETE /api/users/:id` executa a exclusão de um registro na tabela `users` sem verificar registros vinculados, sem executar exclusão em cascata e sem envolver a operação em transação atômica. Como explicitado no próprio retorno da rota, as tabelas dependentes `enrollments` e `payments` tornam-se registros órfãos no banco de dados.
Impact: Quebra da integridade relacional do banco de dados, corrompendo consultas de histórico financeiro e gerando anomalias estruturais e dados inconsistentes.
Recommendation: Implementar integridade referencial nas foreign keys ou criar um método transacional no Model/Service que execute a remoção coordenada (ou cascata) de pagamentos, matrículas e usuário, ou implementar soft-delete.

### [HIGH] Uncontrolled Mutable Global State
File: src/utils.js:9-15
Description: O módulo exporta variáveis globais mutáveis no escopo da aplicação (`let globalCache = {}; let totalRevenue = 0;`), e a função `logAndCache` manipula diretamente esse estado global compartilhado durante requisições de checkout (`src/AppManager.js:59`).
Impact: Risco crítico de condições de corrida (race conditions) em requisições simultâneas, vazamento contínuo de memória por acúmulo ilimitado no objeto de cache em memória e comportamento não determinístico entre diferentes requisições.
Recommendation: Eliminar variáveis globais mutáveis de escopo de módulo. Utilizar injeção de dependência e serviços com escopo delimitado, ou serviços de cache estruturados (como Redis ou cache LRU com expiração e tamanho limitado).

### [MEDIUM] N+1 Query Problem & Deeply Nested Asynchronous Callbacks (Callback Hell)
File: src/AppManager.js:80-128
Description: No endpoint `GET /api/admin/financial-report`, a aplicação busca todos os cursos e, para cada curso em um loop assíncrono, executa uma nova consulta em `enrollments`. Para cada matrícula encontrada, dispara mais duas consultas sequenciais individuais (`users` e `payments`). O fluxo depende de contadores manuais (`coursesPending`, `enrPending`) para tentar sincronizar os callbacks.
Impact: Degradação severa de desempenho conforme a base de dados cresce (complexidade de queries O(C × E)), explosão de acessos concorrentes ao banco e alto risco de respostas travadas ou vazamentos assíncronos se um dos callbacks falhar.
Recommendation: Reescrever a consulta consolidando os dados em uma única query SQL relacional otimizada usando `LEFT JOIN` entre `courses`, `enrollments`, `users` e `payments`, e adotar `async/await` com Promises.

### [MEDIUM] Inconsistent Error Handling & Hardcoded Plaintext Error Responses
File: src/AppManager.js:35-71
Description: Falhas em consultas SQL e regras de negócio retornam respostas em texto puro inconsistentes com código 500 ou 400 (`"Bad Request"`, `"Erro DB"`, `"Erro Matrícula"`, `"Erro Pagamento"`, `"Erro ao criar usuário"`), sem formato JSON padronizado, sem detalhamento ou logging dos erros reais gerados pelo driver SQLite, e sem middleware de erro global.
Impact: Inconsistência nos contratos de API para os clientes consumidores, impossibilidade de diagnóstico de falhas em produção (falta de rastreabilidade de exceções) e ausência de tolerância a falhas.
Recommendation: Implementar um middleware centralizado de tratamento de erros no Express, padronizar o payload JSON de erro (`{ "error": "...", "message": "..." }`) e garantir logs estruturados das exceções capturadas.

### [LOW] Deprecated Async Callback Pattern & Lack of Modern Async/Await
File: src/AppManager.js:28-137
Description: Toda a camada assíncrona do Express é implementada com callbacks aninhados legados, sem uso de Promises modernas ou da sintaxe `async/await`, nem propagação de erros via `next(err)`.
Impact: Dificuldade de leitura, aumento da complexidade ciclomática e maior propensão a exceções não tratadas (unhandled promise rejections / uncaught exceptions).
Recommendation: Promisificar o acesso ao banco SQLite ou encapsular em camada de serviço assíncrona com `async/await` e blocos `try/catch` estruturados.

### [LOW] Magic Numbers, Cryptic Variable Names & Arbitrary Hardcoded Rules
File: src/AppManager.js:29-33
Description: O endpoint de checkout faz uso de variáveis crípticas com uma ou duas letras (`u`, `e`, `p`, `cid`, `cc`) para extrair os dados do corpo da requisição, e utiliza uma regra mágica hardcoded para simulação de gateway de pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"` na linha 46).
Impact: Dificuldade de legibilidade e manutenibilidade, dificultando a compreensão imediata das regras de negócio por novos desenvolvedores.
Recommendation: Desestruturar os parâmetros de request com nomes semânticos e descritivos (`username`, `email`, `password`, `courseId`, `cardNumber`), e isolar regras de gateway de pagamento em um serviço dedicado com constantes bem definidas.

================================
Total: 10 initial findings
================================

---

# Re-Auditoria Pós-Refatoração

================================
ARCHITECTURE AUDIT REPORT (POST-REFACTOR)
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js v22.14.0) + Express (^4.18.2) + SQLite3 (^5.1.6) (MVC Architecture)
Files:   17 analyzed | ~677 lines of code

## Summary
RESOLVIDO: 11 | PARCIAL: 0 | NÃO RESOLVIDO: 0
Remaining: CRITICAL: 0 | HIGH: 0 | MEDIUM: 0 | LOW: 0

## Findings Status & Verification

### 1. [CRITICAL] Exposed Hardcoded Sensitive Credentials & Unmasked Credit Card Logging (SEC-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| SEC-002.a | "Extrair todas as credenciais sensíveis para variáveis de ambiente (`process.env`) acessíveis através de uma camada isolada `config/index.js` (ou `.env`)." | Variáveis `DB_USER`, `DB_PASS`, `PAYMENT_GATEWAY_KEY`, `SMTP_USER`, `SEED_USER_PASSWORD`, `PORT` e `NODE_ENV` extraídas para objeto imutável (`Object.freeze`) em `src/config/config.js` e documentadas em `.env.example`, eliminando credenciais de produção hardcoded. | `src/config/config.js:1-11`, `.env.example:1-8` | ✔ |
| SEC-002.b | "Mascarar permanentemente os dados de cartão de crédito antes de qualquer log (exibindo no máximo os 4 últimos dígitos)." *(+ sub-problema da Description: impressão de `config.paymentGatewayKey` no log)* | `maskCardNumber()` preserva apenas os últimos 4 dígitos (`**** **** **** 4444`); `PaymentGatewayService.processPayment()` registra apenas o cartão mascarado e um booleano `gateway configurado: true/false`, removendo o vazamento de `config.paymentGatewayKey` que permanecia em `checkoutController.js:39`. | `src/utils/security.js:57-67`, `src/services/paymentGatewayService.js:26-30` | ✔ |

Verificação do Impact:
- Impact original: "Violação direta de normas de segurança e compliance (PCI-DSS, LGPD/GDPR), permitindo que credenciais de produção sejam exfiltradas via repositório de código e que dados de cartão de crédito de clientes fiquem armazenados em logs abertos."
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "senha_super_secreta_prod_123|pk_live_1234567890abcdef"` → 0 ocorrências; `Select-String -Path src\**\*.js -Pattern "console\.log.*(cardNumber|paymentGatewayKey|\bcc\b)"` → 0 ocorrências.
- Reprodução dinâmica: `POST http://127.0.0.1:3101/api/checkout` com cartão `4111222233334444` → HTTP `200`, log emitido `[PAYMENT] Processando cartão **** **** **** 4444 (gateway configurado: true)` sem número completo do cartão e sem valor de `paymentGatewayKey`.
- Conclusão: Impact não reproduzível.

### 2. [CRITICAL] Monolithic God Class / God File (ARCH-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-001.a | "segregar modelos e acesso ao banco em `models/`" | Camada de persistência segregada em `database.js`, `userModel.js`, `courseModel.js`, `enrollmentModel.js` e `paymentModel.js`. | `src/models/database.js:1-187`, `src/models/userModel.js:1-55`, `src/models/courseModel.js:1-25`, `src/models/enrollmentModel.js:1-28`, `src/models/paymentModel.js:1-96` | ✔ |
| ARCH-001.b | "regras e fluxo de negócio em `controllers/`" | Controladores coesos por domínio (`checkoutController.js`, `reportController.js`, `userController.js`) + serviço de gateway dedicado (`paymentGatewayService.js`). | `src/controllers/checkoutController.js:1-85`, `src/controllers/reportController.js:1-14`, `src/controllers/userController.js:1-32`, `src/services/paymentGatewayService.js:1-44` | ✔ |
| ARCH-001.c | "rotas e transporte HTTP em `routes/`" | Roteadores Express dedicados por recurso montados em `src/routes/index.js` e registrados em `src/app.js`. | `src/routes/index.js:1-12`, `src/routes/checkoutRoutes.js:1-8`, `src/routes/reportRoutes.js:1-8`, `src/routes/userRoutes.js:1-8`, `src/app.js:13` | ✔ |
| ARCH-001.d | "configurações em `config/` e tratamento de erros em `middlewares/`" | Configurações isoladas em `src/config/config.js` e tratamento global em `src/middlewares/errorHandler.js`. | `src/config/config.js:1-11`, `src/middlewares/errorHandler.js:1-51`, `src/app.js:24` | ✔ |
| ARCH-001.e | "Decompor o monólito seguindo o padrão MVC limpo" *(remoção do facade legado `src/AppManager.js`)* | Arquivo monolítico/facade `@deprecated` `src/AppManager.js` removido permanentemente do repositório. | `Test-Path src\AppManager.js` → `False` | ✔ |

Verificação do Impact:
- Impact original: "Violação gravíssima do Single Responsibility Principle (SRP) e da arquitetura em camadas; torna a aplicação praticamente intestável, com acoplamento rígido que inviabiliza manutenção, evolução e escalabilidade."
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "AppManager"` → 0 ocorrências; `Test-Path src\AppManager.js` → `False`.
- Reprodução dinâmica: Boot da aplicação via `PORT=3101 node src/app.js` inicializa exclusivamente o Composition Root MVC sem depender de `AppManager`.
- Conclusão: Impact não reproduzível.

### 3. [HIGH] Direct Database Operations in Controllers/Routes (ARCH-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-002.a | "Encapsular todas as queries SQL em métodos de repositório/model dedicados (`models/Course.js`, `models/User.js`, `models/Enrollment.js`, `models/Payment.js`)" | Todas as instruções SQL parametrizadas encapsuladas nos models `courseModel.js`, `userModel.js`, `enrollmentModel.js` e `paymentModel.js`. | `src/models/courseModel.js:4-22`, `src/models/userModel.js:7-52`, `src/models/enrollmentModel.js:4-25`, `src/models/paymentModel.js:5-93` | ✔ |
| ARCH-002.b | "deixando para os controllers apenas a orquestração do fluxo de requisição e resposta" | Controllers e routes não importam `database.js` nem executam SQL; apenas validam entrada, invocam models/services e retornam respostas HTTP JSON. | `src/controllers/checkoutController.js:1-85`, `src/controllers/reportController.js:1-14`, `src/controllers/userController.js:1-32`, `src/routes/checkoutRoutes.js:1-8`, `src/routes/reportRoutes.js:1-8`, `src/routes/userRoutes.js:1-8` | ✔ |

Verificação do Impact:
- Impact original: "Forte acoplamento entre o protocolo HTTP e a camada de dados; impossibilita a reutilização de consultas e lógicas de dados em outros contextos (scripts, filas, testes unitários) e dificulta a troca ou evolução do motor de banco."
- Varredura estática: `Select-String -Path src\controllers\*.js, src\routes\*.js -Pattern "db\.(get|run|all)|SELECT |INSERT |UPDATE |DELETE |require\(['\"]\.\./models/database['\"]\)"` → 0 ocorrências.
- Reprodução dinâmica: Fluxos HTTP (`POST /api/checkout`, `GET /api/admin/financial-report`, `DELETE /api/users/:id`) executam integralmente via camada de models.
- Conclusão: Impact não reproduzível.

### 4. [HIGH] Broken Cryptography & Weak Insecure Password Hashing (SEC-003)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| SEC-003.a | "Substituir o algoritmo inseguro por uma biblioteca criptográfica padrão da indústria com salt (como `bcryptjs` ou o módulo nativo `crypto.scryptSync`/`pbkdf2`)" | Implementado `crypto.pbkdf2Sync` (SHA-512, 100.000 iterações, 64 bytes) com salt aleatório de 16 bytes e verificação em tempo constante (`crypto.timingSafeEqual`). Removido `src/utils.js` (que ainda exportava o alias `badCrypto`). | `src/utils/security.js:3-49`; `Test-Path src\utils.js` → `False` | ✔ |
| SEC-003.b | "e eliminar fallbacks de senhas triviais hardcoded." *(Padrão 13: senha obrigatória no checkout + `hashPassword` rejeitando vazio)* | Eliminado `password \|\| "123456"` de `checkoutController.js`; campo `password`/`pwd` exigido na fronteira com mínimo de 8 caracteres (HTTP 400 caso ausente/curto). Removido fallback aleatório silencioso de `hashPassword()` (agora lança `Error` se vazio/inválido). | `src/controllers/checkoutController.js:17-30`, `src/controllers/checkoutController.js:58-65`, `src/utils/security.js:15-18` | ✔ |
| SEC-003.c | *(Sub-problema da Description: `src/AppManager.js:18`, senhas de seed em texto puro `'123'`)* | Eliminado literal `'123'` do seed em `src/models/database.js`; senha lida de `process.env.SEED_USER_PASSWORD` ou gerada aleatoriamente com `crypto.randomBytes(16).toString('hex')` no boot local e armazenada apenas como hash PBKDF2 com salt. | `src/config/config.js:6`, `src/models/database.js:141-145` | ✔ |

Verificação do Impact:
- Impact original: "Os hashes gerados são previsíveis, facilmente reversíveis e vulneráveis a ataques de força bruta e colisão, violando os princípios fundamentais de segurança de armazenamento de senhas." *(e contas criadas com senha padrão trivial `"123456"` / seed `'123'`)*
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "badCrypto"` → 0 ocorrências; `Select-String -Path src\**\*.js -Pattern "['\"](123456|123)['\"]"` → 0 ocorrências.
- Reprodução dinâmica:
  - `POST /api/checkout` sem `password`/`pwd` → HTTP `400` `{"error":"Bad Request","message":"Campos obrigatórios: username, email, password, courseId, cardNumber"}`, contagem de `users` permanece `1 → 1` (nenhum usuário criado).
  - `POST /api/checkout` com `pwd: "123456"` → HTTP `400` `{"error":"Bad Request","message":"A senha deve ter no mínimo 8 caracteres"}`, contagem de `users` permanece `1 → 1`.
  - `hashPassword("")`, `hashPassword(null)`, `hashPassword(undefined)` → todos lançam `Error`.
  - Seed user (`leonan@fullcycle.com.br`): `verifyPassword("123", hash)` → `false`; `verifyPassword("123456", hash)` → `false`; novo usuário `gui@fullcycle.com.br`: `verifyPassword("senhaforte", hash)` → `true`, `verifyPassword("123456", hash)` → `false`.
- Conclusão: Impact não reproduzível.

### 5. [HIGH] Unsafe Deletion & Broken Referential Integrity (DATA-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| DATA-001.a | "Implementar integridade referencial nas foreign keys" | Habilitado `PRAGMA foreign_keys = ON;` no `initDb()` e declaradas chaves estrangeiras com `ON DELETE CASCADE` em `enrollments` (`user_id`, `course_id`) e `payments` (`enrollment_id`). | `src/models/database.js:90`, `src/models/database.js:110-128` | ✔ |
| DATA-001.b | "ou criar um método transacional no Model/Service que execute a remoção coordenada (ou cascata) de pagamentos, matrículas e usuário" | Implementado `Database.transaction()` com `BEGIN TRANSACTION`/`COMMIT`/`ROLLBACK` e fila sequencial; `UserModel.deleteById()` executa remoção coordenada de `payments`, `enrollments` e `users` dentro da transação atômica. | `src/models/database.js:65-85`, `src/models/userModel.js:40-52`, `src/models/paymentModel.js:13-23`, `src/models/enrollmentModel.js:12-25` | ✔ |

Verificação do Impact:
- Impact original: "Quebra da integridade relacional do banco de dados, corrompendo consultas de histórico financeiro e gerando anomalias estruturais e dados inconsistentes."
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "PRAGMA foreign_keys = ON|ON DELETE CASCADE|BEGIN TRANSACTION"` → presentes em `src/models/database.js:67,90,115,116,126`.
- Reprodução dinâmica: `DELETE http://127.0.0.1:3101/api/users/1` → HTTP `200` `{"message":"Usuário e dados associados deletados com sucesso."}`; consulta pós-deleção retornou `orphan_enrollments = 0` e `orphan_payments = 0`; `GET /api/admin/financial-report` atualizou receita de `Clean Architecture` de `1994` para `997` (e de `997` para `0` em banco só com seed), sem registros `"Unknown"`.
- Conclusão: Impact não reproduzível.

### 6. [HIGH] Uncontrolled Mutable Global State (ARCH-003)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| ARCH-003.a | "Eliminar variáveis globais mutáveis de escopo de módulo." | Eliminadas `globalCache`, `totalRevenue` e o arquivo legado `src/utils.js` (que mantinha o stub `logAndCache`). | `Test-Path src\utils.js` → `False` | ✔ |
| ARCH-003.b | "Utilizar injeção de dependência e serviços com escopo delimitado, ou serviços de cache estruturados" | Configuração congelada (`Object.freeze`) em `src/config/config.js`; classe `Database` encapsulada e exportada (`databaseInstance.Database`) para permitir instâncias isoladas, sem estado mutável de negócio compartilhado entre requisições. | `src/config/config.js:1-9`, `src/models/database.js:6-10`, `src/models/database.js:185-187` | ✔ |

Verificação do Impact:
- Impact original: "Risco crítico de condições de corrida (race conditions) em requisições simultâneas, vazamento contínuo de memória por acúmulo ilimitado no objeto de cache em memória e comportamento não determinístico entre diferentes requisições."
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "globalCache|totalRevenue|logAndCache"` → 0 ocorrências.
- Reprodução dinâmica: Múltiplas requisições sequenciais de `POST /api/checkout` e `GET /api/admin/financial-report` consultam exclusivamente o banco transacional sem acumulação em memória de módulo.
- Conclusão: Impact não reproduzível.

### 7. [MEDIUM] N+1 Query Problem & Deeply Nested Asynchronous Callbacks (Callback Hell) (PERF-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| PERF-001.a | "Reescrever a consulta consolidando os dados em uma única query SQL relacional otimizada usando `LEFT JOIN` entre `courses`, `enrollments`, `users` e `payments`" | `PaymentModel.getFinancialReport()` executa 1 única query SQL com `LEFT JOIN` entre `courses`, `enrollments`, `users` e `payments`, agrupando o resultado via `Map` em memória. | `src/models/paymentModel.js:50-93` | ✔ |
| PERF-001.b | "e adotar `async/await` com Promises." | Eliminados callbacks aninhados e contadores manuais (`coursesPending`, `enrPending`); `ReportController.getFinancialReport()` e `PaymentModel.getFinancialReport()` utilizam `async/await`. | `src/controllers/reportController.js:4-11`, `src/models/paymentModel.js:50-66` | ✔ |

Verificação do Impact:
- Impact original: "Degradação severa de desempenho conforme a base de dados cresce (complexidade de queries O(C × E)), explosão de acessos concorrentes ao banco e alto risco de respostas travadas ou vazamentos assíncronos se um dos callbacks falhar."
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "coursesPending|enrPending"` → 0 ocorrências.
- Reprodução dinâmica: `GET http://127.0.0.1:3101/api/admin/financial-report` → HTTP `200`, retorna agregação completa `[{"course":"Clean Architecture","revenue":1994,"students":[...]},{"course":"Docker","revenue":497,"students":[...]}]` a partir de 1 única query `LEFT JOIN`.
- Conclusão: Impact não reproduzível.

### 8. [MEDIUM] Inconsistent Error Handling & Hardcoded Plaintext Error Responses (CODE-002)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-002.a | "Implementar um middleware centralizado de tratamento de erros no Express" | Middleware global `errorHandler(err, req, res, next)` registrado em `src/app.js` após rotas e fallback 404 JSON. | `src/middlewares/errorHandler.js:16-49`, `src/app.js:16-24` | ✔ |
| CODE-002.b | "padronizar o payload JSON de erro (`{ \"error\": \"...\", \"message\": \"...\" }`)" | Substituídas todas as respostas de erro em texto puro (`res.status(...).send(...)` em `checkoutController.js` e `userController.js`) por JSON padronizado `{ error, message }`; ajustado `errorHandler` para mapear rótulos corretos por status HTTP (`400`, `404`, `500`, etc.). | `src/controllers/checkoutController.js:18-55`, `src/controllers/userController.js:7-25`, `src/middlewares/errorHandler.js:3-10,40-48`, `src/app.js:16-21` | ✔ |
| CODE-002.c | "e garantir logs estruturados das exceções capturadas." | `errorHandler` emite log estruturado em JSON (`level`, `timestamp`, `method`, `url`, `statusCode`, `errorName`, `message`, e `stack` apenas fora de `production`). | `src/middlewares/errorHandler.js:20-34` | ✔ |

Verificação do Impact:
- Impact original: "Inconsistência nos contratos de API para os clientes consumidores, impossibilidade de diagnóstico de falhas em produção (falta de rastreabilidade de exceções) e ausência de tolerância a falhas."
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "res\.(status\(\d+\)\.)?send\("` → 0 ocorrências.
- Reprodução dinâmica:
  - `POST /api/checkout` sem senha → HTTP `400` JSON `{"error":"Bad Request","message":"..."}`.
  - `POST /api/checkout` com curso `999` → HTTP `404` JSON `{"error":"Not Found","message":"Curso não encontrado"}`.
  - `POST /api/checkout` com cartão recusado → HTTP `400` JSON `{"error":"Payment Denied","message":"Pagamento recusado"}`.
  - `POST /api/checkout` com JSON malformado `{invalid json` → HTTP `400` JSON `{"error":"Bad Request","message":"..."}` + log JSON estruturado no stderr.
  - `DELETE /api/users/abc` → HTTP `400` JSON `{"error":"Bad Request","message":"ID inválido"}`; `DELETE /api/users/9999` → HTTP `404` JSON; `GET /api/rota-inexistente` → HTTP `404` JSON.
- Conclusão: Impact não reproduzível.

### 9. [LOW] Deprecated Async Callback Pattern & Lack of Modern Async/Await (DEP-001)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| DEP-001.a | "Promisificar o acesso ao banco SQLite" | Métodos `run()`, `get()`, `all()`, `close()` promisificados e `initDb()` refatorado para `async/await` puro (eliminando `db.serialize(async () => ...)`). | `src/models/database.js:26-57`, `src/models/database.js:87-182` | ✔ |
| DEP-001.b | "ou encapsular em camada de serviço assíncrona com `async/await` e blocos `try/catch` estruturados." | Todos os controllers (`checkoutController.js`, `reportController.js`, `userController.js`) utilizam `async/await`, `try/catch` e propagação `next(error)`. | `src/controllers/checkoutController.js:8-82`, `src/controllers/reportController.js:4-11`, `src/controllers/userController.js:4-29` | ✔ |

Verificação do Impact:
- Impact original: "Dificuldade de leitura, aumento da complexidade ciclomática e maior propensão a exceções não tratadas (unhandled promise rejections / uncaught exceptions)."
- Varredura estática: `Select-String -Path src\controllers\*.js, src\routes\*.js -Pattern "this\.db\."` → 0 ocorrências; `Select-String -Path src\**\*.js -Pattern "db\.serialize"` → 0 ocorrências.
- Reprodução dinâmica: Todos os endpoints executam de forma assíncrona com `async/await` e propagam falhas ao middleware global sem unhandled rejections.
- Conclusão: Impact não reproduzível.

### 10. [LOW] Magic Numbers, Cryptic Variable Names & Arbitrary Hardcoded Rules (CODE-004)
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-004.a | "Desestruturar os parâmetros de request com nomes semânticos e descritivos (`username`, `email`, `password`, `courseId`, `cardNumber`)" | `CheckoutController.processCheckout()` extrai `username`, `email`, `password`, `courseId` e `cardNumber` com retrocompatibilidade explícita aos aliases legados (`usr`, `eml`, `pwd`, `c_id`, `card`). | `src/controllers/checkoutController.js:10-15` | ✔ |
| CODE-004.b | "e isolar regras de gateway de pagamento em um serviço dedicado com constantes bem definidas." | Criado `src/services/paymentGatewayService.js` com constantes congeladas `PAYMENT_STATUS` (`PAID`, `DENIED`) e `APPROVED_CARD_PREFIX = '4'`, removendo `cardNumber.startsWith("4")` hardcoded de `checkoutController.js`. Constantes de criptografia e tamanho mínimo de senha nomeadas em `src/utils/security.js`. | `src/services/paymentGatewayService.js:4-38`, `src/controllers/checkoutController.js:49-55`, `src/utils/security.js:3-7` | ✔ |

Verificação do Impact:
- Impact original: "Dificuldade de legibilidade e manutenibilidade, dificultando a compreensão imediata das regras de negócio por novos desenvolvedores."
- Varredura estática: `Select-String -Path src\controllers\*.js -Pattern "startsWith\(['\"]4['\"]\)|\b(let|const|var)\s+(u|e|p|cid|cc)\b"` → 0 ocorrências.
- Reprodução dinâmica: `POST /api/checkout` aceita tanto payload semântico (`username`, `email`, `password`, `courseId`, `cardNumber`) quanto aliases legados (`usr`, `eml`, `pwd`, `c_id`, `card`); cartão com prefixo `'4'` retorna `200`, prefixo `'5'` retorna `400` (`Payment Denied`).
- Conclusão: Impact não reproduzível.

### 11. [LOW] Dead Code & Unused Legacy Facades (CODE-003) *(Finding adicional identificado na revalidação da Fase 2)*
Status: RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| CODE-003.a | "Remover arquivos legados não utilizados (`src/AppManager.js` `@deprecated` e `src/utils.js` com `badCrypto`/`logAndCache`)." | Ambos os arquivos removidos definitivamente do repositório após verificação de zero referências internas. | `Test-Path src\AppManager.js` → `False`; `Test-Path src\utils.js` → `False` | ✔ |

Verificação do Impact:
- Impact original: "Poluição do namespace, manutenção de aliases inseguros (`badCrypto`) e ambiguidade arquitetural sobre o ponto de entrada real da aplicação."
- Varredura estática: `Select-String -Path src\**\*.js -Pattern "AppManager|badCrypto|logAndCache|utils\.js"` → 0 ocorrências.
- Reprodução dinâmica: Boot da aplicação (`node src/app.js`) e todos os fluxos HTTP executam sem qualquer dependência dos arquivos removidos.
- Conclusão: Impact não reproduzível.

## Validação de Regressão
- Boot: `$env:PORT="3101"; node src/app.js` → Inicializou em `http://127.0.0.1:3101` sem erros (`stderr` vazio), gerando senha aleatória segura para o seed (`leonan@fullcycle.com.br`) e servindo todas as rotas. Servidor encerrado após validação.
- Endpoints principais:
  - `GET /api/admin/financial-report` (inicial) → `200 OK` (`Clean Architecture`: `997`, `Docker`: `0`)
  - `POST /api/checkout` (sem `password`) → `400 Bad Request` JSON (`{"error":"Bad Request","message":"Campos obrigatórios: username, email, password, courseId, cardNumber"}`, 0 usuários criados)
  - `POST /api/checkout` (`pwd: "123456"`) → `400 Bad Request` JSON (`A senha deve ter no mínimo 8 caracteres`, 0 usuários criados)
  - `POST /api/checkout` (válido com aliases `usr/eml/pwd/c_id/card`) → `200 OK` (`{"msg":"Sucesso","enrollment_id":2}`)
  - `POST /api/checkout` (válido com nomes semânticos `username/email/password/courseId/cardNumber`) → `200 OK` (`{"msg":"Sucesso","enrollment_id":3}`)
  - `POST /api/checkout` (cartão recusado `5111...`) → `400 Bad Request` JSON (`{"error":"Payment Denied","message":"Pagamento recusado"}`)
  - `POST /api/checkout` (curso `999`) → `404 Not Found` JSON (`{"error":"Not Found","message":"Curso não encontrado"}`)
  - `GET /api/admin/financial-report` (pós-checkouts) → `200 OK` (`Clean Architecture`: `1994`, `Docker`: `497`)
  - `DELETE /api/users/1` → `200 OK` JSON (`{"message":"Usuário e dados associados deletados com sucesso."}`, `orphan_enrollments=0`, `orphan_payments=0`)
  - `GET /api/admin/financial-report` (pós-delete) → `200 OK` (receita atualizada corretamente, sem alunos `"Unknown"`)
  - `DELETE /api/users/abc` → `400 Bad Request` JSON; `DELETE /api/users/9999` → `404 Not Found` JSON; `GET /api/rota-inexistente` → `404 Not Found` JSON
- Testes automatizados (verificação sintática e suíte dinâmica): `node --check src\**\*.js` (17/17 OK) e `node verify_ecommerce.js` (8/8 cenários + asserções de banco e logs aprovados, exit code `0`).

================================
Total: 0 remaining findings
================================
