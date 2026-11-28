# Criação de Skills — Refatoração Arquitetural Automatizada

Este repositório contém a entrega do desafio de criação da skill **`refactor-arch`**: uma skill agnóstica de tecnologia que analisa, audita e refatora projetos legados para o padrão MVC.

> O enunciado original foi preservado em [`docs/enunciado.md`](docs/enunciado.md).

## Índice

- [A) Análise Manual](#a-análise-manual)
- [B) Construção da Skill](#b-construção-da-skill)
- [C) Resultados](#c-resultados)
- [D) Como Executar](#d-como-executar)
- [Histórico de Pull Requests](#histórico-de-pull-requests)

---

## A) Análise Manual

Antes de escrever a skill, li os três projetos e cataloguei os problemas que ela precisa detectar. A numeração de linhas abaixo refere-se ao código **original** (anterior à refatoração), para que sirva como referência da Fase 2 da skill.

A escala de severidade segue o enunciado:

- **CRITICAL** — falha de segurança, exposição de dados ou violação total da separação de responsabilidades.
- **HIGH** — violação forte de MVC/SOLID que dificulta manutenção e testes.
- **MEDIUM** — duplicação, validação ausente ou problema moderado de performance.
- **LOW** — legibilidade, nomenclatura e números mágicos.

### Projeto 1 — `code-smells-project/` (Python + Flask, e-commerce)

Stack detectada: Python, Flask 3.x, `flask-cors`, SQLite (`loja.db`). Domínio: produtos, usuários, pedidos e relatório de vendas. Arquitetura original: monolito em 4 arquivos.

| # | Severidade | Local (arquivo:linha) | Problema | Por que é relevante |
|---|------------|-----------------------|----------|---------------------|
| 1.1 | **CRITICAL** | `models.py:28`, `models.py:48-50`, `models.py:57-61`, `models.py:109-111`, `models.py:126-129`, `models.py:279-281`, `models.py:289-299` | SQL montado por concatenação de strings (`"..." + str(id)`, `LIKE '%" + termo + "%'`). | Qualquer parâmetro de request pode injetar SQL e destruir/ler o banco inteiro. É o achado de maior impacto do projeto. |
| 1.2 | **CRITICAL** | `app.py:7-8`, `controllers.py:289` | `SECRET_KEY` e `DEBUG=True` hardcoded; a chave ainda é devolvida em `/health`. | Vaza segredo de sessão em produção e habilita o debugger remoto. Exige configuração por ambiente e remoção do vazamento. |
| 1.3 | **CRITICAL** | `app.py:47-57`, `app.py:59-78` | `/admin/reset-db` e `/admin/query` sem autenticação; o segundo executa SQL arbitrária enviada pelo cliente. | Qualquer anônimo pode apagar o banco ou executar consultas livres — negação de serviço e exfiltração. |
| 1.4 | **HIGH** | `models.py:1-314`, `controllers.py:1-292` | "God module": quatro domínios, queries, regras de negócio, validação e notificações misturados; controllers também fazem validação e persistência. | Impossível testar um domínio isoladamente; uma alteração em pedidos afeta produtos. É o anti-pattern que justifica a refatoração MVC. |
| 1.5 | **MEDIUM** | `models.py:187-199`, `models.py:219-231` | Queries N+1: para cada pedido, consulta itens e depois consulta o nome de cada produto. | Com 1.000 pedidos há milhares de idas ao banco; a latência cresce linearmente. |
| 1.6 | **MEDIUM** | `database.py:76-79`, `models.py:105-120` | Senhas armazenadas e comparadas em texto puro. | Um vazamento do SQLite expõe todas as credenciais dos usuários. |
| 1.7 | **MEDIUM** | `controllers.py:30-54` vs `controllers.py:74-91`; `models.py:12-21` vs `models.py:304-313` | Validação e mapeamento de produto duplicados em criação/edição e listagem/busca. | Correções de regra de negócio precisam ser feitas em dois lugares; gera divergência de comportamento. |
| 1.8 | **LOW** | `controllers.py:52`, `controllers.py:242`, `models.py:256-262` | Listas de categorias/status e limiares de desconto espalhados como literais ("magic numbers"). | Regras de negócio mudam e ninguém sabe onde alterar; fácil esquecer uma ocorrência. |
| 1.9 | **LOW** | `controllers.py:8`, `controllers.py:57`, `controllers.py:208-210`, `app.py:56` | `print()` usado como log, inclusive dados de negócio e resets. | Sem nível, timestamp ou destino configurável; impossível auditar em produção. |

**Prioridade para a skill:** achados 1.1–1.4 devem ser CRITICAL/HIGH; 1.5–1.7 MEDIUM; 1.8–1.9 LOW.

### Projeto 2 — `ecommerce-api-legacy/` (Node.js + Express, LMS/checkout)

Stack detectada: Node.js, Express 4, `sqlite3` em memória. Domínio: cursos, usuários, matrículas, pagamentos e relatório financeiro. Arquitetura original: `AppManager` único com rotas, DB e regras de negócio.

| # | Severidade | Local (arquivo:linha) | Problema | Por que é relevante |
|---|------------|-----------------------|----------|---------------------|
| 2.1 | **CRITICAL** | `src/utils.js:2-6` | Credenciais hardcoded (`dbPass`, `paymentGatewayKey`, `smtpUser`). | Chave de gateway de pagamento em código-fonte permite fraude e é vazada em qualquer fork do repositório. |
| 2.2 | **CRITICAL** | `src/AppManager.js:45` | Número completo do cartão impresso no log. | Dado de pagamento sensível em log é violação de compliance (PCI) e facilita roubo de cartão. |
| 2.3 | **HIGH** | `src/AppManager.js:4-141` | God Class: construção de DB, seed, três rotas, pagamento, matrícula, auditoria e cache na mesma classe, com pirâmide de callbacks. | Nenhuma responsabilidade é isolada; fluxo de checkout impossível de testar sem subir a aplicação. |
| 2.4 | **HIGH** | `src/utils.js:17-23`, `src/AppManager.js:68` | Criptografia artesanal (base64 repetido) e senha padrão `"123456"`. | Hash reversível e previsível; credenciais podem ser recuperadas trivialmente. |
| 2.5 | **HIGH** | `src/AppManager.js:80-129`, `src/AppManager.js:131-137` | Relatório financeiro e exclusão de usuário sem autenticação/autorização. | Qualquer chamador lê receita e dados de alunos ou apaga usuários. |
| 2.6 | **MEDIUM** | `src/AppManager.js:89-126` | N+1: para cada curso, busca matrículas; para cada matrícula, busca usuário e pagamento. | Relatório com poucos cursos já gera centenas de queries assíncronas. |
| 2.7 | **MEDIUM** | `src/AppManager.js:131-136` | `DELETE` remove usuário, mas deixa matrículas e pagamentos órfãos. | Inconsistência referencial e dados contaminados no relatório. |
| 2.8 | **MEDIUM** | `src/AppManager.js:29-35` | Validação incompleta: `pwd` e `card` não são validados; `c_id` aceita qualquer valor. | Requests malformados chegam ao banco/gateway e geram 500 em vez de 400. |
| 2.9 | **LOW** | `src/AppManager.js:29-33` | Variáveis crípticas (`u`, `e`, `p`, `cid`, `cc`). | Dificulta leitura do fluxo de checkout e revisão de segurança. |
| 2.10 | **LOW** | `src/utils.js:9-10`, `src/AppManager.js:46` | Estado global mutável (`globalCache`, `totalRevenue`) e literais de status (`"PAID"`, `"DENIED"`). | Estado compartilhado entre requests cria acoplamento oculto; status repetido dificulta manutenção. |

**Prioridade para a skill:** achados 2.1–2.5 devem ser CRITICAL/HIGH; 2.6–2.8 MEDIUM; 2.9–2.10 LOW.

### Projeto 3 — `task-manager-api/` (Python + Flask, Task Manager com camadas parciais)

Stack detectada: Python, Flask, Flask-SQLAlchemy, SQLite (`tasks.db`). Domínio: tarefas, usuários, categorias e relatórios. Arquitetura original: `models/`, `routes/`, `services/` e `utils/`, mas as rotas concentram quase toda a lógica.

| # | Severidade | Local (arquivo:linha) | Problema | Por que é relevante |
|---|------------|-----------------------|----------|---------------------|
| 3.1 | **CRITICAL** | `models/user.py:29-32`, `models/user.py:21`, `routes/user_routes.py:209` | Senha com MD5 e devolvida em `to_dict()` (inclusive no login). | Hash MD5 é quebrado e a API expõe o hash a qualquer cliente autenticado. |
| 3.2 | **HIGH** | `app.py:13`, `app.py:34`, `services/notification_service.py:9-10` | `SECRET_KEY`, credenciais SMTP e `debug=True` hardcoded. | Vaza segredos e habilita debugger; precisa virar configuração por ambiente. |
| 3.3 | **HIGH** | `routes/task_routes.py:12-299`, `routes/user_routes.py:10-211`, `routes/report_routes.py:12-223` | Rotas com validação, persistência, serialização, cálculo e efeitos colaterais; controllers e services de domínio não existem. | A "separação de camadas" é só de diretórios: regras não são reutilizáveis nem testáveis. |
| 3.4 | **MEDIUM** | `routes/task_routes.py:16-59`, `routes/report_routes.py:53-68`, `routes/report_routes.py:157-165`, `routes/user_routes.py:22` | N+1: `User.query.get`/`Category.query.get` por tarefa, query por usuário no relatório e contagem por categoria. | Relatórios ficam lentos conforme o número de tarefas/usuários cresce. |
| 3.5 | **MEDIUM** | `routes/task_routes.py:67,117,158,188,227`, `routes/user_routes.py:29,94,136,155`, `routes/report_routes.py:105,192,213` | API legada `Model.query.get()`, preterida no SQLAlchemy 2.0 / Flask-SQLAlchemy 3.x. | Código deixa de funcionar na próxima atualização; a skill deve detectar APIs deprecated e sugerir `db.session.get()`. |
| 3.6 | **MEDIUM** | `routes/task_routes.py:62,137,204,236`, `routes/user_routes.py:130,149`, `routes/report_routes.py:186,221`, `utils/helpers.py:46-50` | `except:` sem tipo engole erros e devolve mensagens genéricas. | Esconde bugs e impossibilita diagnóstico; precisa de error handler centralizado. |
| 3.7 | **MEDIUM** | `routes/user_routes.py:64-65`, `routes/user_routes.py:210` | Senha mínima de 4 caracteres e token JWT falso (`"fake-jwt-token-" + id`). | Política de senha fraca e token forjável por qualquer cliente. |
| 3.8 | **LOW** | `utils/helpers.py:110-116`, `routes/task_routes.py:96-100,113-114`, `routes/user_routes.py:71` | Constantes duplicadas em vez de usar as já definidas em `helpers.py`. | Valores divergentes entre validação e documentação; manutenção propensa a erro. |
| 3.9 | **LOW** | `routes/task_routes.py:30-39,71-80`, `routes/user_routes.py:171-180`, `models/task.py:50-60` | Lógica de "overdue" copiada em quatro lugares. | Uma mudança na regra de atraso exige quatro edições. |
| 3.10 | **LOW** | `app.py:7`, `routes/task_routes.py:7`, `utils/helpers.py:4-7` | Imports não utilizados (`os`, `sys`, `json`, `math`, `hashlib`). | Ruído visual e sugestão de responsabilidades que não existem. |

**Prioridade para a skill:** achados 3.1–3.3 devem ser CRITICAL/HIGH; 3.4–3.7 MEDIUM; 3.8–3.10 LOW. O projeto 3 prova que a skill precisa detectar problemas mesmo quando já há pastas de camadas.

### Padrões que a skill precisa generalizar

A análise manual mostrou que os mesmos anti-patterns aparecem com sintaxes diferentes. Por isso a skill não pode depender de nomes de arquivos fixos:

| Padrão | Python/Flask | Node/Express |
|--------|--------------|--------------|
| Injeção de SQL | concatenação em `models.py` | interpolação em SQL (quando presente) |
| Segredos hardcoded | `app.config["SECRET_KEY"]` | objeto `config` em `utils.js` |
| God class | `models.py` / `controllers.py` | `AppManager.js` |
| N+1 | `cursor2`/`cursor3` em loop | `db.all` dentro de `forEach` |
| API deprecated | `Model.query.get()`, `datetime.utcnow()` | `bodyParser`, `new Buffer()` |
| Estado global | `db_connection` em `database.py` | `globalCache` em `utils.js` |
| Log com `print` | `print(...)` | `console.log(...)` |

---

## B) Construção da Skill

_A preencher na Fase 2 (branch `phase/02-skill`)._

---

## C) Resultados

_A preencher na Fase 3 (branches `phase/03-projeto-1` a `phase/05-projeto-3`)._

---

## D) Como Executar

_A preencher na Fase 3._

---

## Histórico de Pull Requests

| PR | Branch | Conteúdo |
|----|--------|----------|
| 1 | `phase/01-analise-manual` | Análise manual dos 3 projetos (seção A). |
| 2 | `phase/02-skill` | Criação da skill e dos arquivos de referência (seção B). |
| 3 | `phase/03-projeto-1` | Execução da skill no projeto 1 + relatório + refatoração. |
| 4 | `phase/04-projeto-2` | Execução da skill no projeto 2 + relatório + refatoração. |
| 5 | `phase/05-projeto-3` | Execução da skill no projeto 3 + relatório + documentação final. |
