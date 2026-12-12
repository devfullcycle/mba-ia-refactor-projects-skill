# Análise Manual — code-smells-project

**Stack:** Python 3 + Flask 3.1.1 (flask-cors) · SQLite (`sqlite3` puro, sem ORM)
**Domínio:** API de E-commerce (produtos, usuários, pedidos, relatório de vendas)
**Arquitetura atual:** monolito em 4 arquivos (`app.py`, `controllers.py`, `models.py`, `database.py`), sem camada de serviço, sem config e sem tratamento de erro centralizado.

Escala de severidade: a definida em [Definição de Severidades](../../README.md#definição-de-severidades) (CRITICAL, HIGH, MEDIUM, LOW). Critério de desempate: quando um problema se encaixa em mais de uma severidade, vale a mais alta (pior cenário).

## Resumo

| CRITICAL | HIGH | MEDIUM | LOW | Total |
|:-:|:-:|:-:|:-:|:-:|
| 6 | 1 | 3 | 2 | **12** |

## Problemas

| # | Severidade | Problema | Arquivo:linha | Justificativa |
|:-:|:-:|---|---|---|
| 1 | CRITICAL | SQL Injection por concatenação de strings | `models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 158-166, 174, 188, 192, 220, 224, 279-281, 289-297` | Praticamente todas as queries montam SQL concatenando valores. Em `login_usuario` (109-111), `email = "' OR 1=1 --"` contorna a autenticação; em `buscar_produtos` (291-293) o parâmetro `q` vem direto da query string. A correção é usar queries parametrizadas (`?`). |
| 2 | CRITICAL | Endpoints administrativos sem autenticação: SQL arbitrário e reset do banco | `app.py:47-57`, `app.py:59-78` | `POST /admin/query` executa qualquer SQL vindo do body (`DROP TABLE`, leitura de senhas...). `POST /admin/reset-db` apaga todas as tabelas. Nenhum dos dois exige autenticação ou autorização. É um RCE de banco exposto por design. |
| 3 | CRITICAL | Segredos hardcoded e expostos pela API | `app.py:7`, `controllers.py:286-289` | O `SECRET_KEY` está fixo no código e é **devolvido** no JSON de `GET /health`, junto com `debug`, `db_path` e `ambiente`. Qualquer cliente obtém a chave usada para assinar sessões. Deve vir de variável de ambiente e nunca aparecer em resposta. |
| 4 | CRITICAL | Senhas armazenadas em texto puro e devolvidas pela API | `database.py:76-78`, `models.py:83, 99, 109-111, 126-129` | As senhas são gravadas sem hash, e a comparação do login é feita em SQL. `GET /usuarios` e `GET /usuarios/<id>` retornam o campo `senha` de todos os usuários, inclusive do admin. Vazamento direto de credenciais. |
| 5 | CRITICAL | Modo debug ligado e servidor exposto em `0.0.0.0` | `app.py:8`, `app.py:88` | `debug=True` ativa o debugger interativo do Werkzeug, que permite executar código Python e mostra stack traces com código-fonte e variáveis. Com `host="0.0.0.0"`, isso fica exposto na rede. No pior cenário é execução remota de código e vazamento de dados, por isso CRITICAL. Deve ser controlado por config/env. |
| 6 | CRITICAL | God Class `models.py`: SQL dos 4 domínios misturado com regras de negócio | `models.py:1-314` (regras em `models.py:133-169, 256-262`); `controllers.py:52-54, 208-210, 242-250` | Um único arquivo concentra o acesso a dados de produtos, usuários, pedidos e relatórios **e** as regras de negócio: validação de estoque, cálculo do total do pedido e faixas de desconto. Os controllers, por sua vez, têm validação de domínio e "notificações" (email/SMS/push simulados). Não existe camada de serviço, e não dá para testar uma regra sem banco e HTTP. O roteamento está em `app.py`, mas o próprio exemplo do desafio classifica este arquivo como God Class CRITICAL. |
| 7 | HIGH | Conexão de banco global, mutável e compartilhada entre threads | `database.py:4-11` | Uma única `sqlite3.Connection` global com `check_same_thread=False` atende todas as requisições. Não há escopo por request nem teardown, e um `commit()` de uma requisição pode confirmar escritas parciais de outra (ex.: `criar_pedido` sem rollback). Também impede injetar um banco de teste. |
| 8 | MEDIUM | Queries N+1 na listagem de pedidos | `models.py:171-201`, `models.py:203-233` | Para cada pedido é feita uma query de itens e, para cada item, outra query do produto. Com P pedidos e I itens: 1 + P + P·I queries. Deveria ser um `JOIN` único. |
| 9 | MEDIUM | Duplicação de código (validação, serialização e listagem de pedidos) | `controllers.py:28-50` vs `72-90`; `models.py:12-20, 31-40, 304-313`; `models.py:171-201` vs `203-233` | A validação de produto está copiada entre criar e atualizar, e a cópia já divergiu (atualizar não valida categoria nem tamanho do nome). O mapeamento linha→dict de produto aparece 3 vezes e as duas funções de pedidos são quase idênticas. |
| 10 | MEDIUM | Tratamento de erro não centralizado e validação de entrada ausente | `controllers.py:10-12` (padrão repetido em todos os handlers), `controllers.py:169-170, 196, 239-240` | Todo handler tem `try/except Exception` devolvendo `str(e)` ao cliente, o que vaza detalhes internos. Faltam validações: `login` e `atualizar_status_pedido` quebram com body vazio (`None.get` → 500); `criar_pedido` não valida `quantidade`, e uma quantidade negativa **aumenta** o estoque e gera total negativo; `criar_usuario` não valida o formato do email. |
| 11 | LOW | `print` no lugar de logging | `controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250`; `app.py:56, 83-86` | Sem nível, sem formatação e sem como desligar. O controller também registra o email de quem tenta login. Deve usar o módulo `logging`. |
| 12 | LOW | Magic numbers/strings e imports não usados | `models.py:257-262`; `controllers.py:52, 242`; `controllers.py:285`; `models.py:2`; `database.py:2` | As faixas de desconto (10000/5000/1000 → 10%/5%/2%), a lista de categorias, a lista de status e a versão `"1.0.0"` estão literais no meio do código. `import sqlite3` em `models.py` e `import os` em `database.py` não são usados. |

## Observações para a skill

- Sinais de detecção: SQL montado com `+`/f-string dentro de `execute(...)`; literais em `SECRET_KEY`/`password`; `debug=True`; rota `/admin` sem decorator de auth; query dentro de `for` sobre o resultado de outra query; `except Exception` com `str(e)` na resposta.
- Nenhuma API deprecated relevante encontrada neste projeto (Flask 3.1 e `sqlite3` padrão).
