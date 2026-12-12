# Catálogo de Anti-patterns — Fase 2

Este catálogo lista os anti-patterns que a auditoria deve procurar, com **sinais de detecção**, **severidade** e o padrão do playbook (`refactoring-playbook.md`) que corrige cada um. Os sinais são pontos de partida para busca (`grep -nE`). **Todo achado precisa ser confirmado lendo o trecho do código**, porque um sinal pode ser falso positivo.

## 1. Escala de severidade

Baseada em problemas de MVC e SOLID:

| Severidade | Quando usar |
|---|---|
| **CRITICAL** | Falhas graves de arquitetura ou segurança que impedem o funcionamento correto, expõem dados sensíveis (ex.: credenciais hardcoded, SQL Injection) ou violam completamente a separação de responsabilidades (ex.: God Class com banco, lógica complexa e roteamento no mesmo arquivo). |
| **HIGH** | Fortes violações do padrão MVC ou de princípios SOLID que dificultam muito a manutenção e os testes (ex.: lógica de negócio pesada presa nos controllers/rotas, forte acoplamento sem injeção de dependência, estado global mutável na aplicação). |
| **MEDIUM** | Problemas de padronização, duplicação de código ou gargalos de performance moderados (ex.: queries N+1, uso inadequado de middlewares, validações ausentes nas rotas). |
| **LOW** | Legibilidade, nomenclatura ruim, magic numbers soltos no código. |

**Regra de desempate:** se um achado se encaixa em mais de uma severidade, use a **mais alta** (pior cenário). Cada entrada abaixo traz a severidade padrão e, quando existir, a regra para subir de nível.

## 2. Como aplicar o catálogo

1. Para cada arquivo-fonte, rode os sinais de detecção de **todas** as entradas.
2. Leia o trecho encontrado e confirme se é mesmo o anti-pattern (veja "Falsos positivos" em cada entrada).
3. **Agrupamento:** gere **um achado por anti-pattern**, listando todas as ocorrências (`arquivo:linha`). Separe em achados diferentes só quando as ocorrências tiverem severidades diferentes (ex.: senha exposta em resposta = CRITICAL, email exposto em log = LOW).
4. Registre as linhas exatas. Use intervalos (`10-25`) para blocos e listas (`12, 40, 88`) para pontos isolados.
5. Não invente achados para atingir uma quantidade mínima. Se o projeto estiver limpo em uma categoria, ela simplesmente não aparece.
6. Indique no achado o ID do catálogo (ex.: `AP-01`) e o padrão do playbook que corrige (ex.: `PB-01`).

## 3. Índice

| ID | Anti-pattern | Severidade padrão | Correção |
|---|---|:-:|---|
| AP-01 | SQL Injection (SQL montado com concatenação/interpolação) | CRITICAL | PB-01 |
| AP-02 | Segredos e credenciais hardcoded | CRITICAL | PB-02 |
| AP-03 | Dados sensíveis expostos em resposta ou log | CRITICAL | PB-03 |
| AP-04 | Armazenamento inseguro de senha | CRITICAL | PB-04 |
| AP-05 | Endpoints sem autenticação/autorização e auth falsa | CRITICAL | PB-05 |
| AP-06 | God Class / God File | CRITICAL | PB-06 |
| AP-07 | Debug ligado / servidor exposto sem config de ambiente | CRITICAL | PB-02 |
| AP-08 | Exceção não tratada que derruba o processo | CRITICAL | PB-08 |
| AP-09 | Execução dinâmica de código/comando e desserialização insegura | CRITICAL | PB-21 |
| AP-10 | Regra de negócio fora da camada de serviços (fat route/controller/model) e camadas fantasmas | HIGH | PB-07 |
| AP-11 | Estado global mutável e conexão compartilhada | HIGH | PB-09 |
| AP-12 | Acoplamento forte sem injeção de dependência | HIGH | PB-09 |
| AP-13 | Operação composta sem transação | HIGH | PB-10 |
| AP-14 | Callback hell / aninhamento profundo | HIGH | PB-11 |
| AP-15 | Queries N+1 e consultas em loop | MEDIUM | PB-12 |
| AP-16 | Listagens sem paginação / consultas sem limite | MEDIUM | PB-12 |
| AP-17 | Duplicação de código e de regras | MEDIUM | PB-13 |
| AP-18 | Tratamento de erro genérico e não centralizado | MEDIUM | PB-08 |
| AP-19 | Respostas inconsistentes e status HTTP incorretos | MEDIUM | PB-08 |
| AP-20 | Validação de entrada ausente ou frágil | MEDIUM | PB-14 |
| AP-21 | Uso de APIs deprecated | MEDIUM | PB-15 |
| AP-22 | Integridade referencial ausente | MEDIUM | PB-16 |
| AP-23 | CORS permissivo e cabeçalhos de segurança ausentes | MEDIUM | PB-02 |
| AP-24 | Dependências sem uso, ausentes ou sem versão | MEDIUM | PB-17 |
| AP-25 | `print`/`console.log` como logging | LOW | PB-18 |
| AP-26 | Magic numbers e magic strings | LOW | PB-19 |
| AP-27 | Nomenclatura ruim | LOW | PB-20 |
| AP-28 | Imports não usados e código morto | LOW | PB-17 |
| AP-29 | Construções não idiomáticas e condicionais verbosas | LOW | PB-20 |

