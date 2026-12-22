================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 5 | HIGH: 7 | MEDIUM: 4 | LOW: 2

## Findings

### [CRITICAL] AP-04: Número do cartão e chave do gateway gravados no log
File: src/AppManager.js:45
Description: Em POST /api/checkout, processPaymentAndEnroll escreve no console o número completo do cartão recebido e a chave do gateway de pagamento.
Impact: Quem lê o log obtém os cartões de todas as tentativas de compra, inclusive as recusadas, e a chave de cobrança.
Recommendation: Remover o cartão e a chave do log e registrar só identificadores internos (T-04).

### [CRITICAL] AP-02: Credenciais de produção no código-fonte
File: src/utils.js:2-4
Description: O objeto config contém, como literais, usuário e senha de banco e uma chave do gateway com prefixo de ambiente real. Usuário e senha do banco não são usados. A chave só é usada no log do checkout.
Impact: Os valores ficam no histórico do git. Removê-los do código não basta: se forem reais, precisam ser trocados nos serviços de origem.
Recommendation: Remover as credenciais sem uso, sem manter os valores antigos como padrão, e ler de variáveis de ambiente o que continuar necessário (T-02).

### [CRITICAL] AP-06: Senha com algoritmo caseiro, senha padrão e seed em texto puro
File: src/utils.js:17-23, src/AppManager.js:68, src/AppManager.js:18
Description: badCrypto repete os 2 primeiros caracteres do base64 da senha e corta o resultado em 10 caracteres. O valor depende só dos 12 primeiros bits da senha e não tem salt. Sem pwd, o checkout grava o hash de uma senha padrão fixa. O seed grava a senha em texto puro.
Impact: Senhas com o mesmo início geram o mesmo valor gravado. Há no máximo 4096 resultados possíveis, e contas criadas sem senha recebem uma credencial conhecida.
Recommendation: Usar crypto.scrypt com salt aleatório, inclusive no seed. Sem pwd, gravar o hash de um valor aleatório, sem senha previsível (T-06).

### [CRITICAL] AP-05: Exclusão de usuário sem autenticação
File: src/AppManager.js:131-137
Description: DELETE /api/users/:id apaga o usuário informado sem verificar a identidade de quem chama.
Impact: Os ids são inteiros sequenciais. Um cliente anônimo pode percorrê-los e apagar todos os usuários.
Recommendation: Exigir autenticação e autorização na rota (T-05). Nesta refatoração, mover a rota para as camadas novas.
Contract: A rota apaga um registro por vez, não em massa, então as guidelines não autorizam passar a exigir token. A rota continua aberta, e a autenticação fica como pendência.

### [CRITICAL] AP-03: God Class AppManager
File: src/AppManager.js:4-139
Description: A classe abre a conexão, cria as tabelas, insere o seed, registra as rotas, executa o SQL, decide o pagamento, monta o relatório e formata as respostas HTTP.
Impact: Nenhuma parte pode ser testada isoladamente, e mudanças em usuário, curso, pagamento ou relatório passam pelo mesmo arquivo.
Recommendation: Separar em config, models por entidade, services, controllers, routes e middlewares, mantendo src/app.js como entry point (T-03).

### [HIGH] AP-00: Checkout em conta alheia sem verificar a senha
File: src/AppManager.js:40, src/AppManager.js:73-75
Description: Quando o email já existe, o checkout usa o usuário encontrado e ignora o pwd recebido, sem comparar a senha.
Impact: HIGH porque qualquer pessoa que conheça um email consegue criar matrícula e pagamento em nome do titular. Não permite ler nem apagar dados da conta, por isso não é CRITICAL.
Recommendation: Autenticar o titular antes de associar a compra. Não há transformação específica no playbook.
Contract: Recusar senha divergente mudaria uma resposta hoje bem-sucedida, o que as guidelines não permitem. O comportamento é mantido e fica como pendência.

