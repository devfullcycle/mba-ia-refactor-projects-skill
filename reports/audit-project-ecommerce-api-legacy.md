================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js 22.20.0) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 5 | LOW: 5

## Findings

### [CRITICAL] Nenhuma rota verifica identidade ou permissão
Pattern: AP-05
Principle: N/A
File: src/AppManager.js:28-78, 80-129, 131-137
Description: O relatório financeiro e a exclusão de usuários não têm controle de acesso. O checkout com um email já cadastrado matricula e cobra em nome desse usuário sem conferir a senha: o `pwd` recebido é ignorado (linhas 73-75).
Impact: Qualquer pessoa com acesso à porta lê receita e nomes de alunos ou apaga usuários. Testado em uma cópia: um checkout só com o email do usuário do seed, sem senha, retorna 200 e cria matrícula na conta dele.
Recommendation: Criar um middleware que exija `Authorization: Bearer <ADMIN_TOKEN>` nas duas rotas administrativas, com comparação por `crypto.timingSafeEqual`. No checkout, exigir a senha correta quando o email já existir (T-05).

### [CRITICAL] Cartão completo e chave do gateway gravados no log
Pattern: AP-03
Principle: N/A
File: src/AppManager.js:45
Description: Cada checkout imprime o número completo do cartão e o valor de `paymentGatewayKey` na mesma linha.
Impact: Quem acessa os logs obtém os cartões dos clientes e a chave de pagamento.
Recommendation: Remover os dois valores do log e registrar apenas o id do curso e o resultado do pagamento (T-03).

### [CRITICAL] Credenciais fixas no código
Pattern: AP-02
Principle: N/A
File: src/utils.js:2-4
Description: O usuário e a senha do banco (`senh****`) e a chave do gateway (`pk_l****`) são literais no objeto `config`.
Impact: Os valores estão no histórico do Git e são iguais em todos os ambientes. Quem lê o repositório tem acesso a eles.
Recommendation: Ler `PAYMENT_GATEWAY_KEY` do ambiente, documentá-la em `.env.example` e remover `dbUser` e `dbPass`, que nada usa. Tratar os valores atuais como comprometidos e trocá-los nos serviços, porque removê-los do código não os tira do histórico (T-02).

### [CRITICAL] Senhas com algoritmo caseiro, em texto puro no seed e com valor padrão
Pattern: AP-04
Principle: N/A
File: src/utils.js:17-23; src/AppManager.js:18, 68
Description: `badCrypto` repete os 2 primeiros caracteres do base64 da senha e corta em 10. O resultado depende só do início da senha. O seed grava a senha em texto puro, e um checkout sem `pwd` cria o usuário com uma senha padrão fixa no código.
Impact: Testado: `123`, `123456` e `12999` geram o mesmo valor. Se esse valor for usado para autenticar, senhas diferentes serão aceitas, e contas criadas sem senha terão uma senha conhecida.
Recommendation: Usar `crypto.scrypt` com salt aleatório de 16 bytes e `crypto.timingSafeEqual`, ambos nativos do Node. Gerar o hash também no seed e exigir `pwd` para usuários novos (T-04).

### [CRITICAL] Classe que concentra todas as responsabilidades
Pattern: AP-06
Principle: MVC, SRP
File: src/AppManager.js:4-139
Description: `AppManager` cria a conexão, as tabelas e o seed, registra as rotas, valida a entrada, decide o pagamento, executa o SQL, calcula a receita e monta as respostas. Usuários, cursos, matrículas, pagamentos e auditoria estão na mesma classe.
Impact: Qualquer mudança mexe no mesmo arquivo, e nenhuma regra pode ser testada sem HTTP e banco.
Recommendation: Separar por camada e por domínio, conforme Proposed structure (T-06).

### [HIGH] Entrada sem validação de tipo derruba o processo
Pattern: AP-11
Principle: N/A
File: src/AppManager.js:29-35, 46, 68, 132; src/utils.js:20
Description: O checkout verifica apenas se os campos existem. `cc.startsWith` e `Buffer.from(pwd)` lançam exceção dentro de um callback do banco quando recebem um número. O `id` da exclusão também não é validado. Severidade elevada de MEDIUM para HIGH porque a entrada inválida encerra o processo.
Impact: Testado: uma única requisição com `card` ou `pwd` numérico encerra o servidor. Como o banco é em memória, todos os dados gravados desde o início se perdem.
Recommendation: Criar um validador para o checkout e outro para o id, chamados pelos controllers, que respondam 400 (T-11).

