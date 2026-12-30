================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.9.6 + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 6 | HIGH: 4 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] SQL injection e endpoint que executa SQL arbitrário
Pattern: AP-01
Principle: N/A
File: app.py:59-78; models.py:47-50, 57-61, 109-111, 126-129, 140, 148-151, 155-166, 289-297 (principais; 19 queries concatenadas em models.py, mais o endpoint)
Description: `/admin/query` executa qualquer SQL recebido no corpo. Em `models.py`, valores do cliente são concatenados nas queries. As rotas com `<int:id>` (models.py:28, 68, 92, 174) têm risco menor, porque o Flask já converte o valor, assim como models.py:279-281, cujo status passa por uma lista fixa.
Impact: Testado em uma cópia: `/login` com `admin@loja.com' --` e senha errada autentica como admin, e um `UNION` em `/produtos/busca` devolve emails e senhas. Dados legítimos também falham: criar um produto com apóstrofo no nome retorna 500.
Recommendation: Usar placeholders `?` em todas as queries e remover `/admin/query` (T-01).

### [CRITICAL] Nenhuma rota verifica identidade ou permissão
Pattern: AP-05
Principle: N/A
File: app.py:11-30, 47-57, 59-78; controllers.py:167-186, 188-203
Description: O login valida a senha, mas não emite token nem sessão, e nenhuma rota verifica acesso. `/admin/reset-db`, a listagem de usuários, o relatório de vendas e a escrita de produtos estão abertos. `criar_pedido` aceita qualquer `usuario_id` do corpo.
Impact: Qualquer pessoa com acesso à porta pode apagar as quatro tabelas, alterar preços, ler pedidos de terceiros e comprar em nome de outro usuário.
Recommendation: Emitir no login um token assinado com expiração (`itsdangerous.URLSafeTimedSerializer`, já instalado com o Flask) e exigir autenticação e papel conforme a tabela em Contract changes (T-05).

### [CRITICAL] Senhas e chave secreta expostas nas respostas
Pattern: AP-03
Principle: N/A
File: models.py:79-86, 95-102; controllers.py:128-144, 285-289
Description: `GET /usuarios` e `GET /usuarios/<id>` retornam o campo `senha`. `GET /health` retorna `secret_key`, `db_path` e `debug`.
Impact: Uma única requisição sem autenticação entrega a senha de todos os usuários, inclusive a do admin. A chave exposta permitiria forjar qualquer token assinado com ela.
Recommendation: Criar serializers com lista explícita de campos públicos e reduzir `/health` a status, versão, ambiente e contagens (T-03).

### [CRITICAL] Senhas em texto puro
Pattern: AP-04
Principle: N/A
File: models.py:109-111, 126-129; database.py:75-83
Description: A senha é gravada como recebida e comparada dentro do SQL. O seed também insere senhas em texto puro, inclusive a do admin.
Impact: Quem obtiver o arquivo `loja.db` ou explorar a injeção tem as senhas reais, que muitas pessoas reutilizam em outros serviços.
Recommendation: Usar `generate_password_hash(senha, method="pbkdf2:sha256")` e `check_password_hash`. O método padrão do Werkzeug 3 (scrypt) falha nesta máquina, porque o Python 3.9.6 instalado não tem `hashlib.scrypt`. Converter as senhas antigas no primeiro login bem-sucedido, sem recriar o banco (T-04).

### [CRITICAL] Chave secreta fixa no código
Pattern: AP-02
Principle: N/A
File: app.py:7; controllers.py:289
Description: `SECRET_KEY` é um literal (`minh****`), repetido na resposta de `/health`.
Impact: A chave está no histórico do Git e é igual em todos os ambientes. Quem lê o repositório pode assinar tokens válidos.
Recommendation: Ler `SECRET_KEY` do ambiente e documentá-la em `.env.example`. Sem a variável, gerar uma chave aleatória temporária e avisar no log. Tratar a chave atual como comprometida (T-02).

### [CRITICAL] Módulos que acumulam responsabilidades e domínios
Pattern: AP-06
Principle: MVC, SRP
File: controllers.py:1-292; models.py:1-314; app.py:1-88
Description: `controllers.py` reúne validação, regras de negócio, serialização, notificações e SQL (health). `app.py` reúne rotas, configuração, validação e SQL. `models.py` mistura acesso a dados, regras e serialização. Produtos, usuários, pedidos e relatórios dividem os mesmos arquivos.
Impact: Mudanças em um domínio mexem em arquivos usados por todos, e nenhuma regra pode ser testada sem HTTP ou banco.
Recommendation: Separar por camada e por domínio, conforme Proposed structure (T-06).

