# Relatório de Auditoria de Arquitetura — code-smells-project

```
================================
RELATÓRIO DE AUDITORIA DE ARQUITETURA
================================
Projeto:   code-smells-project
Stack:     Python + Flask 3.1.1
Arquivos:  4 analisados | ~780 linhas de código
Data:      2026-12-12
================================
```

## Resumo

CRITICAL: 9 | HIGH: 3 | MEDIUM: 8 | LOW: 6

## Achados

### #1 [CRITICAL] SQL Injection (AP-01)
- **Arquivo:** `models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299`
- **Descrição:** Quase todas as queries com valores são montadas por concatenação. São exploráveis pela requisição o login (`models.py:109-111`), o cadastro (`126-129`), a busca (`289-299`), a criação/edição de produto (`47-50`, `57-61`) e a criação de pedido (`140-166`). Nas rotas com `<int:id>` e nas consultas que usam ids do banco, o valor é inteiro e não é explorável hoje, mas o padrão é o mesmo.
- **Impacto:** Confirmado em execução: `email = "' OR 1=1 --"` faz login como Admin; um `UNION SELECT` na busca devolve as senhas de todos os usuários; um `nome` forjado no cadastro cria um usuário `admin`. Um apóstrofo legítimo (`D'Agua`) causa erro 500.
- **Recomendação:** Usar queries parametrizadas (`?`) em todos os acessos, concentrados em `src/repositories/` (PB-01).

### #2 [CRITICAL] Segredos e credenciais hardcoded (AP-02)
- **Arquivo:** `app.py:7`; `controllers.py:289`
- **Descrição:** A `SECRET_KEY` está escrita no código e repetida como literal no health check.
- **Impacto:** Quem lê o repositório (ou chama `/health`) conhece a chave, que permanece no histórico do git.
- **Recomendação:** Ler de variável de ambiente em `src/config/settings.py`, com chave aleatória no boot como default, e documentar em `.env.example`. A chave atual deve ser considerada comprometida (PB-02).

### #3 [CRITICAL] Dados sensíveis expostos em resposta (AP-03)
- **Arquivo:** `models.py:83, 99`; `controllers.py:287-289`
- **Descrição:** `GET /usuarios` e `GET /usuarios/<id>` devolvem o campo `senha`. `GET /health` devolve `secret_key`, `debug` e `db_path`.
- **Impacto:** Qualquer cliente anônimo obtém as senhas de todos os usuários e a chave da aplicação.
- **Recomendação:** Serializar por lista de campos públicos em `src/views/serializers.py` e reduzir o health check ao estado do serviço (PB-03).

### #4 [CRITICAL] Armazenamento inseguro de senha (AP-04)
- **Arquivo:** `models.py:109-111, 126-129`; `database.py:75-83`
- **Descrição:** As senhas são gravadas e comparadas em texto puro, inclusive as do seed (`admin123`, `123456`, `senha123`).
- **Impacto:** Qualquer leitura do banco entrega todas as senhas prontas para uso.
- **Recomendação:** Hash com bcrypt em `src/services/usuario_service.py`, com o seed gravando hashes (PB-04).

### #5 [CRITICAL] Endpoints sem autenticação/autorização (AP-05)
- **Arquivo:** `app.py:14-16, 18-19, 24-26, 28, 47-57, 59-78`
- **Descrição:** Nenhuma rota verifica identidade. `/admin/query` executa o SQL do corpo, `/admin/reset-db` apaga as quatro tabelas, e usuários, pedidos e relatório financeiro são públicos. O login valida a senha, mas não emite token nem sessão. Assim, o `tipo` do usuário não restringe nada.
- **Impacto:** Qualquer pessoa com acesso à rede lê, altera ou apaga todo o banco.
- **Recomendação:** Proteger com token de admin em `src/middlewares/auth.py`, ou remover, conforme as decisões em "Endpoints perigosos" (PB-05).