### [HIGH] Regras de negócio, pagamento e SQL dentro dos handlers
Pattern: AP-07
Principle: MVC, SRP
File: src/AppManager.js:37-76, 83-128, 133
Description: O handler do checkout busca curso e usuário, decide a aprovação do cartão, grava matrícula, pagamento e auditoria e responde. O handler do relatório calcula a receita (linhas 108-110).
Impact: A aprovação do pagamento e o cálculo da receita só podem ser testados subindo o servidor, e trocar o pagamento simulado por um gateway real exige reescrever a rota.
Recommendation: Criar services de checkout, pagamento e relatório, e deixar as queries nos models (T-07).

### [HIGH] Conexão criada na própria classe e cache global mutável
Pattern: AP-08
Principle: DIP
File: src/AppManager.js:7, 59; src/utils.js:9, 12-15
Description: O construtor cria `new sqlite3.Database` e o cache é um objeto de módulo alterado a cada checkout. O cache nunca é lido nem limpo.
Impact: Não é possível trocar o banco ou o pagamento em testes. O cache cresce com cada usuário que compra, sem nenhum uso.
Recommendation: Criar a conexão na inicialização e passá-la aos models, services e controllers pelo construtor. Remover o cache (T-08).

### [MEDIUM] Escritas dependentes sem transação e exclusão que deixa órfãos
Pattern: AP-14
Principle: N/A
File: src/AppManager.js:12-16, 43-73, 131-137
Description: Usuário, matrícula, pagamento e auditoria são gravados em passos separados, sem transação. O usuário é criado antes da decisão do pagamento. As tabelas não têm chave estrangeira nem email único, e a exclusão deixa matrículas e pagamentos sem dono, como a própria resposta informa.
Impact: Testado: um pagamento recusado deixa o usuário cadastrado; uma falha ao gravar o pagamento retorna 500 e deixa a matrícula sem pagamento; três checkouts simultâneos com o mesmo email novo criam usuários repetidos; após a exclusão, o relatório mostra o aluno como `Unknown`.
Recommendation: Decidir o pagamento antes de gravar e colocar as escritas em uma transação com `ROLLBACK` em caso de erro. A conexão é única, então as transações precisam de uma fila para não se misturarem. Adicionar `FOREIGN KEY` e `UNIQUE` no email. Na exclusão, anonimizar o usuário (nome `Unknown`, email e senha nulos, `deleted_at` preenchido), o que remove os dados pessoais e preserva o histórico financeiro (T-14).

### [MEDIUM] Erros ignorados e sem tratamento central
Pattern: AP-12
Principle: N/A
File: src/AppManager.js:38, 41, 51, 55, 57, 70, 84, 92-93, 104, 106, 133-135; src/app.js:5-10
Description: Cinco callbacks ignoram `err` (linhas 57, 92, 104, 106 e 133), e os demais repetem a resposta de erro. Uma falha do banco na busca do curso vira 404. Não há middleware de erro.
Impact: Testado: a exclusão responde "Usuário deletado" quando o banco falha e também para um id inexistente; uma falha ao ler matrículas encerra o processo; um JSON malformado devolve ao cliente uma página HTML com o stack trace e os caminhos do servidor.
Recommendation: Criar erros de domínio e um middleware `(err, req, res, next)`, registrado por último. No Express 4, promises rejeitadas não chegam a ele sozinhas, então os handlers `async` precisam repassar o erro com `next(err)` (T-12).

### [MEDIUM] Dependências com vulnerabilidades conhecidas
Pattern: N/A
Principle: N/A
File: package.json:9-12; package-lock.json
Description: `npm audit --omit=dev` aponta 15 pacotes: 2 críticos, 9 altos, 2 moderados e 2 baixos. Parte vem do Express (`proxy-addr`, `body-parser`, `path-to-regexp`, `qs`) e parte da instalação do `sqlite3` (`tar`, `node-gyp`).
Impact: O servidor usa em produção versões com falhas públicas. A possibilidade de exploração neste projeto não foi avaliada.
Recommendation: Executar `npm audit fix`, sem `--force`, para corrigir o que cabe nas versões atuais. Os itens ligados ao `sqlite3` só são corrigidos na versão 6.0.1, que é uma mudança de versão principal, e ficam pendentes para decisão do usuário.