### [HIGH] AP-11: Relatório financeiro aberto
File: src/AppManager.js:80-129
Description: GET /api/admin/financial-report devolve faturamento por curso, nomes dos alunos e valores pagos, sem autenticação.
Impact: Qualquer cliente que alcance a API vê o faturamento e quem comprou cada curso.
Recommendation: Proteger a rota com um middleware de autenticação administrativa (T-11).
Contract: A rota só lê dados, então as guidelines não autorizam passar a exigir token. Continua aberta com a mesma resposta, e a proteção fica como pendência.

### [HIGH] AP-10: Checkout grava em quatro tabelas sem transação
File: src/AppManager.js:50-63, src/AppManager.js:69-72
Description: Usuário, matrícula, pagamento e auditoria são gravados em instruções independentes, sem rollback. A busca do email e a criação do usuário também são separadas, e a coluna email não tem restrição de unicidade.
Impact: Uma falha no pagamento deixa matrícula sem pagamento. Duas compras simultâneas com o mesmo email novo podem criar dois usuários.
Recommendation: Colocar o checkout em uma transação com rollback e enfileirar as transações, porque o SQLite em memória exige conexão única (T-10). O usuário criado antes de um pagamento recusado continua gravado, como hoje.

### [HIGH] AP-10: Exclusão de usuário deixa matrículas e pagamentos órfãos
File: src/AppManager.js:131-137, src/AppManager.js:14-15
Description: A rota apaga só a linha de users. As tabelas enrollments e payments não têm chave estrangeira, e a própria resposta informa que os registros ficaram "sujos".
Impact: Após a exclusão, o relatório financeiro mostra o aluno como "Unknown", e o banco acumula registros sem dono.
Recommendation: Definir a regra de negócio (bloquear, anonimizar ou apagar em cascata) e aplicá-la em transação (T-10).
Contract: Qualquer uma dessas regras mudaria a resposta da exclusão ou o relatório. O comportamento e o texto são mantidos, e a integridade fica como pendência.

### [HIGH] AP-07: Regras de negócio dentro dos handlers HTTP
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: O handler do checkout valida, busca o curso, cria o usuário, decide a aprovação pelo início do cartão, grava e responde. O handler do relatório calcula a receita e monta a lista de alunos.
Impact: As regras de pagamento e de faturamento só podem ser testadas por HTTP e com banco.
Recommendation: Mover o checkout e o relatório para services, com a decisão de pagamento em uma função própria, e deixar os controllers finos (T-07).

### [HIGH] AP-09: Dependências criadas ou importadas diretamente pela classe
File: src/AppManager.js:2, src/AppManager.js:5-8
Description: O construtor de AppManager cria o próprio banco em memória, e a classe importa diretamente a configuração, o cache e o hash.
Impact: Não é possível trocar o banco ou simular o pagamento em teste sem alterar a classe.
Recommendation: Criar as dependências no entry point e entregá-las por construtor ou parâmetro (T-09).

### [HIGH] AP-08: Cache global mutável sem limite
File: src/utils.js:9, src/utils.js:12-15, src/AppManager.js:59
Description: logAndCache grava em globalCache uma chave por usuário a cada compra. Nada lê, limita ou expira essas entradas.
Impact: A memória cresce com o número de compradores, sem benefício, e o estado é compartilhado por todo o processo.
Recommendation: Remover o cache, já que nenhum fluxo o consulta (T-08).

### [MEDIUM] AP-13: Tipos inválidos no checkout podem derrubar o processo
File: src/AppManager.js:29-35, src/AppManager.js:46, src/AppManager.js:68, src/utils.js:20
Description: O checkout só verifica a presença de usr, eml, c_id e card. Um card numérico falha em startsWith, e um pwd numérico falha em Buffer.from. Os dois erros ocorrem dentro de callbacks do banco, fora do tratamento do Express. DELETE /api/users/:id também não valida o id.
Impact: Uma única requisição anônima com tipo errado encerra a API e apaga o banco em memória.
Recommendation: Validar os tipos no controller antes de qualquer consulta (T-13).
Contract: As entradas que hoje derrubam o processo passam a receber 400 "Bad Request". As demais respostas são mantidas, inclusive o 200 na exclusão de id inexistente.