### #6 [CRITICAL] God File (AP-06)
- **Arquivo:** `models.py:1-314`; `app.py:1-88`
- **Descrição:** `models.py` reúne o SQL de produtos, usuários, pedidos e relatórios com regras de estoque, total e desconto. `app.py` junta configuração (`7-9`), registro de rotas (`11-78`) e SQL direto (`51-55`, `69-75`).
- **Impacto:** Não há como testar uma regra isolada, e qualquer mudança afeta vários domínios.
- **Recomendação:** Dividir por entidade em `models/`, `repositories/`, `services/` e `controllers/`, com `src/app.py` como composition root (PB-06).

### #7 [CRITICAL] Debug ligado e servidor exposto (AP-07)
- **Arquivo:** `app.py:8, 88`
- **Descrição:** `DEBUG = True` e `app.run(host="0.0.0.0", debug=True)` estão fixos no código.
- **Impacto:** O debugger do Werkzeug fica acessível pela rede e pode levar à execução remota de código.
- **Recomendação:** `DEBUG=False` e `HOST=127.0.0.1` como defaults em `src/config/settings.py` (PB-02).

### #8 [CRITICAL] Pedido composto sem rollback e com estoque inconsistente (AP-13)
- **Arquivo:** `models.py:133-169`; `app.py:49-55`
- **Descrição:** `criar_pedido` insere o pedido, os itens e baixa o estoque sem `rollback` em caso de erro. A conexão é única, então a próxima requisição confirma as escritas pendentes. O estoque é verificado por item antes de qualquer baixa, e o `UPDATE` não confere o saldo. O `reset-db` também faz quatro `DELETE` sem rollback. Severidade elevada porque a falha grava dados financeiros incorretos.
- **Impacto:** Confirmado em execução: um pedido que respondeu 500 foi gravado pela requisição seguinte; um pedido com o mesmo produto repetido deixou o estoque em -8.
- **Recomendação:** Abrir a transação no service com o helper de `src/config/database.py` e fazer a baixa condicional (`estoque >= ?`) no repository (PB-10).

### #9 [CRITICAL] Quantidade do pedido sem validação (AP-20)
- **Arquivo:** `controllers.py:195-203`; `models.py:139-146, 163-166`
- **Descrição:** `quantidade` aceita valores negativos e zero, e `usuario_id` não é verificado. Severidade elevada por permitir fraude.
- **Impacto:** Confirmado em execução: `quantidade: -5`, para o usuário inexistente 999, criou um pedido de R$ -29.999,95 e aumentou o estoque de 10 para 15. O faturamento do relatório também é afetado.
- **Recomendação:** Schema com `quantidade >= 1` em `src/controllers/schemas.py`, reforçado no service, que também confere se o usuário existe (PB-14).

### #10 [HIGH] Regra de negócio fora da camada de serviços (AP-10)
- **Arquivo:** `controllers.py:43-54, 87-90, 208-210, 242-250, 266-274`; `models.py:139-169, 256-273`; `app.py:49-55, 66-75`
- **Descrição:** Categorias válidas, status e notificações ficam nos controllers. Total, estoque, desconto e ticket médio ficam junto do SQL. O health check e as rotas admin executam SQL no handler.
- **Impacto:** Nenhuma regra pode ser testada sem HTTP e banco.
- **Recomendação:** Mover para `src/services/` (produto, usuário, pedido, relatório, notificação e sistema) (PB-07).

### #11 [HIGH] Estado global mutável e conexão compartilhada (AP-11)
- **Arquivo:** `database.py:4, 7-12, 86`
- **Descrição:** Uma única conexão SQLite global, com `check_same_thread=False`, atende todas as requisições em paralelo.
- **Impacto:** O commit de uma requisição confirma escritas de outra. É o que permite o efeito descrito em #8.
- **Recomendação:** Conexão por request (`flask.g` + `teardown_appcontext`) em `src/config/database.py` (PB-09).