### [HIGH] Validação ausente ou divergente corrompe dados
Pattern: AP-11
Principle: N/A
File: controllers.py:28-54, 72-90, 118-121, 146-160, 169-171, 195-203, 239-245; models.py:139-146, 294-297
Description: Pedidos não verificam se a quantidade é positiva nem se o usuário existe. A atualização de produto não valida tamanho do nome nem categoria, embora a criação valide. Tipos nunca são verificados, emails duplicados são aceitos e `preco_max=0` é ignorado. Severidade elevada de MEDIUM para HIGH porque a entrada inválida corrompe dados.
Impact: Testado: um pedido com quantidade -5 para o usuário inexistente 9999 retorna 201, grava total de -29999.95 e aumenta o estoque de 10 para 15. O relatório de vendas passa a mostrar faturamento negativo. `preco_min=abc` e corpo que não é JSON retornam 500.
Recommendation: Criar validadores por domínio, compartilhados entre criação e atualização, que respondam 4xx (T-11).

### [HIGH] Regras de negócio e SQL na camada errada
Pattern: AP-07
Principle: MVC, SRP
File: models.py:133-169, 256-262; controllers.py:208-210, 247-250, 264-274; app.py:47-57, 59-78
Description: `models.criar_pedido` verifica estoque e calcula o total, e `models.relatorio_vendas` aplica a política de desconto. Os handlers disparam as notificações de email, SMS e push (simuladas com print). `health_check`, `reset_database` e `executar_query` rodam SQL direto.
Impact: A política de desconto e o cálculo do pedido só podem ser testados com um banco, e trocar o envio simulado por um real exige editar controllers.
Recommendation: Criar services de pedido, relatório e notificação, e manter as queries nos models (T-07).

### [HIGH] Conexão global compartilhada entre requisições
Pattern: AP-08
Principle: DIP
File: database.py:4-12; models.py:1; controllers.py:3
Description: `db_connection` é uma global única, aberta com `check_same_thread=False` e usada por todas as threads do servidor. Models e controllers importam `get_db` diretamente. A mesma função também cria tabelas e insere o seed.
Impact: Requisições simultâneas dividem a mesma transação: o commit de uma grava o trabalho incompleto de outra. Também não é possível trocar o banco em testes.
Recommendation: Abrir uma conexão por requisição em `flask.g`, fechá-la em `teardown_appcontext` e injetar as dependências na montagem da aplicação (T-08).

### [HIGH] Configuração insegura em tempo de execução
Pattern: AP-09
Principle: N/A
File: app.py:8-9, 88; database.py:5
Description: O modo debug está sempre ligado, com o servidor em `0.0.0.0`. `CORS(app)` aceita qualquer origem. Porta, host e caminho do banco são literais.
Impact: O debugger do Werkzeug fica acessível pela rede, protegido só por PIN, e qualquer site pode ler as respostas da API pelo navegador do usuário.
Recommendation: Ler `DEBUG`, `HOST`, `PORT`, `DATABASE_PATH` e `CORS_ORIGINS` do ambiente, com debug desligado por padrão e origens explícitas em `CORS(app, origins=...)` (T-09).

### [MEDIUM] Escritas sem rollback, estoque negativo e registros órfãos
Pattern: AP-14
Principle: N/A
File: models.py:65-70, 133-169; database.py:36-53
Description: `criar_pedido` faz várias escritas sem rollback em caso de erro. O estoque é verificado item a item antes das baixas, e o `UPDATE` não tem condição. A exclusão de produto deixa itens de pedido órfãos, e as tabelas não têm chaves estrangeiras.
Impact: Testado: após uma falha forçada ao inserir itens, o pedido incompleto foi gravado pelo commit da requisição seguinte. Repetir o mesmo produto em dois itens levou o estoque de 8 para -8. Depois da exclusão, o histórico mostra "Desconhecido".
Recommendation: Usar uma transação com rollback e `UPDATE ... WHERE id = ? AND estoque >= ?`. Ao excluir um produto, marcar `ativo = 0`, coluna que já existe e nunca é usada, e ocultá-lo das consultas (T-14).