### [MEDIUM] AP-15: Erros ignorados e sem tratamento central
File: src/AppManager.js:37-38, src/AppManager.js:41, src/AppManager.js:51, src/AppManager.js:55, src/AppManager.js:57-61, src/AppManager.js:70, src/AppManager.js:84, src/AppManager.js:92-93, src/AppManager.js:104-106, src/AppManager.js:133-136, src/app.js:5-10
Description: Os callbacks da auditoria, do relatório e da exclusão ignoram err. Uma falha de banco na busca do curso vira 404. Os outros erros respondem sem registrar a causa. Não há middleware de erro, então JSON inválido cai no tratamento padrão do Express.
Impact: A exclusão responde sucesso mesmo quando falha. Uma falha ao ler matrículas derruba o processo, e um JSON inválido pode devolver o stack trace ao cliente.
Recommendation: Propagar os erros por promises até um middleware central, com a causa só no log (T-15).
Contract: JSON inválido mantém o status 400, sem stack trace nem texto do parser. Erros inesperados mantêm o status original, com mensagem genérica.

### [MEDIUM] AP-12: N+1 no relatório financeiro
File: src/AppManager.js:83-128
Description: O relatório faz uma consulta de cursos, uma de matrículas por curso e duas por matrícula (usuário e pagamento), controladas por contadores manuais e com o bloco de finalização repetido.
Impact: Com N cursos e M matrículas, são 1 + N + 2M consultas por chamada. A ordem dos cursos e dos alunos depende de qual callback termina primeiro.
Recommendation: Usar uma única consulta com LEFT JOIN e agrupar o resultado no service (T-12).
Contract: Os campos e valores são mantidos. A ordem, que hoje pode variar, passa a ser fixa por id crescente.

### [MEDIUM] AP-16: sqlite3 5.1.7 depende de pacotes marcados como deprecated
File: package.json:11, package-lock.json:2021-2043, package-lock.json:1573, package-lock.json:2117, package-lock.json:37, package-lock.json:164, package-lock.json:767, package-lock.json:831, package-lock.json:1078, package-lock.json:1482, package-lock.json:1722
Description: O lockfile marca nove pacotes como deprecated, todos trazidos por sqlite3. Dois são dependências diretas dele (prebuild-install e tar 6), e os outros sete vêm do node-gyp opcional. O aviso do tar cita vulnerabilidades conhecidas. O código em src/ não usa nenhuma API obsoleta da tabela do catálogo.
Impact: A instalação depende de pacotes sem manutenção, e uma versão futura do Node.js pode ficar sem binário compatível.
Recommendation: Atualizar ou substituir o driver, mantendo-o isolado em um módulo de conexão para que a troca afete um só arquivo (T-16). A viabilidade será verificada na Fase 3; se a troca não for segura, fica como pendência.

### [LOW] AP-17: Valores mágicos e nomes sem significado
File: src/AppManager.js:29-33, src/AppManager.js:46-48, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:6, src/utils.js:17-22
Description: O checkout usa u, e, p, cid e cc como variáveis. O prefixo "4", os status "PAID" e "DENIED", a porta, as 10000 repetições e o corte em 10 caracteres aparecem direto no código.
Impact: A regra de aprovação do pagamento fica escondida em uma comparação de texto.
Recommendation: Usar nomes descritivos e constantes no código, sem mudar os nomes dos campos da API (T-17).

### [LOW] AP-18: Código morto e log por console
File: src/AppManager.js:2, src/AppManager.js:45, src/AppManager.js:104, src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:13, src/utils.js:25, src/app.js:13
Description: totalRevenue é importado e nunca usado, globalCache é exportado sem consumidor, dbUser, dbPass e smtpUser não são lidos, e o relatório busca email sem usá-lo. O registro de operações usa console.log sem nível.
Impact: Ruído na leitura e logs difíceis de filtrar.
Recommendation: Remover o que não é usado e centralizar o log em um módulo com níveis (T-18).

================================
Total: 18 findings
================================
