================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 6 | LOW: 2

## Findings

### [CRITICAL] AP-04: Hash da senha devolvido nas respostas de usuário e login
File: models/user.py:16-25, routes/user_routes.py:33-40, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:207-211
Description: `User.to_dict()` inclui o campo `password`. Ele é usado em GET /users/<id>, POST /users, PUT /users/<id> e POST /login.
Impact: qualquer cliente anônimo obtém o hash de qualquer usuário percorrendo os ids. Como o hash é MD5 sem salt (ver AP-06), a senha original pode ser recuperada com facilidade.
Recommendation: serializar com lista explícita de campos, sem a senha (T-04).
Contract: o campo `password` sai dessas quatro respostas. Os demais campos ficam.

### [CRITICAL] AP-06: Senha gravada com MD5 sem salt
File: models/user.py:27-32
Description: `set_password` e `check_password` usam `hashlib.md5` direto, sem salt, e comparam os hashes com `==`.
Impact: um vazamento do banco, ou das respostas do finding anterior, expõe as senhas. Senhas iguais geram hashes iguais.
Recommendation: usar `werkzeug.security`. Aceitar o MD5 existente no login e trocá-lo pelo novo hash após a verificação bem-sucedida (T-06). A coluna de 255 caracteres comporta o novo formato.

### [CRITICAL] AP-02: Chave da aplicação e senha de SMTP no código
File: app.py:13, services/notification_service.py:9-10
Description: `SECRET_KEY` e as credenciais da conta de email são literais no código versionado.
Impact: os valores ficam no histórico do repositório. Se a conta de email for real, a senha precisa ser trocada.
Recommendation: ler `SECRET_KEY` do ambiente, com valor aleatório por processo e aviso no log quando ausente. Remover a credencial de SMTP, que não é usada no fluxo (T-02).

### [CRITICAL] AP-04: Hash da senha pode ser gravado no log em erro de criação
File: routes/user_routes.py:87-90
Description: `create_user` imprime `str(e)`. Nas exceções do SQLAlchemy, esse texto inclui os parâmetros do INSERT: nome, email e hash da senha. Ocorre, por exemplo, quando `name` é um objeto JSON ou quando dois cadastros simultâneos usam o mesmo email.
Impact: quem lê o log obtém dados pessoais e o hash da senha.
Recommendation: configurar o engine com `hide_parameters=True` e registrar erros por logger, sem o corpo da requisição (T-04, T-15).

### [HIGH] AP-00: Modo debug fixo em servidor aberto a todas as interfaces
File: app.py:34
Description: `app.run` usa `debug=True` com `host='0.0.0.0'`. Exceções não tratadas devolvem o traceback interativo do Werkzeug.
Impact: HIGH porque qualquer máquina da rede vê código e caminhos internos ao provocar um erro 500. O depurador também permite executar código, embora protegido por PIN.
Recommendation: desligar o debug por padrão e ativá-lo por variável de ambiente, mantendo a porta 5000 (T-02), com tratamento central de erros (T-15).
Contract: erros não tratados mantêm o status e passam a responder JSON genérico, sem traceback nem texto do parser.

### [HIGH] AP-11: Dados pessoais e escrita sem autenticação, com token previsível
File: app.py:15, routes/user_routes.py:10-183, routes/user_routes.py:207-211, routes/report_routes.py:12-155, routes/task_routes.py:11-299
Description: nenhuma rota verifica identidade, e o CORS aceita qualquer origem. O login devolve um token formado por texto fixo mais o id do usuário, que nenhuma rota confere. POST e PUT /users aceitam `role` e `password` de qualquer cliente.
Impact: uma pessoa anônima lista nomes e emails, vira admin, troca a senha de outro usuário ou o exclui junto com suas tasks.
Recommendation: autenticação com token assinado e autorização por papel (T-11), em mudança combinada com os clientes.
Contract: rotas abertas, CORS e formato do token serão mantidos, porque exigir autenticação quebraria os clientes atuais. Fica como pendência.