### [MEDIUM] Tratamento de erros repetido que expõe detalhes internos
Pattern: AP-12
Principle: SRP
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186 (principais; 17 blocos `except Exception`, 16 em controllers.py e 1 em app.py:77); controllers.py:245-252
Description: Todos os handlers repetem o mesmo `except Exception` e devolvem `str(e)`. Não há handler central: uma rota inexistente responde em HTML, e o resto da API em JSON. Alterar o status de um pedido inexistente responde sucesso.
Impact: Mensagens do SQLite chegam ao cliente e ajudam a explorar a injeção. Erros do cliente aparecem como 500, e um pedido inexistente gera a notificação "foi aprovado".
Recommendation: Criar exceções de domínio e handlers centrais com `app.errorhandler`, com mensagem genérica no 500 e detalhes só no log (T-12).

### [MEDIUM] Consultas N+1 em pedidos e no relatório
Pattern: AP-10
Principle: N/A
File: models.py:171-201, 203-233, 139-166, 239-254
Description: Para cada pedido há uma query de itens e, para cada item, uma query de produto: 1 + N + N×M. O relatório faz 5 queries sobre a mesma tabela.
Impact: Medido: 3 pedidos com 2 itens geram 10 queries. Pela mesma conta, 100 pedidos com 3 itens geram 401, sem paginação.
Recommendation: Buscar os itens com o nome do produto em uma única query com `LEFT JOIN` e calcular o relatório com agregação condicional (T-10).

### [MEDIUM] Código duplicado
Pattern: AP-13
Principle: N/A
File: models.py:171-201 e 203-233; models.py:12-21, 31-40, 304-313; models.py:79-86, 95-102; controllers.py:28-50 e 72-90
Description: As duas listagens de pedidos diferem apenas no `WHERE`. O mapeamento de produto aparece três vezes e o de usuário, duas. A validação de produto foi copiada entre criação e atualização, e as cópias já divergiram.
Impact: Uma correção em uma cópia não chega às outras. Hoje a atualização já aceita nome vazio e categoria inválida.
Recommendation: Unificar a consulta de pedidos, os serializers e o validador de produto (T-13).

### [LOW] Print no lugar de logging
Pattern: AP-19
Principle: N/A
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86
Description: Eventos, erros e notificações são escritos com `print`, sem nível nem data. Alguns incluem o email do usuário.
Impact: Não é possível filtrar por severidade, e os erros perdem o stack trace.
Recommendation: Usar o módulo `logging`, com `logger.exception` nos erros, e registrar o id em vez do email (T-19).

### [LOW] Números e textos mágicos
Pattern: AP-16
Principle: N/A
File: models.py:150, 247-262; controllers.py:47-52, 242
Description: Faixas e percentuais de desconto, limites de nome, categorias e status estão escritos dentro da lógica. Os status se repetem em dois arquivos.
Impact: Incluir um status ou mudar uma faixa exige procurar literais, com risco de esquecer algum.
Recommendation: Definir constantes nomeadas junto ao domínio que as usa (T-16).

### [LOW] Código morto
Pattern: AP-18
Principle: N/A
File: database.py:2; models.py:2, 63, 70, 122, 283; controllers.py:200, 268
Description: `os` e `sqlite3` são importados sem uso. Três funções retornam `True` que ninguém lê, o parâmetro `tipo` de `criar_usuario` nunca é passado, `len(itens) == 0` é redundante após `not itens` e o resultado de `SELECT 1` não é lido.
Impact: Ruído na leitura e falsa impressão de que os retornos indicam sucesso.
Recommendation: Remover os trechos listados (T-18).

### [LOW] Nomes pouco descritivos
Pattern: AP-17
Principle: N/A
File: models.py:24, 54, 65, 89, 187, 191, 219, 223; controllers.py:14, 56, 64, 98, 136, 160
Description: `id` encobre a função nativa do Python, e `cursor2` e `cursor3` não dizem o que consultam.
Impact: Dificulta a leitura e favorece o uso da variável errada em loops aninhados.
Recommendation: Usar nomes como `produto_id` e `usuario_id`, só em variáveis internas, sem alterar URLs ou campos JSON (T-17).

## Deprecated APIs
No deprecated APIs identified. A execução com `python -W default` também não emitiu avisos de depreciação.

