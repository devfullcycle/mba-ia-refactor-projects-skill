================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 6 | HIGH: 7 | MEDIUM: 4 | LOW: 2

## Findings

### [CRITICAL] AP-01: SQL montado por concatenação em quase todo o models.py
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-297
Description: As consultas concatenam valores ao SQL. São exploráveis os textos da requisição em login_usuario, criar_usuario, criar_produto, atualizar_produto e buscar_produtos, além de usuario_id e produto_id em criar_pedido. As consultas com id da rota (<int:id>), id do banco ou status de lista fechada não são exploráveis hoje, mas repetem o padrão.
Impact: É possível entrar em POST /login sem conhecer a senha e ler outras tabelas por GET /produtos/busca. Um nome legítimo com apóstrofo também causa erro 500.
Recommendation: Usar parâmetros (?) em todas as consultas (T-01).
Contract: Entrada com sintaxe SQL, inclusive apóstrofo, passa a ser tratada como dado. Tipos errados que hoje respondem 500 continuam com 500.

### [CRITICAL] AP-05: Rotas administrativas destrutivas sem autenticação
File: app.py:47-57, app.py:59-78
Description: POST /admin/query executa qualquer SQL recebido no corpo. POST /admin/reset-db apaga as quatro tabelas. Nenhuma das duas verifica a identidade de quem chama.
Impact: Uma única requisição anônima lê, altera ou apaga todo o banco da loja.
Recommendation: Manter as rotas e exigir X-Admin-Token, comparado em tempo constante com ADMIN_TOKEN (T-05).
Contract: Token ausente, errado ou não configurado no servidor responde 403, antes da leitura do corpo. O resultado de /admin/query deixa de trazer colunas de senha.

### [CRITICAL] AP-04: Senhas e chave secreta devolvidas pela API
File: models.py:79-86, models.py:95-102, controllers.py:276-290
Description: GET /usuarios e GET /usuarios/<id> incluem o campo senha. GET /health inclui secret_key.
Impact: Qualquer cliente anônimo obtém a senha de todos os usuários, inclusive a do administrador, e a chave que assina sessões do Flask.
Recommendation: Serializar com lista explícita de campos públicos (T-04).
Contract: Sai senha das duas rotas de usuário e sai secret_key de /health. Os demais campos permanecem.

### [CRITICAL] AP-06: Senhas gravadas e comparadas em texto puro
File: models.py:109-111, models.py:126-129, database.py:75-83
Description: criar_usuario e o seed gravam a senha como recebida, e login_usuario a compara na própria consulta SQL.
Impact: Quem obtiver o arquivo loja.db tem todas as senhas prontas para uso.
Recommendation: Usar werkzeug.security, buscar pelo email e verificar o hash depois. Converter uma vez, em transação, as senhas de bancos existentes (T-06).

### [CRITICAL] AP-02: SECRET_KEY fixa no código
File: app.py:7, controllers.py:289
Description: A chave secreta do Flask é um literal em app.py, repetido no corpo de /health.
Impact: O valor está no histórico do repositório e deve ser considerado comprometido.
Recommendation: Ler SECRET_KEY do ambiente. Sem a variável, gerar um valor aleatório por processo e avisar no log (T-02).

### [CRITICAL] AP-03: Módulos que concentram todos os domínios e várias funções
File: app.py:1-88, controllers.py:1-292, database.py:7-86, models.py:1-314
Description: app.py reúne configuração, rotas, SQL administrativo e inicialização. controllers.py atende todos os domínios e consulta o banco em health_check. models.py junta produtos, usuários, pedidos e relatório. get_db conecta, cria tabelas e insere o seed.
Impact: Nenhum domínio pode ser testado isoladamente, e qualquer mudança passa pelos mesmos arquivos.
Recommendation: Separar em config, models, services, controllers, routes e middlewares, com um arquivo por domínio (T-03).