### [MEDIUM] N+1 queries no relatório financeiro
Pattern: AP-10
Principle: N/A
File: src/AppManager.js:83-127
Description: O relatório faz uma query de cursos, uma de matrículas por curso e mais duas por matrícula (usuário e pagamento). Contadores manuais controlam o fim, com o bloco de encerramento duplicado (linhas 96-98 e 119-121).
Impact: São 1 + C + 2×M queries: 10 cursos com 100 matrículas cada geram 2011 queries por requisição. A ordem dos cursos também depende de qual consulta termina antes.
Recommendation: Buscar tudo em uma query com `LEFT JOIN`, ordenada por curso e matrícula, e agrupar no service (T-10).

### [MEDIUM] Configuração de ambiente fixa no código
Pattern: AP-09
Principle: N/A
File: src/utils.js:6; src/AppManager.js:7
Description: A porta e o caminho do banco são literais em arquivos diferentes, e nada é lido do ambiente. Severidade reduzida de HIGH para MEDIUM porque é apenas configuração espalhada, sem exposição.
Impact: Mudar a porta ou usar um banco em arquivo exige editar o código.
Recommendation: Centralizar em `src/config/settings.js`, com `PORT` (padrão 3000) e `DATABASE_PATH` (padrão `:memory:`), carregando `.env` com `process.loadEnvFile()` e tratando a ausência do arquivo (T-09).

### [LOW] Valores mágicos nas regras de pagamento e senha
Pattern: AP-16
Principle: N/A
File: src/AppManager.js:46, 48, 68, 108; src/utils.js:19-22
Description: O prefixo `"4"` do cartão aprovado, os status `PAID` e `DENIED`, a senha padrão e os limites do hash estão escritos direto na lógica.
Impact: A regra de aprovação não fica clara para quem lê, e um erro de digitação em um status altera a receita sem aviso.
Recommendation: Criar constantes nomeadas junto do model de pagamento e do service de pagamento (T-16).