## Documentation consulted
- Flask 3.1.1 (/pallets/flask): APIs removidas ou depreciadas, nenhuma usada no projeto; conexão em `g` com `teardown_appcontext`; `errorhandler` para `HTTPException` e `Exception`; carga de `.env` depende de `python-dotenv`.
- flask-cors 5.0.1 (/corydolphin/flask-cors): `origins` aceita lista, e o padrão é `*`; nenhuma depreciação encontrada.
- Werkzeug 3.1 (/pallets/werkzeug): `generate_password_hash` e `check_password_hash`; scrypt é o padrão desde a 3.0, e pbkdf2 continua suportado. O uso de `pbkdf2:sha256` foi executado nesta máquina.
- itsdangerous 2.2.0 (/pallets/itsdangerous): assinatura com data, `max_age`, `SignatureExpired` e `BadSignature`.
- Python 3.9 sqlite3 (/python/cpython): `commit`. Depreciações no `sqlite3` da 3.9: not confirmed (a consulta não trouxe resposta para essa versão). `check_same_thread=False` exige serializar escritas, segundo a documentação da 3.15.
- python-dotenv 1.2.1 (/theskumar/python-dotenv): `load_dotenv` para carregar `.env` no início; dependência nova proposta.

## Contract changes
Autenticação: `POST /login` mantém os campos atuais e ganha `token`. As rotas protegidas exigem `Authorization: Bearer <token>` e respondem 401 sem token válido ou 403 sem permissão.

| Acesso | Endpoints |
|---|---|
| Público (como hoje) | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Próprio usuário ou admin | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `POST /pedidos` |
| Somente admin | `GET /usuarios`, `GET /pedidos`, `GET /relatorios/vendas`, `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`, `PUT /pedidos/<id>/status`, `POST /admin/reset-db` |

Outras mudanças:
- `POST /admin/query`: removido, passa a responder 404.
- `GET /usuarios` e `GET /usuarios/<id>`: sem o campo `senha`.
- `GET /health`: sem `secret_key`, `db_path` e `debug`.
- `POST /pedidos`: responde 400 para quantidade que não seja inteiro positivo, usuário inexistente ou soma de itens repetidos acima do estoque.
- `PUT /produtos/<id>`: aplica as mesmas regras de nome e categoria da criação e responde 400.
- `POST /produtos` e `PUT /produtos/<id>`: respondem 400 para campos com tipo incorreto.
- `POST /usuarios`: responde 400 para campos que não sejam texto e 409 para email já cadastrado.
- `PUT /pedidos/<id>/status`: responde 404 para pedido inexistente.
- `GET /produtos/busca`: `preco_min=0` e `preco_max=0` passam a filtrar.
- Pedidos com produto excluído: mostram o nome original em vez de "Desconhecido", nas exclusões feitas após a refatoração.
- Erros 404 e 405 de rota: passam de HTML para JSON.
- CORS: só aceita as origens listadas em `CORS_ORIGINS`; sem a variável, nenhuma origem externa.
- Execução: debug desligado e host `127.0.0.1` por padrão. Para acesso pela rede, definir `HOST=0.0.0.0`.

## Proposed structure
```
code-smells-project/
├── app.py                      # mesmo comando: python app.py
├── requirements.txt            # + python-dotenv
├── .env.example
└── src/
    ├── app.py                  # monta a aplicação e as dependências
    ├── config/
    │   └── settings.py
    ├── database/
    │   ├── connection.py       # conexão por requisição
    │   ├── schema.py
    │   └── seed.py             # execução automática mantida
    ├── models/
    │   ├── produto_model.py
    │   ├── usuario_model.py
    │   ├── pedido_model.py
    │   └── sistema_model.py    # contagens do health e reset
    ├── services/
    │   ├── auth_service.py
    │   ├── pedido_service.py
    │   ├── relatorio_service.py
    │   └── notificacao_service.py
    ├── controllers/
    │   ├── produto_controller.py
    │   ├── usuario_controller.py
    │   ├── auth_controller.py
    │   ├── pedido_controller.py
    │   ├── relatorio_controller.py
    │   └── sistema_controller.py
    ├── validators/
    │   ├── produto_validator.py
    │   ├── usuario_validator.py
    │   └── pedido_validator.py
    ├── views/
    │   ├── routes.py
    │   └── serializers.py
    └── middlewares/
        ├── auth.py
        └── error_handler.py
```

================================
Total: 18 findings
================================