### [HIGH] AP-07: Regras de negócio e consultas dentro das rotas
File: routes/task_routes.py:11-63, routes/task_routes.py:85-223, routes/task_routes.py:273-299, routes/user_routes.py:42-151, routes/user_routes.py:185-211, routes/report_routes.py:12-155
Description: os handlers validam, consultam, calculam, gravam e montam a resposta. `summary_report` calcula atraso, produtividade e atividade recente em 90 linhas, e `create_task` reúne validação, busca de relacionados e transação.
Impact: atraso, taxa de conclusão e validações só podem ser testados por HTTP e com banco, e já foram copiados em vários pontos.
Recommendation: manter nas rotas só URL e resposta, mover a condução para controllers, as consultas para os models e o relatório para um serviço (T-07).

### [HIGH] AP-09: Aplicação global que acessa o banco ao ser importada
File: app.py:9-31, seed.py:2
Description: `app` é criada no nível do módulo com URI fixa, e `db.create_all()` roda na importação. O seed importa esse módulo para obter a aplicação.
Impact: importar `app` cria ou abre `tasks.db`. Não há como usar outro banco em teste ou outro ambiente sem editar o código.
Recommendation: criar uma função `create_app(config)` que receba a configuração, mantendo `python app.py` e `python seed.py` (T-09).

### [HIGH] AP-09: NotificationService cria a própria dependência de SMTP
File: services/notification_service.py:4-25
Description: a classe fixa host, porta e conta no construtor e abre `smtplib.SMTP` dentro de `send_email`. Nenhum arquivo do projeto a instancia.
Impact: não pode ser testada sem servidor de email real e, se fosse ligada às rotas, faria a requisição esperar pela rede.
Recommendation: remover o serviço, pois não participa do fluxo, em vez de injetar o cliente (T-09, T-18).

### [MEDIUM] AP-13: Validação incompleta de tipos e campos
File: routes/task_routes.py:92-114, routes/task_routes.py:140-144, routes/task_routes.py:166-184, routes/task_routes.py:209-213, routes/task_routes.py:260-264, routes/user_routes.py:61-65, routes/user_routes.py:102-125, routes/report_routes.py:173-180, routes/report_routes.py:196-202
Description: título numérico, `priority` em texto, senha numérica e `?priority=abc` na busca geram exceção não tratada. PUT /categories/<id> não verifica o corpo. `color` não é validada, e PUT /users/<id> aceita nome vazio, recusado na criação.
Impact: entradas simples do cliente viram erro 500, e dados inválidos são gravados.
Recommendation: concentrar as validações em um módulo, com regras compartilhadas entre criação e atualização (T-13).
Contract: os status atuais ficam, inclusive os 500, que passam a ter mensagem genérica. Responder 400 nesses casos ou recusar valores hoje aceitos fica como pendência.

### [MEDIUM] AP-12: Consultas N+1 e contagens separadas
File: routes/task_routes.py:14-57, routes/task_routes.py:275-287, routes/user_routes.py:12-24, routes/report_routes.py:15-43, routes/report_routes.py:53-68, routes/report_routes.py:159-164
Description: GET /tasks busca usuário e categoria dentro do loop. GET /users carrega as tasks de cada usuário só para contar. GET /categories e o relatório geral consultam uma vez por item. As contagens por status e prioridade são consultas individuais, e todas as tasks são carregadas para achar as atrasadas.
Impact: o número de consultas cresce com usuários e categorias. O relatório geral faz 14 consultas fixas mais uma por usuário.
Recommendation: carga antecipada dos relacionamentos, `GROUP BY` nas contagens e filtro de atraso no banco (T-12).

### [MEDIUM] AP-14: Regras repetidas enquanto as versões prontas ficam sem uso
File: models/task.py:38-60, utils/helpers.py:14-23, utils/helpers.py:57-116, routes/task_routes.py:17-39, routes/task_routes.py:71-80, routes/task_routes.py:110-114, routes/task_routes.py:177-183, routes/task_routes.py:283-287, routes/task_routes.py:296, routes/user_routes.py:61, routes/user_routes.py:71, routes/user_routes.py:106, routes/user_routes.py:120, routes/user_routes.py:162-180, routes/report_routes.py:33-43, routes/report_routes.py:67, routes/report_routes.py:132-135, routes/report_routes.py:151
Description: o cálculo de atraso aparece em seis pontos das rotas, embora exista `Task.is_overdue()`. Também se repetem a serialização da task, as listas de status e papéis, a regex de email e a taxa de conclusão, que têm equivalente em models/ ou utils/.
Impact: mudar uma regra exige editar vários pontos, e as cópias podem divergir.
Recommendation: manter uma implementação de cada regra, aproveitar as existentes e apagar as cópias (T-14).