### [HIGH] AP-10: Criação de pedido sem controle de concorrência nem rollback
File: models.py:133-169
Description: criar_pedido confere o estoque em um loop (139-146) e só o reduz em outro (154-166), sem repetir a condição. Não há rollback em caso de erro.
Impact: Pedidos simultâneos vendem mais do que existe. O mesmo ocorre em um único pedido que repete o produto: cada item passa na conferência, mas a soma deixa o estoque negativo. Escritas pendentes de uma falha podem ser confirmadas pelo commit de outra requisição.
Recommendation: Usar uma transação com rollback e reduzir com UPDATE ... WHERE estoque >= ?, conferindo se a linha mudou (T-10).
Contract: Nos casos em que hoje o estoque ficaria negativo (concorrência ou produto repetido), a resposta passa de 201 para o 400 "Estoque insuficiente" já existente. É consequência da redução atômica exigida pelas guidelines.

### [HIGH] AP-08: Conexão global compartilhada entre threads
File: database.py:4-12
Description: get_db guarda uma única conexão em variável global, com check_same_thread=False. O servidor do Flask atende requisições em várias threads.
Impact: Requisições simultâneas dividem a mesma transação: o commit de uma confirma escritas incompletas da outra.
Recommendation: Abrir uma conexão por requisição e fechá-la ao final (T-08).

### [HIGH] AP-00: Modo debug ativo em servidor aberto à rede
File: app.py:8, app.py:88
Description: A aplicação sobe com debug=True em 0.0.0.0. Um erro não tratado, como o de POST /admin/query com corpo JSON null, abre o depurador do Werkzeug.
Impact: Severidade HIGH porque o depurador expõe código e stack trace a qualquer cliente da rede. Seu console executa código Python, protegido apenas por um PIN.
Recommendation: Desligar o debug por padrão e ativá-lo por variável de ambiente, na camada de configuração (T-02).
Contract: O campo debug de /health passa a mostrar o valor real. Erros 500 não tratados mantêm o status, com mensagem genérica.

### [HIGH] AP-11: Dados pessoais e financeiros em rotas abertas
File: app.py:18-19, app.py:24-26, app.py:28, controllers.py:167-183
Description: Usuários, pedidos e relatório de vendas são consultados sem autenticação, e qualquer pessoa altera o status de um pedido. O login não emite credencial que as rotas possam verificar. O CORS aceita qualquer origem (app.py:9).
Impact: Nomes, emails, histórico de compras e faturamento ficam disponíveis a qualquer pessoa.
Recommendation: Criar autenticação e autorização por usuário, em uma mudança de contrato planejada à parte (T-11).
Contract: As rotas continuam abertas. Somente os campos sensíveis do AP-04 saem. O restante ficará como pendência.

### [HIGH] AP-10: Relações sem integridade entre pedidos, produtos e usuários
File: database.py:36-53, models.py:65-70, models.py:148-151, controllers.py:245-250
Description: As tabelas não têm chaves estrangeiras. deletar_produto remove produtos já vendidos, e criar_pedido aceita usuário inexistente. O cancelamento só imprime "Devolver estoque", sem devolvê-lo.
Impact: Itens antigos aparecem como "Desconhecido", há pedidos sem dono, e o estoque de pedidos cancelados não volta.
Recommendation: Definir chaves estrangeiras, exclusão lógica pela coluna ativo e devolução de estoque (T-10).
Contract: Comportamento mantido, pois a correção mudaria respostas. Ficará como pendência.

### [HIGH] AP-07: Regra comercial no acesso a dados e notificações no controller
File: models.py:137-146, models.py:256-273, controllers.py:208-210, controllers.py:247-250
Description: relatorio_vendas calcula faixas de desconto e ticket médio junto das consultas, e criar_pedido calcula o total e decide sobre estoque. Os controllers simulam email, SMS e push com print.
Impact: Desconto e total só podem ser testados com banco, e as notificações só podem ser trocadas alterando o controller.
Recommendation: Mover essas regras para serviços de pedidos, relatório e notificação (T-07).