### #12 [HIGH] Acoplamento forte sem injeção de dependência (AP-12)
- **Arquivo:** `models.py:1`; `controllers.py:2-3`; `app.py:3-4`
- **Descrição:** Todos os módulos importam e chamam diretamente `get_db()` e as funções concretas de `models`.
- **Impacto:** Testar ou trocar o banco exige alterar os módulos.
- **Recomendação:** Injetar repositories nos services e services nos controllers, em `src/app.py` (PB-09).

### #13 [MEDIUM] Queries N+1 e consultas em loop (AP-15)
- **Arquivo:** `models.py:139-141, 154-155, 187-193, 219-225, 239-254`; `controllers.py:269-274`
- **Descrição:** A listagem faz uma consulta por pedido e outra por item. A criação de pedido busca cada produto duas vezes. O relatório e o health check usam várias consultas de contagem em sequência.
- **Impacto:** O número de consultas e a latência crescem com o volume de pedidos.
- **Recomendação:** `JOIN` único em `src/repositories/pedido_repository.py` e agregações em uma só consulta (PB-12).

### #14 [MEDIUM] Listagens sem paginação (AP-16)
- **Arquivo:** `models.py:7, 75, 174, 206, 289-299`
- **Descrição:** Produtos, busca, usuários e pedidos devolvem a tabela inteira.
- **Impacto:** Resposta e uso de memória sem limite.
- **Recomendação:** `page`/`limit` opcionais nos repositories. Sem os parâmetros, a resposta continua completa (PB-12).

### #15 [MEDIUM] Duplicação de código e de regras (AP-17)
- **Arquivo:** `models.py:12-21, 31-40, 304-313, 79-86, 95-102, 171-201, 203-233`; `controllers.py:28-50, 72-90`
- **Descrição:** Há três cópias da conversão de produto, duas da de usuário e duas listagens de pedidos que só diferem no filtro. A validação de produto já divergiu: o `PUT` não confere tamanho do nome nem categoria.
- **Impacto:** Confirmado em execução: `PUT /produtos/2` aceita nome vazio e categoria inexistente.
- **Recomendação:** Uma conversão por entidade e um único schema de produto para `POST` e `PUT` (PB-13).