---

## 4. CRITICAL

### AP-01 — SQL Injection
- **Severidade:** CRITICAL
- **Descrição:** valores vindos da requisição (ou de qualquer variável) entram na string SQL por concatenação, f-string, `%`, `.format()` ou template string, em vez de parâmetros.
- **Sinais de detecção:**
  - Python: `execute\(\s*f["']`, `execute\([^)]*["']\s*\+`, `execute\([^)]*%\s*\(`, `\.format\(` perto de `SELECT|INSERT|UPDATE|DELETE`
  - JS/TS: `` (query|run|all|get|exec)\(\s*` `` com `${`, `(query|run|all|get)\([^)]*["']\s*\+`
  - Java: `createStatement\(`, `"SELECT .*" \+`; PHP: `mysqli_query\(.*\$`, `"SELECT .* \$`; Go: `fmt.Sprintf\("SELECT`; C#: `new SqlCommand\(\$"` ou com `+`
- **Exemplo:**
  ```python
  cursor.execute("SELECT * FROM users WHERE email = '" + email + "'")
  ```
- **Falsos positivos:** interpolação só de constantes do código (ex.: nome de tabela fixo), sem nenhum valor externo. Ainda assim, registre como LOW (AP-29) se a constante puder ser parâmetro.
- **Impacto:** bypass de login (`' OR 1=1 --`), leitura e destruição de dados.
- **Correção:** PB-01.

### AP-02 — Segredos e credenciais hardcoded
- **Severidade:** CRITICAL
- **Descrição:** chaves, senhas, tokens, connection strings com senha ou chaves de API escritos como literal no código versionado.
- **Sinais de detecção:** `(SECRET|secret|PASSWORD|password|passwd|pwd|PASS|pass|TOKEN|token|API_KEY|api_key|apiKey|private_key)\w*\s*[:=]\s*["'][^"']{3,}["']`; prefixos `sk_live_`, `pk_live_`, `AKIA`, `ghp_`, `xox[bp]-`; URIs `://[^:]+:[^@]+@`; `app.config\[['"]SECRET_KEY['"]\]\s*=\s*['"]`
- **Exemplo:**
  ```js
  const config = { dbPass: "senha-fixa-no-codigo", apiKey: "chave-fixa-no-codigo" };
  ```
- **Falsos positivos:** valores lidos de `os.environ`/`process.env` com default **vazio** ou claramente de exemplo em `.env.example`; senhas de seed de desenvolvimento **que serão hasheadas** (registre mesmo assim como parte de AP-04 se forem fracas).
- **Impacto:** quem tem acesso ao repositório tem acesso à produção. Segredos ficam para sempre no histórico do git.
- **Correção:** PB-02.

### AP-03 — Dados sensíveis expostos em resposta ou log
- **Severidade:** CRITICAL. Rebaixe para LOW apenas quando o dado exposto for de baixo risco (ex.: email em log de tentativa de login).
- **Descrição:** a API devolve senha, hash de senha, segredo, configuração interna ou dados de pagamento; ou o log grava esses dados.
- **Sinais de detecção:**
  - Serialização: `to_dict`, `toJSON`, `serialize`, `SELECT \*` devolvidos direto, contendo `password|senha|hash|secret|token|card|cc|cvv`
  - Respostas: `jsonify\(.*(secret|password|senha|debug|db_path)`, endpoints `/health`, `/status`, `/debug`, `/config` que devolvem configuração
  - Logs: `(print|console\.log|logger\.\w+|log\.\w+)\(.*(password|senha|pwd|card|cc|cvv|token|secret|key)`
- **Exemplo:**
  ```python
  def to_dict(self):
      return {"id": self.id, "email": self.email, "password": self.password}
  ```
- **Impacto:** vazamento de credenciais e de dados de cartão (violação PCI-DSS/LGPD) para qualquer cliente ou agregador de logs.
- **Correção:** PB-03.

### AP-04 — Armazenamento inseguro de senha
- **Severidade:** CRITICAL
- **Descrição:** senha gravada em texto puro, com hash rápido sem salt (MD5, SHA-1, SHA-256 puro), com "hash" caseiro, ou com senha padrão quando o campo não é enviado.
- **Sinais de detecção:** `hashlib\.(md5|sha1|sha256)\(.*(pass|senha|pwd)`, `crypto\.createHash\(['"](md5|sha1|sha256)`, `MessageDigest.getInstance\("MD5"`, `md5\(\$`; funções próprias de "crypto" (`base64`, laços que repetem caracteres); `INSERT INTO users.*senha` com valor sem hash; defaults `\|\|\s*["']123`, `get\(['"](pwd|password|senha)['"],\s*['"]`
- **Exemplo:**
  ```python
  self.password = hashlib.md5(pwd.encode()).hexdigest()
  ```
- **Impacto:** senhas são recuperadas em segundos (rainbow tables), o que compromete também outras contas dos usuários.
- **Correção:** PB-04.

### AP-05 — Endpoints sem autenticação/autorização e auth falsa
- **Severidade:** CRITICAL quando a rota é administrativa, destrutiva, expõe dados de outros usuários ou executa SQL/código. MEDIUM quando a rota só lê dados públicos.
- **Descrição:** rotas sensíveis sem nenhuma verificação de identidade/permissão; tokens previsíveis ou nunca verificados; usuário escolhe o próprio `role`.
- **Sinais de detecção:** rotas com `admin`, `reset`, `delete`, `query`, `report`, `users` sem decorator/middleware de auth (`login_required`, `@auth`, `authenticate`, `passport`, `jwt`); tokens montados com concatenação (`'token-' +`, prefixos como `fake`/`dummy`, `str(user.id)`); `role` lido de `request.json`/`req.body` na criação/atualização de usuário; rota que executa `request.json['sql']`
- **Exemplo:**
  ```python
  @app.route("/internal/run-sql", methods=["POST"])
  def run_sql():
      return jsonify(db.execute(request.json["sql"]).fetchall())
  ```
- **Impacto:** qualquer pessoa vira admin, apaga dados ou executa SQL arbitrário.
- **Correção:** PB-05. Endpoints que executam SQL/código arbitrário entram na seção **"Endpoints perigosos"** do relatório.

### AP-06 — God Class / God File
- **Severidade:** CRITICAL
- **Descrição:** uma classe ou arquivo concentra responsabilidades de várias camadas. Critério objetivo: **pelo menos 3** destas no mesmo arquivo/classe: conexão/schema/seed do banco, SQL ou consultas, regras de negócio, registro de rotas/handlers HTTP, configuração. Também vale para um arquivo de "models" que reúne o acesso a dados **e** as regras de negócio de vários domínios diferentes.
- **Sinais de detecção:** arquivo com mais de ~300 linhas misturando `CREATE TABLE`/`execute`/`query` com `app.get|app.post|@app.route|router.` e cálculos de negócio; classe com nomes genéricos (`Manager`, `Service`, `Helper`, `Utils`, `Main`) que registra rotas e acessa banco; um arquivo `models.*` com funções de 3 ou mais entidades e regras (descontos, estoque, totais).
- **Exemplo:**
  ```js
  class MainService {
    initDb() { this.db.run("CREATE TABLE ...") }
    setupRoutes(app) { app.post('/orders', (req, res) => { /* regra + SQL */ }) }
  }
  ```
- **Impacto:** impossível testar partes isoladas, e qualquer mudança afeta tudo.
- **Correção:** PB-06.

### AP-07 — Debug ligado / servidor exposto sem config de ambiente
- **Severidade:** CRITICAL (o debugger interativo permite executar código e mostra stack traces com código e variáveis).
- **Descrição:** modo debug fixo no código, servidor escutando em todas as interfaces sem controle por ambiente.
- **Sinais de detecção:** `debug\s*=\s*True`, `app.run\(.*debug=True`, `DEBUG\s*=\s*True` em settings, `0\.0\.0\.0` fixo, `NODE_ENV` ausente com stack trace na resposta, `app.UseDeveloperExceptionPage\(\)` sem checar ambiente
- **Exemplo:**
  ```python
  app.run(host="0.0.0.0", port=5000, debug=True)
  ```
- **Impacto:** execução remota de código e vazamento de dados internos.
- **Correção:** PB-02.

### AP-08 — Exceção não tratada que derruba o processo
- **Severidade:** CRITICAL
- **Descrição:** erro em código assíncrono (callback, promise, goroutine) que não é capturado e derruba o processo inteiro, tirando a API do ar; `err` de callback ignorado seguido de uso do resultado.
- **Sinais de detecção:** JS: `\(err,\s*\w+\)\s*=>\s*\{` em que `err` não é verificado antes de usar o resultado (`rows.length`, `row.id`); `.then\(` sem `.catch`; `async` handler no Express 4 sem `try/catch` nem wrapper; ausência de `process.on('unhandledRejection'` e de middleware `(err, req, res, next)`. Go: `go func()` sem `recover`. Python: threads/tarefas sem tratamento.
- **Exemplo:**
  ```js
  db.all("SELECT ...", [id], (err, rows) => {
    if (rows.length === 0) { /* TypeError se err != null → processo cai */ }
  });
  ```
- **Impacto:** uma falha de banco ou entrada inesperada derruba a API para todos.
- **Correção:** PB-08 (e PB-11 quando houver callbacks).

### AP-09 — Execução dinâmica de código/comando e desserialização insegura
- **Severidade:** CRITICAL
- **Descrição:** entrada externa chega a `eval`, `exec`, shell ou desserializadores inseguros.
- **Sinais de detecção:** Python: `eval\(`, `exec\(`, `os.system\(`, `subprocess.*shell=True`, `pickle.loads?\(`, `yaml.load\((?!.*SafeLoader)`; JS: `eval\(`, `new Function\(`, `child_process.exec\(` com variável, `vm.runInNewContext`; PHP: `eval\(`, `system\(`, `unserialize\(\$_`; Java: `Runtime.getRuntime\(\).exec`, `ObjectInputStream`; C#: `BinaryFormatter`
- **Exemplo:**
  ```python
  result = eval(request.args["expr"])
  ```
- **Impacto:** execução remota de código no servidor.
- **Correção:** PB-21.

---

## 5. HIGH

### AP-10 — Regra de negócio fora da camada de serviços (fat route/controller/model) e camadas fantasmas
- **Severidade:** HIGH. Sobe para CRITICAL quando se soma ao critério de AP-06 (mesmo arquivo com banco, regra e rotas).
- **Descrição:** a regra de negócio está presa em rotas, controllers ou models, em vez de ficar em services. O caso mais comum: handlers HTTP fazem validação de domínio, cálculos, decisões de negócio, consultas e serialização, tudo junto. Inclui o caso de **camadas fantasmas**: o projeto tem `services/`, `utils/` ou métodos de model com a regra pronta, mas as rotas não os usam e reimplementam a lógica.
- **Sinais de detecção:** handler com mais de ~30 linhas; `if` de regra de negócio (status, estoque, desconto, prazo, pagamento) dentro de função decorada com rota; consultas ORM/SQL direto no handler; services ou models que recebem `request`/`req`; models com regra que envolve outras entidades ou com consultas misturadas a cálculos (fat model); para camadas fantasmas: `grep` pelo nome de cada função/classe de `services/`/`utils/`/métodos de model → zero chamadas fora do próprio arquivo.
- **Exemplo:**
  ```python
  @bp.route("/documents", methods=["POST"])
  def create_document():
      data = request.get_json()
      if data["priority"] < 1 or data["priority"] > 5: ...
      if data.get("expires_at") and parse(data["expires_at"]) < datetime.utcnow(): ...
      document = Document(**data); db.session.add(document); db.session.commit()
  ```
- **Impacto:** a regra não pode ser testada sem HTTP e banco, e fica duplicada entre rotas.
- **Falsos positivos:** métodos puros do model que usam só os próprios campos (ex.: `is_expired()`). A simples ausência da pasta `services/` não é achado: aponte a regra concreta que está no lugar errado.
- **Correção:** PB-07.

### AP-11 — Estado global mutável e conexão compartilhada
- **Severidade:** HIGH
- **Descrição:** variáveis de módulo alteradas em tempo de execução (cache, contadores, conexão de banco única) e compartilhadas por toda a aplicação e por todas as requisições.
- **Sinais de detecção:** Python: `global \w+` dentro de função; conexão criada em variável de módulo; `check_same_thread=False`. JS: `let \w+ = (\{\}|\[\]|0|null);` no topo do módulo e exportado/alterado em funções; objetos exportados e mutados (`module.exports = { cache }`).
- **Exemplo:**
  ```python
  db_connection = None
  def get_db():
      global db_connection
      if db_connection is None:
          db_connection = sqlite3.connect("app.db", check_same_thread=False)
  ```
- **Impacto:** condições de corrida, commits de uma requisição misturados com outra, vazamento de memória e testes que interferem entre si.
- **Correção:** PB-09.

### AP-12 — Acoplamento forte sem injeção de dependência
- **Severidade:** HIGH
- **Descrição:** classes e funções criam ou importam diretamente suas dependências concretas (banco, cliente HTTP, serviço de email), em vez de recebê-las. Não há como substituir por um dublê de teste.
- **Sinais de detecção:** `new Database(`, `sqlite3.connect(`, `new SmtpClient(`, `requests.` dentro de funções de domínio; import do objeto `db`/`connection` global em todos os módulos; construtor sem parâmetros que cria tudo internamente.
- **Exemplo:**
  ```js
  class OrderService { constructor() { this.db = new sqlite3.Database(':memory:'); } }
  ```
- **Impacto:** testes dependem do banco real; trocar implementação exige mudar vários arquivos.
- **Correção:** PB-09.

### AP-13 — Operação composta sem transação
- **Severidade:** HIGH. Sobe para CRITICAL se a falha parcial causa dano financeiro ou deixa dados inconsistentes de forma visível ao usuário (ex.: reserva criada sem pagamento, estoque baixado sem venda registrada).
- **Descrição:** vários `INSERT`/`UPDATE` que formam uma única operação de negócio sem `BEGIN/COMMIT/ROLLBACK`.
- **Sinais de detecção:** 2 ou mais escritas em sequência no mesmo handler/função sem `transaction`, `BEGIN`, `session.begin`, `with conn:`, `db.serialize` + rollback; `commit()` no meio de uma sequência; ausência de `rollback`.
- **Exemplo:**
  ```python
  cursor.execute("INSERT INTO orders ...")
  for item in itens:
      cursor.execute("UPDATE items SET estoque = estoque - ? ...")  # falha aqui = order sem baixa
  db.commit()
  ```
- **Impacto:** dados inconsistentes após qualquer falha no meio da operação.
- **Correção:** PB-10.

### AP-14 — Callback hell / aninhamento profundo
- **Severidade:** HIGH
- **Descrição:** 3 ou mais níveis de callbacks aninhados (ou de `if`/`for` aninhados com regra de negócio), com controle de fluxo manual (contadores de pendências).
- **Sinais de detecção:** JS: indentação crescente com `=> {` / `function (` em sequência; contadores como `pending--`, `if (count === total)`; Python: 4 ou mais níveis de indentação em handler.
- **Exemplo:**
  ```js
  db.run(sqlA, a, function (err) {
    db.run(sqlB, b, function (err) {
      db.run(sqlC, c, function (err) { /* ... */ });
    });
  });
  ```
- **Impacto:** erro tratado de forma inconsistente, fluxo difícil de seguir e de testar.
- **Correção:** PB-11.

---

## 6. MEDIUM

### AP-15 — Queries N+1 e consultas em loop
- **Severidade:** MEDIUM
- **Descrição:** uma consulta para a lista e outra para cada item (ou relação lazy acessada em loop); várias consultas de contagem que poderiam ser uma agregação.
- **Sinais de detecção:** `execute|query|get|all|find|\.query\.` dentro de `for`/`forEach`/`map` sobre o resultado de outra consulta; acesso a relação ORM (`item.user`, `u.documents`) dentro de loop sem `joinedload`/`selectinload`/`include`/`populate`; sequência de `.count()` seguidos.
- **Exemplo:**
  ```python
  for document in Document.query.all():
      user = User.query.get(document.user_id)
  ```
- **Impacto:** o número de consultas cresce com o volume de dados e a latência aumenta.
- **Correção:** PB-12.

### AP-16 — Listagens sem paginação / consultas sem limite
- **Severidade:** MEDIUM
- **Descrição:** endpoints de listagem devolvem a tabela inteira; não há `limit`/`offset` nem filtro obrigatório.
- **Sinais de detecção:** `SELECT \* FROM \w+` sem `LIMIT`; `.all()`/`findAll()`/`find({})` em rota `GET` de coleção sem `page`/`limit`.
- **Impacto:** resposta e memória crescem sem limite.
- **Correção:** PB-12. **Atenção ao contrato:** adicionar paginação com default que corte resultados muda a resposta. Use default que devolva tudo (ou limite alto) e liste a mudança em "Mudanças de contrato da API" se houver.

### AP-17 — Duplicação de código e de regras
- **Severidade:** MEDIUM
- **Descrição:** a mesma lógica (validação, serialização, regra de negócio) copiada em vários lugares, muitas vezes já com divergências entre as cópias.
- **Sinais de detecção:** blocos de 5 ou mais linhas quase iguais em funções diferentes; mesma condição de negócio (`expires_at < now`, cálculo de desconto) repetida em vários arquivos; funções que só diferem por um filtro (`listar_orders` vs `listar_orders_do_user`); conversão linha→dict repetida.
- **Impacto:** cada mudança precisa ser replicada à mão, e as cópias divergem.
- **Correção:** PB-13.

### AP-18 — Tratamento de erro genérico e não centralizado
- **Severidade:** MEDIUM. Sobe para CRITICAL quando o erro não tratado derruba o processo (ver AP-08).
- **Descrição:** `try/except` genérico em cada handler, `except:` sem tipo, mensagem interna (`str(e)`, stack) devolvida ao cliente, ausência de handler global.
- **Sinais de detecção:** Python: `except:\s*$`, `except Exception`, `str\(e\)` em resposta, ausência de `@app.errorhandler`/`register_error_handler`; JS: `catch\s*\(\w+\)\s*\{\s*\}`, `res.status\(500\).send\(err` e ausência de middleware `(err, req, res, next)`.
- **Impacto:** esconde a causa dos erros, vaza detalhes internos e repete código.
- **Correção:** PB-08.

### AP-19 — Respostas inconsistentes e status HTTP incorretos
- **Severidade:** MEDIUM
- **Descrição:** algumas rotas devolvem texto puro e outras JSON; sucesso devolvido mesmo em erro (200 com falha); status inadequados (200 em criação, 500 para entrada inválida).
- **Sinais de detecção:** `res.send\(['"]` misturado com `res.json`; `return "..."` misturado com `jsonify`; 200 dentro de bloco de erro; criação sem `201`; validação que termina em 500.
- **Impacto:** clientes precisam tratar cada rota de um jeito; erros passam despercebidos.
- **Correção:** PB-08. **Atenção ao contrato:** corrigir status muda a resposta. Liste em "Mudanças de contrato da API".

### AP-20 — Validação de entrada ausente ou frágil
- **Severidade:** MEDIUM. Sobe para HIGH/CRITICAL se a falta de validação corrompe dados ou permite fraude (ex.: quantidade negativa que aumenta o estoque ou gera total negativo).
- **Descrição:** o corpo/parâmetros da requisição são usados sem checar presença, tipo, faixa e formato; um body vazio gera 500.
- **Sinais de detecção:** `request.json\[`, `request.get_json\(\)\.get` sem checar `None`; `req.body.\w+` usado direto; `int\(request.args` sem `try`; ausência de schema (`marshmallow`, `pydantic`, `joi`, `zod`, `class-validator`) mesmo quando a biblioteca está nas dependências; funções de validação existentes e não chamadas.
- **Impacto:** erros 500, dados inválidos no banco, brechas de regra de negócio.
- **Correção:** PB-14.

### AP-21 — Uso de APIs deprecated
- **Severidade:** MEDIUM. Sobe para CRITICAL se a API foi **removida** na versão declarada do runtime/framework (a aplicação não roda). Sobe conforme a categoria de segurança se a API deprecated for insegura (ex.: `crypto.createCipher`, `BinaryFormatter`).
- **Descrição:** uso de funções/módulos marcados como obsoletos ou legados. Sempre indique o **equivalente moderno**.
- **Como detectar:** compare o código com a tabela da seção 8 e com a versão declarada no manifesto. Se possível, rode a aplicação/testes com avisos ligados (`python -W default`, `node --trace-deprecation`) e registre os avisos.
- **Exemplo:**
  ```python
  document = Document.query.get(document_id)          # legado no SQLAlchemy 2.x
  created_at = datetime.utcnow()          # deprecated desde Python 3.12
  ```
- **Impacto:** quebra em upgrades futuros e avisos acumulados.
- **Correção:** PB-15.

### AP-22 — Integridade referencial ausente
- **Severidade:** MEDIUM
- **Descrição:** tabelas relacionadas sem `FOREIGN KEY`/`ON DELETE`; exclusões que deixam registros órfãos; SQLite sem `PRAGMA foreign_keys = ON`.
- **Sinais de detecção:** colunas `\w+_id` em `CREATE TABLE` sem `REFERENCES`; `DELETE FROM` de entidade pai sem tratar filhos; relações ORM sem `ForeignKey`/`cascade`; conexão SQLite sem o PRAGMA.
- **Impacto:** dados órfãos e relatórios com valores "Unknown"/nulos.
- **Correção:** PB-16.

### AP-23 — CORS permissivo e cabeçalhos de segurança ausentes
- **Severidade:** MEDIUM. Sobe para HIGH se `origin: *` for combinado com `credentials: true` ou cookies de sessão.
- **Descrição:** `CORS(app)` / `cors()` sem restrição de origem fixa no código; ausência de cabeçalhos básicos (`X-Content-Type-Options`, etc.).
- **Sinais de detecção:** `CORS\(app\)` sem `origins=`, `app.use\(cors\(\)\)`, `Access-Control-Allow-Origin', '\*'`, `supports_credentials=True` com `*`.
- **Impacto:** qualquer site pode chamar a API pelo navegador do usuário.
- **Correção:** PB-02 (origens vindas da config).

### AP-24 — Dependências sem uso, ausentes ou sem versão
- **Severidade:** MEDIUM
- **Descrição:** bibliotecas declaradas e nunca importadas; bibliotecas importadas e não declaradas; versões sem pin.
- **Sinais de detecção:** para cada dependência do manifesto, `grep` pelo import → zero ocorrências; imports de pacotes de terceiros que não estão no manifesto; linhas de `requirements.txt` sem `==`/`~=`.
- **Impacto:** superfície de ataque maior, builds não reproduzíveis, falha ao instalar em outra máquina.
- **Correção:** PB-17.

---

## 7. LOW

### AP-25 — `print`/`console.log` como logging
- **Severidade:** LOW (se o log contiver dado sensível, é AP-03).
- **Sinais de detecção:** `print\(`, `console\.(log|error)\(`, `System.out.println`, `fmt.Println` em código de aplicação (fora de scripts CLI).
- **Impacto:** sem nível, sem formato, sem como desligar ou redirecionar.
- **Correção:** PB-18.

### AP-26 — Magic numbers e magic strings
- **Severidade:** LOW
- **Sinais de detecção:** números literais em regras (`> 10000`, `* 0.1`, `<= 5`, `timedelta(days=7)`), listas de status/categorias literais repetidas (`'APPROVED'`, `"pending"`), versões literais; constantes já existentes em outro módulo e não usadas.
- **Impacto:** significado obscuro e mudanças que precisam ser feitas em vários lugares.
- **Correção:** PB-19.

### AP-27 — Nomenclatura ruim
- **Severidade:** LOW
- **Sinais de detecção:** variáveis de 1–2 letras fora de laços curtos (`u`, `e`, `p`, `cc`); abreviações no contrato da API (`usr`, `pwd`, `qty`, `dt`, `x_id`); nomes vagos ou que mentem (`utils2`, `data2`, `temp`); mistura de idiomas no mesmo nível sem padrão.
- **Impacto:** leitura e documentação mais difíceis.
- **Correção:** PB-20. **Atenção ao contrato:** renomear campos do corpo da requisição/resposta muda a API. Renomeie só nomes internos, a menos que a mudança esteja aprovada em "Mudanças de contrato da API".

### AP-28 — Imports não usados e código morto
- **Severidade:** LOW
- **Sinais de detecção:** módulos importados sem uso (`import os`, `const { x } = require` sem uso de `x`); funções nunca chamadas; variáveis atribuídas e nunca lidas; `self = this` desnecessário.
- **Impacto:** ruído que esconde as dependências reais.
- **Correção:** PB-17.

### AP-29 — Construções não idiomáticas e condicionais verbosas
- **Severidade:** LOW
- **Sinais de detecção:** `if cond: return True else: return False`; `type\(\w+\) == (list|dict|str)`; `== None`, `== True`; `for i in range(len(x))` usado só para indexar; `var` em JS moderno; concatenação de strings em loop.
- **Impacto:** código mais longo e menos claro.
- **Correção:** PB-20.

---

## 8. Tabela de APIs deprecated (AP-21)

Use junto com a versão declarada no manifesto. "Removida" significa que a aplicação quebra nessa versão (→ CRITICAL).

### Python
| Deprecated / legado | Equivalente moderno | Desde |
|---|---|---|
| `datetime.utcnow()`, `datetime.utcfromtimestamp(ts)` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, tz=timezone.utc)` | deprecated no Python 3.12 |
| `Model.query.get(id)` / `session.query(M).get(id)` | `db.session.get(Model, id)` | legado no SQLAlchemy 2.0 (`LegacyAPIWarning`) |
| `Model.query.filter_by(...).first()` em código novo | `db.session.execute(db.select(Model).filter_by(...)).scalar_one_or_none()` | estilo 1.x, legado no SQLAlchemy 2.0 |
| `engine.execute(sql)`, SQL string crua em `execute` | `with engine.connect() as c: c.execute(text(sql), params)` | removido no SQLAlchemy 2.0 |
| `@app.before_first_request` | inicialização na app factory / `with app.app_context():` | removido no Flask 2.3 |
| `app.json_encoder` / `flask.json.JSONEncoder` | `app.json` (`DefaultJSONProvider`) | removido no Flask 2.3 |
| `flask._app_ctx_stack`, `_request_ctx_stack` | `flask.g`, `current_app`, `request` | removido no Flask 3.0 |
| `werkzeug.urls.url_quote` / `url_parse` | `urllib.parse.quote` / `urlsplit` | removido no Werkzeug 3.0 |
| `asyncio.get_event_loop()` sem loop rodando | `asyncio.run()` / `asyncio.get_running_loop()` | deprecated no Python 3.10–3.12 |
| `imp`, `distutils`, `asynchat`, `asyncore` | `importlib`, `setuptools`/`packaging`, `asyncio` | removidos no Python 3.12 |
| `cgi`, `cgitb`, `pipes`, `crypt` | `email.message`/frameworks, `logging`, `shlex`, `hashlib`/`passlib` | removidos no Python 3.13 |
| `pkg_resources` | `importlib.metadata`, `importlib.resources` | deprecated no setuptools |
| `typing.List`, `Dict`, `Optional[...]` em código novo | `list[...]`, `dict[...]`, `X \| None` | deprecated como alias desde 3.9 (LOW) |
| `yaml.load(x)` sem `Loader` | `yaml.safe_load(x)` | inseguro (ver AP-09) |

### Node.js / JavaScript
| Deprecated / legado | Equivalente moderno | Observação |
|---|---|---|
| `new Buffer(x)` | `Buffer.from(x)` / `Buffer.alloc(n)` | DEP0005, inseguro |
| `url.parse(str)` | `new URL(str, base)` | DEP0169 |
| `querystring` | `URLSearchParams` | legado |
| `fs.exists(path, cb)` | `fs.existsSync` / `fs.promises.access` | DEP0034 |
| `util.isArray`, `util.isString`, `util.isFunction`... | `Array.isArray`, `typeof x === 'string'`... | removidos no Node 23 |
| `crypto.createCipher` / `createDecipher` | `crypto.createCipheriv` / `createDecipheriv` | removidos no Node 22, inseguros |
| `require('punycode')` (módulo do core) | pacote `punycode` do npm / `url.domainToASCII` | DEP0040 |
| `domain` | tratamento de erro explícito / `AsyncLocalStorage` | DEP0032 |
| pacote `request` / `request-promise` | `fetch` nativo (Node 18+), `undici`, `axios` | pacotes descontinuados |
| `bodyParser()` sem método / pacote `body-parser` só para JSON | `express.json()`, `express.urlencoded()` | embutido desde Express 4.16 |
| `var` | `const` / `let` | estilo legado (LOW) |
| Mongoose com callbacks (`Model.find({}, cb)`) | `await Model.find({})` | removido no Mongoose 7 |

### Express (4 → 5)
| Deprecated | Equivalente moderno |
|---|---|
| `req.param('x')` | `req.params.x`, `req.query.x` ou `req.body.x` |
| `res.send(404)` / `res.send(200, body)` | `res.sendStatus(404)` / `res.status(200).send(body)` |
| `res.json(obj, 201)` / `res.json(201, obj)` | `res.status(201).json(obj)` |
| `app.del(...)` | `app.delete(...)` |
| `res.redirect('back')` | `res.redirect(req.get('Referrer') \|\| '/')` |
| `req.host` com porta esperada | `req.hostname` / `req.get('host')` |

### Outras stacks
| Stack | Deprecated | Equivalente moderno |
|---|---|---|
| Java | `new Integer(x)`, `new Long(x)` | `Integer.valueOf(x)` |
| Java | `java.util.Date`, `SimpleDateFormat` | `java.time` (`Instant`, `LocalDate`, `DateTimeFormatter`) |
| Java / Spring | `WebSecurityConfigurerAdapter` | bean `SecurityFilterChain` (Spring Security 5.7+, removido no 6) |
| Java / Spring | `javax.*` (persistence, servlet) | `jakarta.*` (Spring Boot 3) |
| Go | `ioutil.ReadAll`, `ioutil.ReadFile`, `ioutil.WriteFile` | `io.ReadAll`, `os.ReadFile`, `os.WriteFile` (Go 1.16) |
| Go | `rand.Seed(...)` | gerador local `rand.New(rand.NewSource(...))` ou sem seed (Go 1.20) |
| PHP | `mysql_*` | `PDO` com prepared statements (removido no PHP 7) |
| PHP | `each()`, `create_function()` | `foreach`, closures (removidos no PHP 8) |
| PHP | `utf8_encode` / `utf8_decode` | `mb_convert_encoding` (deprecated no PHP 8.2) |
| Ruby / Rails | `update_attributes`, `before_filter` | `update`, `before_action` |
| C# / .NET | `WebClient`, `HttpWebRequest` | `HttpClient` (via `IHttpClientFactory`) |
| C# / .NET | `BinaryFormatter` | `System.Text.Json` (inseguro, ver AP-09) |

**Não são deprecated** (não registrar como AP-21): callbacks do pacote `sqlite3` do Node (podem ser modernizados, mas é recomendação de PB-11); Express 4 em si (o 5 é sucessor, não obriga migração); `sqlite3` padrão do Python.