### [HIGH] AP-09: Banco obtido diretamente dentro de cada função
File: database.py:5, database.py:10, models.py:1, controllers.py:3, controllers.py:266, app.py:4, app.py:49, app.py:66
Description: Todas as funções de models.py, além de health_check e das rotas administrativas, chamam get_db(). O caminho do banco é fixo no módulo.
Impact: Testar com outro banco exige alterar variáveis internas de database.py.
Recommendation: Receber a conexão por parâmetro ou construtor e ler o caminho da configuração (T-09).

### [MEDIUM] AP-13: Validação ausente ou diferente entre rotas
File: controllers.py:37-50, controllers.py:72-92, controllers.py:118-121, controllers.py:153-160, controllers.py:169-171, controllers.py:195-203, controllers.py:239-245, models.py:139-146
Description: Quantidade negativa é aceita em pedidos. PUT /produtos não confere tamanho do nome nem categoria, ao contrário do POST. Email repetido é aceito. A mudança de status responde 200 para pedido inexistente. Tipos errados, item sem campos e preco_min não numérico viram exceção.
Impact: Uma quantidade negativa cria pedido com total negativo e aumenta o estoque. Erros do cliente aparecem como 500.
Recommendation: Centralizar a validação explícita de presença e tipo (T-13).
Contract: Os status atuais são mantidos, inclusive os 500, com mensagem genérica. Recusar o que hoje é aceito (quantidade negativa, categoria inválida no PUT, email repetido, pedido inexistente) ficará como pendência.

### [MEDIUM] AP-12: Consultas N+1 na listagem de pedidos
File: models.py:177-200, models.py:209-232, models.py:239-254
Description: Cada pedido gera uma consulta de itens, e cada item gera outra para o nome do produto. O relatório faz cinco consultas à mesma tabela.
Impact: Listar 100 pedidos com 3 itens cada executa 401 consultas.
Recommendation: Buscar itens e nomes com JOIN e agregar o relatório em uma consulta (T-12).

### [MEDIUM] AP-15: Tratamento de erro repetido que expõe a exceção
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78
Description: Os 16 controllers repetem o mesmo try/except e devolvem str(e). Só três deles registram o erro.
Impact: O cliente recebe detalhes do SQL e do código, e a maioria das falhas não deixa registro.
Recommendation: Criar um tratamento central que registre o erro e responda no formato do projeto (T-15).
Contract: Mesmo status, com mensagem genérica no lugar do texto da exceção.

### [MEDIUM] AP-14: Serialização, consulta e validação duplicadas
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-46, controllers.py:72-90
Description: O produto é serializado em três lugares e o usuário em dois. As duas listagens de pedidos só diferem no filtro. A validação de produto está copiada entre criação e atualização.
Impact: As cópias já divergiram: a atualização de produto perdeu regras que a criação tem.
Recommendation: Manter um serializador por entidade, uma consulta de pedidos com filtro opcional e um validador comum (T-14).

### [LOW] AP-17: Valores de negócio soltos e nomes pouco claros
File: models.py:257-262, controllers.py:47-52, controllers.py:242, models.py:187-193, models.py:219-225, controllers.py:14, controllers.py:56, controllers.py:160
Description: Faixas de desconto, limites do nome, categorias e status estão escritos no meio da lógica. Há nomes como cursor2 e cursor3, e id encobre a função nativa.
Impact: Mudar uma faixa de desconto ou um status exige procurar cada ocorrência.
Recommendation: Extrair constantes nomeadas e renomear as variáveis (T-17).

### [LOW] AP-18: Imports sem uso e log com print
File: database.py:2, models.py:2, controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, app.py:56, app.py:83-86
Description: os e sqlite3 são importados sem uso. Operações e erros são registrados com print, três deles com o email do usuário.
Impact: Os logs não têm nível nem filtro e acumulam dados pessoais.
Recommendation: Remover os imports e usar logging, com o id no lugar do email (T-18).

================================
Total: 19 findings
================================