### #16 [MEDIUM] Tratamento de erro genérico e não centralizado (AP-18)
- **Arquivo:** `controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292`; `app.py:77-78`
- **Descrição:** Os handlers repetem `except Exception` e devolvem `str(e)` ao cliente. Não há error handler global.
- **Impacto:** Mensagens internas do SQLite vazam (o que facilita o ataque de #1), e erros do cliente viram 500.
- **Recomendação:** Exceções de domínio em `src/utils/errors.py` e conversão única em `src/middlewares/error_handler.py` (PB-08).

### #17 [MEDIUM] Respostas inconsistentes e status incorretos (AP-19)
- **Arquivo:** `controllers.py:20, 29, 70, 103, 142, 174, 183, 206, 243, 245-252, 292`; `app.py:64, 78`
- **Descrição:** Alguns erros trazem `sucesso: false` e outros não. O health check usa `status`/`detalhes`. Atualizar o status de um pedido inexistente responde 200. Rotas inexistentes respondem HTML.
- **Impacto:** Clientes tratam cada rota de um jeito, e falhas passam por sucesso.
- **Recomendação:** Formato único `{"erro": ..., "sucesso": false}` e 404 para pedido inexistente (PB-08).

### #18 [MEDIUM] Validação de entrada frágil (AP-20)
- **Arquivo:** `controllers.py:26, 37-50, 118-121, 148-160, 169-171, 190, 239-240`; `app.py:61-62`
- **Descrição:** Faltam checagens de tipo, formato e corpo ausente. O cadastro aceita email inválido ou já existente.
- **Impacto:** Confirmado em execução: corpo ausente, JSON malformado e `preco_min=abc` respondem 500; o mesmo email foi cadastrado duas vezes.
- **Recomendação:** Schemas em `src/controllers/schemas.py` e unicidade de email no schema do banco e no service (PB-14).

### #19 [MEDIUM] Integridade referencial ausente (AP-22)
- **Arquivo:** `database.py:37-52`; `models.py:65-70`
- **Descrição:** `usuario_id`, `pedido_id` e `produto_id` não têm `FOREIGN KEY`, e o `PRAGMA foreign_keys` não é ativado.
- **Impacto:** Confirmado em execução: excluir um produto já vendido deixa o item do pedido como "Desconhecido".
- **Recomendação:** FKs em `src/config/database.py`, com `CASCADE` para itens do pedido e `RESTRICT` para produto e usuário (PB-16).

### #20 [MEDIUM] CORS permissivo (AP-23)
- **Arquivo:** `app.py:9`
- **Descrição:** `CORS(app)` libera qualquer origem. Também faltam cabeçalhos básicos de segurança.
- **Impacto:** Qualquer site pode chamar a API a partir do navegador de quem a acessa.
- **Recomendação:** Origens em `CORS_ORIGINS`, lidas por `src/config/settings.py`, e cabeçalho `X-Content-Type-Options` (PB-02).

### #21 [LOW] Email gravado em log (AP-03)
- **Arquivo:** `controllers.py:161, 179, 182`
- **Descrição:** Cadastro e tentativas de login imprimem o email completo.
- **Impacto:** Dado pessoal de baixo risco espalhado nos logs.
- **Recomendação:** Registrar o id do usuário no lugar do email (PB-03).

### #22 [LOW] `print` como logging (AP-25)
- **Arquivo:** `app.py:56, 83-86`; `controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250`
- **Descrição:** Logs, erros e notificações simuladas usam `print`.
- **Impacto:** Não há nível, formato nem forma de desligar.
- **Recomendação:** Módulo `logging`, configurado em `src/app.py` (PB-18).

### #23 [LOW] Magic numbers e magic strings (AP-26)
- **Arquivo:** `models.py:247-262`; `controllers.py:47-52, 242, 247, 249, 285`; `app.py:36`
- **Descrição:** Faixas e taxas de desconto, limites de nome, categorias, status e versão estão como literais.
- **Impacto:** O significado é obscuro, e cada mudança exige procurar os valores.
- **Recomendação:** Constantes nos models de cada entidade, nos services e em `settings` (PB-19).

### #24 [LOW] Nomenclatura ruim (AP-27)
- **Arquivo:** `controllers.py:14, 56, 64, 98, 136, 160`; `models.py:24, 54, 65, 89, 187, 191, 219, 223`
- **Descrição:** `id` encobre a função nativa do Python, e `cursor2`/`cursor3` não dizem o que percorrem.
- **Impacto:** Leitura mais difícil.
- **Recomendação:** Usar `produto_id`, `usuario_id` e afins só nos nomes internos, sem alterar o contrato (PB-20).

### #25 [LOW] Imports não usados e código morto (AP-28)
- **Arquivo:** `models.py:2, 63, 70, 283`; `database.py:2`
- **Descrição:** `sqlite3` e `os` são importados sem uso. Os `return True` nunca são lidos por quem chama.
- **Impacto:** Ruído que esconde as dependências reais.
- **Recomendação:** Remover na etapa de limpeza (PB-17).

### #26 [LOW] Construções não idiomáticas (AP-29)
- **Arquivo:** `controllers.py:200, 208, 248, 250`; `models.py:143, 145`
- **Descrição:** `not itens or len(itens) == 0` é redundante, e mensagens são montadas com `+ str(...)`.
- **Impacto:** Código mais longo e menos claro.
- **Recomendação:** Simplificar a condição e usar f-strings ou argumentos do logger (PB-20).

## APIs deprecated

Nenhuma API deprecated encontrada para as versões declaradas (Flask 3.1.1 e flask-cors 5.0.1; a versão do Python não é declarada, e a verificação foi feita no 3.14.4 local).

## Mudanças de contrato da API

| # | Endpoint | Antes | Depois | Achado |
|:-:|---|---|---|:-:|
| C1 | `GET /usuarios`, `GET /usuarios/<id>` | Resposta inclui `senha` | Campo `senha` removido | #3 |
| C2 | `GET /health` | Inclui `secret_key`, `debug` e `db_path` | Os três campos são removidos | #2, #3 |
| C3 | Todas as rotas de E1 a E8 | Abertas | Exigem `Authorization: Bearer <ADMIN_TOKEN>`; 401 sem o token ou se `ADMIN_TOKEN` não estiver definido | #5 |
| C4 | Todas as rotas com corpo | Corpo ausente ou JSON malformado → 500 | 400 | #16, #18 |
| C5 | `POST /produtos`, `PUT /produtos/<id>` | Tipo inválido → 500 ou aceito | 400 | #18 |
| C6 | `PUT /produtos/<id>` | Aceita nome e categoria inválidos | 400, com as mesmas regras do `POST` | #15 |
| C7 | `GET /produtos/busca` | `preco_min`/`preco_max` não numérico → 500 | 400 | #18 |
| C8 | `POST /usuarios` | Aceita email inválido, email repetido e senha acima de 72 bytes | 400 para email inválido ou senha longa; 409 para email repetido | #4, #18 |
| C9 | `POST /pedidos` | Aceita quantidade ≤ 0 e usuário inexistente | 400 | #9 |
| C10 | `POST /pedidos` | Produto repetido pode passar do estoque | 400 (estoque insuficiente) | #8 |
| C11 | `PUT /pedidos/<id>/status` | Pedido inexistente → 200 | 404 | #17 |
| C12 | `DELETE /produtos/<id>` | Produto já vendido → 200, com itens órfãos | 409 | #19 |
| C13 | Todas | Erros com formatos variados, `str(e)` ou HTML | `{"erro": "...", "sucesso": false}`, com `detalhes` por campo nas validações; mensagem genérica no 500 | #16, #17 |
| C14 | Listagens | Sem paginação | `page`/`limit` opcionais; sem eles, a resposta não muda | #14 |
| C15 | Todas | Servidor em `0.0.0.0` e CORS para qualquer origem | `127.0.0.1` e origens locais por padrão, configuráveis por ambiente | #7, #20 |

## Endpoints perigosos

| # | Endpoint | Risco | Opções |
|:-:|---|---|---|
| E1 | `POST /admin/query` | Executa qualquer SQL enviado: lê senhas, altera e apaga tabelas | (a) manter e proteger com token de admin · (b) remover |
| E2 | `POST /admin/reset-db` | Apaga todos os dados com uma chamada | (a) manter e proteger com token de admin · (b) remover |
| E3 | `GET /relatorios/vendas` | Expõe o faturamento da loja | (a) manter e proteger com token de admin · (b) remover |
| E4 | `GET /usuarios` | Lista nome e email de todos os usuários | (a) manter e proteger com token de admin · (b) remover |
| E5 | `GET /pedidos` | Lista as compras de todos os usuários | (a) manter e proteger com token de admin · (b) remover |
| E6 | `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>` | Qualquer pessoa altera preços e estoque ou apaga o catálogo | (a) manter e proteger com token de admin · (b) remover |
| E7 | `PUT /pedidos/<id>/status` | Qualquer pessoa aprova ou cancela pedidos | (a) manter e proteger com token de admin · (b) remover |
| E8 | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>` | Expõem dados pessoais e compras de qualquer usuário, trocando o id | (a) manter e proteger com token de admin · (b) remover |

Em E3 a E8, também é possível manter a rota aberta. Nesse caso, ela fica registrada como pendência aceita. Em E8, o token de admin impede que o cliente consulte os próprios dados, porque o login atual não emite token.

`POST /pedidos` também aceita qualquer `usuario_id` sem identificar quem chama. Como o projeto não tem login com token, essa limitação permanece após a Fase 3.

## Escopo do JWT

Não se aplica: o projeto não tem login com token.

## Dependências novas

| Pacote | Versão | Motivo | Achado |
|---|---|---|:-:|
| `bcrypt` | `5.1.0` | Hash de senha | #4 |
| `marshmallow` | `4.4.0` | Schemas de validação de entrada | #9, #18 |
| `python-dotenv` | `1.2.4` | Carregar `.env` em desenvolvimento | #2, #7 |

## Plano da Fase 3

**Estrutura proposta:**

```
code-smells-project/
├── app.py                          # entry point fino
├── .env.example                    # variáveis de ambiente documentadas
├── requirements.txt
└── src/
    ├── app.py                      # composition root (create_app)
    ├── config/
    │   ├── settings.py             # variáveis de ambiente e defaults
    │   ├── database.py             # conexão por request, schema com FKs, transação
    │   └── seed.py                 # produtos e usuários iniciais (senhas com hash)
    ├── models/
    │   ├── produto_model.py        # entidade, categorias e limites
    │   ├── usuario_model.py        # entidade e tipos
    │   └── pedido_model.py         # pedido, item e status
    ├── repositories/
    │   ├── produto_repository.py
    │   ├── usuario_repository.py
    │   ├── pedido_repository.py    # JOIN sem N+1 e agregação de vendas
    │   └── sistema_repository.py   # contagens e reset
    ├── services/
    │   ├── produto_service.py
    │   ├── usuario_service.py      # cadastro, login e bcrypt
    │   ├── pedido_service.py       # total, estoque e transação
    │   ├── relatorio_service.py    # desconto e ticket médio
    │   ├── notificacao_service.py  # email/SMS/push simulados
    │   └── sistema_service.py      # health e administração
    ├── controllers/
    │   ├── schemas.py              # validação de entrada
    │   ├── produto_controller.py
    │   ├── usuario_controller.py
    │   ├── pedido_controller.py
    │   ├── relatorio_controller.py
    │   └── sistema_controller.py
    ├── views/
    │   ├── routes.py               # todas as rotas
    │   └── serializers.py          # campos públicos
    ├── middlewares/
    │   ├── auth.py                 # token de admin
    │   └── error_handler.py        # exceções → resposta HTTP
    └── utils/
        └── errors.py               # exceções de domínio
```

**Etapas** (na ordem de `mvc-guidelines.md`, cada uma seguida de verificação de boot):

1. Config — corrige #2, #7 e prepara #20
2. Banco — corrige #11, #19 e prepara #4 e #8
3. Models — corrige #23
4. Repositories — corrige #1, #13, #14
5. Services — corrige #4, #8, #10
6. Controllers — corrige #9, #15, #18
7. Views — corrige #3
8. Middlewares — corrige #5, #16, #17
9. Composition root e entry point — corrige #6, #12, #20
10. Limpeza — corrige #21, #22, #24, #25, #26

**Arquivos removidos ao final:** `controllers.py`, `models.py`, `database.py` (o `app.py` da raiz vira o entry point fino)
**Comando de execução mantido:** `python app.py`
**Banco de dados:** `loja.db` será apagado e recriado pelo seed.

```
================================
Total: 26 achados
================================
```

## Decisões do usuário

- **Endpoints perigosos:** E1 a E8 → (a) manter e proteger com token de admin. Em E1 (`POST /admin/query`), a execução de SQL livre por quem tem o token é um risco aceito.
- **Escopo do JWT:** não se aplica
- **Prosseguir com a Fase 3:** sim (2026-12-12)
- **Ajuste posterior à Fase 3 (2026-12-12):** as senhas dos usuários do seed saíram do código. Elas vêm de `SEED_USER_PASSWORD` quando o banco é criado; sem a variável, a senha é aleatória. O login com as senhas originais do seed deixa de funcionar.