### [MEDIUM] AP-15: Exceções engolidas e sem tratamento central
File: app.py:9-31, routes/task_routes.py:62-63, routes/task_routes.py:137-138, routes/task_routes.py:151-154, routes/task_routes.py:204-205, routes/task_routes.py:221-223, routes/task_routes.py:236-238, routes/user_routes.py:87-90, routes/user_routes.py:130-132, routes/user_routes.py:149-151, routes/report_routes.py:186-188, routes/report_routes.py:207-209, routes/report_routes.py:221-223, utils/helpers.py:46-50, utils/helpers.py:88-89
Description: há vários `except:` sem tipo, e a maioria responde erro sem registrar a causa. O bloco de commit, rollback e erro 500 se repete nas rotas de escrita, e a aplicação não registra nenhum error handler.
Impact: falhas de banco ficam invisíveis, e parte dos erros sai em HTML enquanto o restante sai em JSON.
Recommendation: exceções próprias e tratamento central com log, capturando só tipos específicos (T-15).
Contract: status e mensagens atuais dos erros tratados ficam. Erros não tratados e erros do framework passam ao formato JSON do projeto.

### [MEDIUM] AP-16: APIs deprecated de data e de consulta por id
File: models/category.py:11, models/task.py:15-16, models/task.py:52, models/user.py:14, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-67, seed.py:69-70, seed.py:74, routes/task_routes.py:31, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:72, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:215, routes/task_routes.py:227, routes/task_routes.py:285, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:105, routes/report_routes.py:133, routes/report_routes.py:192, routes/report_routes.py:213
Description: o projeto usa `datetime.utcnow()`, obsoleto desde o Python 3.12, e `Model.query.get()`, legado no SQLAlchemy 2, exigido pelo flask-sqlalchemy 3.1. Os arquivos `.pyc` locais mostram execução em Python 3.14.
Impact: a aplicação emite avisos de deprecação e pode quebrar em uma atualização da linguagem ou da biblioteca.
Recommendation: uma função única com `datetime.now(timezone.utc).replace(tzinfo=None)` e `db.session.get(Model, id)` (T-16). O formato das datas nas respostas não muda.

### [MEDIUM] AP-03: Módulo de relatórios também atende o CRUD de categorias
File: routes/report_routes.py:12-155, routes/report_routes.py:157-223
Description: o blueprint `reports` reúne os dois relatórios e as quatro rotas de categorias, com consultas, regras e respostas no mesmo arquivo.
Impact: MEDIUM, e não CRITICAL, porque o arquivo tem 223 linhas e o restante do projeto já é dividido por domínio. Ainda assim, mudar categorias exige mexer no módulo de relatórios.
Recommendation: separar categorias em rota e controller próprios, com as mesmas URLs (T-03).

### [LOW] AP-17: Valores de negócio soltos e nomes pouco claros
File: routes/task_routes.py:96-114, routes/task_routes.py:167-183, routes/user_routes.py:64, routes/user_routes.py:115, routes/report_routes.py:24-28, routes/report_routes.py:45, routes/report_routes.py:129, models/category.py:14, models/task.py:45-46
Description: limites de título, prioridade e senha, a janela de 7 dias e o corte de prioridade alta são literais nas rotas. Há nomes como `p1` a `p5`, `p` e `d`.
Impact: a intenção fica escondida, e alterar um limite exige procurar cada ocorrência.
Recommendation: usar constantes nomeadas, aproveitando as de utils/helpers.py, e nomes descritivos (T-17).

### [LOW] AP-18: Código, imports e dependências sem uso, e log com print
File: app.py:7, models/task.py:3, models/task.py:38-60, models/user.py:34-38, routes/task_routes.py:7, routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:6, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, routes/report_routes.py:7-8, services/notification_service.py:1-48, utils/helpers.py:2-116, requirements.txt:4-6
Description: `NotificationService`, as funções e constantes de helpers.py e quatro métodos dos models não são usados no fluxo. Há imports sobrando e três dependências que nenhum arquivo importa. Operações são registradas com `print`.
Impact: o leitor supõe comportamentos que não existem, como o envio de email, e os logs não têm nível para filtrar.
Recommendation: remover o que continuar sem uso depois de aproveitar as regras do AP-14 e adotar `logging` (T-18).

================================
Total: 17 findings
================================