### [LOW] Nomes pouco descritivos
Pattern: AP-17
Principle: N/A
File: src/AppManager.js:4, 26, 29-33, 52, 89, 102; src/utils.js:17
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`, `enrId`, `c` e `enr`, além de `AppManager` e `badCrypto`, que não dizem o que representam.
Impact: O leitor precisa voltar à origem de cada variável para entender o fluxo.
Recommendation: Renomear as variáveis internas. Os campos do JSON (`usr`, `eml`, `pwd`, `c_id`, `card`) fazem parte do contrato e não mudam (T-17).

### [LOW] Código morto
Pattern: AP-18
Principle: N/A
File: src/utils.js:2-3, 5, 10, 25; src/AppManager.js:2
Description: `dbUser`, `dbPass`, `smtpUser` e `totalRevenue` nunca são usados. `totalRevenue` é importado em `AppManager.js` sem uso, e `globalCache` é exportado sem que ninguém o importe.
Impact: Sugere um banco com senha, envio de email e um acumulador de receita que não existem.
Recommendation: Remover esses itens e o arquivo `utils.js` quando nada mais o importar (T-18).

### [LOW] `console.log` no lugar de logging
Pattern: AP-19
Principle: N/A
File: src/AppManager.js:45; src/utils.js:13; src/app.js:13
Description: As mensagens são impressas sem nível, horário ou contexto.
Impact: Não é possível filtrar erros nem relacionar uma mensagem a uma requisição.
Recommendation: Criar um logger pequeno com nível e horário, sem pacote novo, e passá-lo por injeção (T-19).

### [LOW] Callbacks profundamente aninhados
Pattern: AP-20
Principle: N/A
File: src/AppManager.js:37-77, 83-128
Description: O checkout e o relatório chegam a seis níveis de funções aninhadas dentro do handler, com `self` e `this` usados para a mesma instância.
Impact: É difícil seguir o fluxo e ver quais caminhos não tratam erro.
Recommendation: Encapsular `run`, `get` e `all` em promises no módulo de banco e usar `async/await` com retornos antecipados (T-20).

## Deprecated APIs
No deprecated APIs identified.

Observação: o README atual do repositório `node-sqlite3` marca o pacote como descontinuado e sem manutenção (/tryghost/node-sqlite3, documentação da v6.0.1). As APIs usadas funcionam na 5.1.7, e a execução com `--trace-deprecation` não mostrou avisos. O módulo de banco vai isolar o driver, para facilitar uma troca futura.

## Documentation consulted
- Express 4.22.1 (/websites/expressjs): APIs descontinuadas da versão 4 (`app.del`, `req.acceptsLanguage`, `res.sendfile` e outras), nenhuma usada no projeto; middleware de erro com quatro argumentos; necessidade de repassar erros de handlers `async` com `next(err)`.
- Node.js 22 (/websites/nodejs_latest-v22_x_api): `new Buffer` e `url.parse` são descontinuados e não são usados; `crypto.scrypt` e `crypto.timingSafeEqual`; `process.loadEnvFile` existe desde a 20.12 e deixou de ser experimental na 22.21. A máquina usa a 22.20, onde funcionou no teste sem avisos.
- sqlite3 5.1.7 (/tryghost/node-sqlite3): `Database`, `serialize` e `run` confirmados. APIs descontinuadas na 5.1.7: not confirmed. `lastID`, `changes`, transação, `ROLLBACK` e chave estrangeira: not confirmed na documentação, mas funcionaram em teste com a 5.1.7.

## Contract changes
- `GET /api/admin/financial-report` e `DELETE /api/users/:id`: passam a exigir `Authorization: Bearer <ADMIN_TOKEN>` e respondem 401 sem ele. Se `ADMIN_TOKEN` não estiver configurado, as duas rotas recusam tudo e a inicialização mostra um aviso.
- `GET /api/admin/financial-report`: os cursos passam a vir sempre em ordem de id. Os campos não mudam.
- `POST /api/checkout` com email já cadastrado: exige o `pwd` correto e responde 401 se faltar ou estiver errado.
- `POST /api/checkout` com email novo: `pwd` passa a ser obrigatório e responde 400 se faltar, em vez de usar a senha padrão.
- `POST /api/checkout`: campos com tipo incorreto e email sem formato válido respondem 400.
- `POST /api/checkout`: uma falha do banco ao buscar o curso responde 500, e não 404; uma falha ao gravar a auditoria desfaz a compra e responde 500, e não 200.
- `DELETE /api/users/:id`: responde 404 para usuário inexistente ou já excluído e 400 para id inválido. A mensagem de sucesso passa a ser "Usuário deletado", e o usuário é anonimizado.
- JSON malformado: continua 400, mas com texto simples no lugar da página HTML com stack trace.

Sem mudança: os erros continuam em texto e os sucessos do checkout e do relatório em JSON. O mesmo usuário ainda pode comprar o mesmo curso mais de uma vez, porque bloquear isso é uma decisão de negócio.

## Proposed structure
```
ecommerce-api-legacy/
├── .env.example
├── api.http
├── package.json
├── README.md
└── src/
    ├── app.js                          # ponto de entrada: monta as dependências e inicia
    ├── config/
    │   └── settings.js
    ├── database/
    │   ├── connection.js               # promises, fila e transação
    │   ├── schema.js
    │   └── seed.js
    ├── models/
    │   ├── userModel.js
    │   ├── courseModel.js
    │   ├── enrollmentModel.js
    │   ├── paymentModel.js
    │   └── auditLogModel.js
    ├── services/
    │   ├── checkoutService.js
    │   ├── paymentService.js
    │   ├── passwordService.js
    │   └── reportService.js
    ├── controllers/
    │   ├── checkoutController.js
    │   ├── reportController.js
    │   └── userController.js
    ├── validators/
    │   ├── checkoutValidator.js
    │   └── userValidator.js
    ├── routes/
    │   └── index.js
    ├── middlewares/
    │   ├── adminAuth.js
    │   ├── asyncHandler.js
    │   └── errorHandler.js
    ├── errors.js
    └── logger.js
```

================================
Total: 18 findings
================================
