# Playbook de refatoração

A transformação `T-NN` corrige o anti-pattern `AP-NN`. Os exemplos alternam Python e JavaScript, mas o padrão vale para qualquer stack: traduza para os recursos do projeto.

Ordem sugerida: T-02, T-03, T-01, T-06, T-10, T-07, T-15, T-05 e depois as demais.

## CRITICAL

### T-01: Parametrizar consultas

**Antes**

```python
cursor.execute("SELECT * FROM clientes WHERE email = '" + email + "'")
```

**Depois**

```python
cursor.execute("SELECT id, nome, email FROM clientes WHERE email = ?", (email,))
```

Em filtros opcionais, acumule trechos fixos e parâmetros em listas separadas. Para coluna de ordenação, use uma lista permitida.

### T-02: Extrair configuração

**Antes**

```python
app.config["SECRET_KEY"] = "valor-secreto"
app.run(debug=True)
```

**Depois**

```python
# config/settings.py
import logging
import os
import secrets


def _segredo(nome):
    valor = os.environ.get(nome)
    if not valor:
        logging.getLogger(__name__).warning("%s não definida; usando valor temporário", nome)
        valor = secrets.token_hex(32)
    return valor


class Settings:
    def __init__(self):
        self.secret_key = _segredo("SECRET_KEY")
        self.debug = os.environ.get("APP_DEBUG", "").lower() in ("1", "true")
        self.admin_token = os.environ.get("ADMIN_TOKEN", "")
```

### T-03: Dividir a God Class por camada e domínio

**Antes**

```javascript
class App {
  constructor() { this.db = new Database(); }
  setup(server) {
    server.get('/clientes/:id', (req, res) => {
      this.db.get('SELECT * FROM clientes WHERE id = ?', [req.params.id], (err, row) => res.json(row));
    });
  }
}
```

**Depois**

```javascript
// models/clienteModel.js
class ClienteModel {
  constructor(db) { this.db = db; }
  buscarPorId(id) { return this.db.get('SELECT id, nome FROM clientes WHERE id = ?', [id]); }
}

// controllers/clienteController.js
const criarClienteController = (clientes) => ({
  async buscar(req, res) { res.json(await clientes.buscarPorId(req.params.id)); },
});

// routes/clienteRoutes.js
const clienteRoutes = (controller) => express.Router().get('/clientes/:id', assincrono(controller.buscar));
```

O entry point só cria a conexão, monta as peças e abre a porta.

### T-04: Serializar por lista explícita

**Antes**

```python
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
```

**Depois**

```python
CAMPOS_PUBLICOS = ("id", "email")


def to_dict(self):
    return {campo: getattr(self, campo) for campo in CAMPOS_PUBLICOS}
```

No log, registre identificadores, nunca o conteúdo: `logger.info("pagamento processado pedido=%s", pedido_id)`.

### T-05: Proteger rota perigosa

**Antes**

```python
@app.route("/manutencao/limpar", methods=["POST"])
def limpar():
    apagar_tudo()
    return jsonify({"ok": True})
```

**Depois**

```python
# middlewares/admin_auth.py
def exige_admin(func):
    @wraps(func)
    def protegida(*args, **kwargs):
        esperado = current_app.config["ADMIN_TOKEN"].encode()
        recebido = request.headers.get("X-Admin-Token", "").encode()
        if not esperado or not hmac.compare_digest(recebido, esperado):
            return jsonify({"erro": "Acesso negado"}), 403
        return func(*args, **kwargs)
    return protegida


# routes/manutencao_routes.py
@bp.route("/manutencao/limpar", methods=["POST"])
@exige_admin
def limpar():
    return manutencao_controller.limpar()
```

Use a chave de erro que o projeto já usa. No Node.js, compare com `crypto.timingSafeEqual` depois de conferir se os tamanhos são iguais.

### T-06: Usar hash de senha com salt

**Antes**

```javascript
const hash = crypto.createHash('md5').update(senha).digest('hex');
```

**Depois**

```javascript
const { randomBytes, scrypt, timingSafeEqual } = require('node:crypto');
const { promisify } = require('node:util');
const scryptAsync = promisify(scrypt);

async function gerarHash(senha) {
  const salt = randomBytes(16);
  const chave = await scryptAsync(senha, salt, 64);
  return `scrypt$${salt.toString('hex')}$${chave.toString('hex')}`;
}

async function conferir(senha, armazenado) {
  const [, salt, chave] = armazenado.split('$');
  const calculada = await scryptAsync(senha, Buffer.from(salt, 'hex'), 64);
  return timingSafeEqual(calculada, Buffer.from(chave, 'hex'));
}
```

Em Flask, use `generate_password_hash` e `check_password_hash`. Trate os bancos existentes como descrito nas guidelines, seção Senhas.

## HIGH

### T-07: Mover a regra para model ou serviço

**Antes**

```python
@bp.route("/vendas/resumo")
def resumo():
    total = sum(v.valor for v in Venda.query.all())
    desconto = total * 0.1 if total > 10000 else 0
    return jsonify({"total": total, "desconto": desconto})
```

**Depois**

```python
# services/venda_service.py
def calcular_desconto(total):
    return total * TAXA_DESCONTO if total > LIMITE_DESCONTO else 0


# controllers/venda_controller.py
def resumo():
    total = venda_model.somar_total()
    return {"total": total, "desconto": calcular_desconto(total)}
```

A regra vira função pura e pode ser testada sem HTTP nem banco.

### T-08: Eliminar estado global

**Antes**

```python
conexao = None


def get_db():
    global conexao
    if conexao is None:
        conexao = sqlite3.connect("app.db", check_same_thread=False)
    return conexao
```

**Depois**

```python
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db


def fechar_db(_erro=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

# na criação da aplicação: app.teardown_appcontext(fechar_db)
```

Crie tabelas e seeds uma vez, no início da aplicação, e não na primeira requisição.

### T-09: Injetar dependências

**Antes**

```javascript
class PedidoService {
  constructor() { this.email = new ClienteSmtp('smtp.exemplo.com'); }
}
```

**Depois**

```javascript
class PedidoService {
  constructor({ pedidos, email }) {
    this.pedidos = pedidos;
    this.email = email;
  }
}

// entry point
const service = new PedidoService({ pedidos: new PedidoModel(db), email: criarEmail(config.smtp) });
```

### T-10: Agrupar escritas em transação

**Antes**

```python
cursor.execute("INSERT INTO reservas (cliente_id) VALUES (?)", (cliente_id,))
cursor.execute("UPDATE quartos SET vagas = vagas - 1 WHERE id = ?", (quarto_id,))
db.commit()
```

**Depois**

```python
with db:  # confirma no fim ou desfaz em caso de exceção
    cursor = db.execute("INSERT INTO reservas (cliente_id) VALUES (?)", (cliente_id,))
    alterado = db.execute(
        "UPDATE quartos SET vagas = vagas - 1 WHERE id = ? AND vagas >= 1", (quarto_id,)
    )
    if alterado.rowcount == 0:
        raise SemVagas(quarto_id)
```

Com conexão única e assíncrona, coloque as transações em fila para que não se misturem:

```javascript
let fila = Promise.resolve();
function emTransacao(db, trabalho) {
  const execucao = fila.then(async () => {
    await db.run('BEGIN');
    try {
      const resultado = await trabalho();
      await db.run('COMMIT');
      return resultado;
    } catch (erro) {
      await db.run('ROLLBACK');
      throw erro;
    }
  });
  fila = execucao.catch(() => {});
  return execucao;
}
```

Guarde a fila no objeto que encapsula a conexão. Escritas fora de transação passam pela mesma fila.

### T-11: Restringir dado pessoal ou financeiro

**Antes**

```javascript
router.get('/admin/faturamento', controller.faturamento);
```

**Depois**

```javascript
router.get('/admin/faturamento', exigirAdmin, controller.faturamento);
```

Exigir autenticação muda o contrato. Só aplique se o usuário pedir. Caso contrário, mantenha a rota aberta, reduza os campos sensíveis permitidos pelas guidelines e registre o finding como remanescente.

## MEDIUM

### T-12: Trocar N+1 por uma consulta

**Antes**

```python
for autor in Autor.query.all():
    itens.append({"nome": autor.nome, "livros": Livro.query.filter_by(autor_id=autor.id).count()})
```

**Depois**

```python
consulta = (
    db.select(Autor.nome, db.func.count(Livro.id))
    .outerjoin(Livro, Livro.autor_id == Autor.id)
    .group_by(Autor.id)
    .order_by(Autor.id)
)
itens = [{"nome": nome, "livros": total} for nome, total in db.session.execute(consulta)]
```

Use `LEFT JOIN` quando o original inclui registros sem filhos. Em SQL direto, busque os filhos com um `JOIN` ou um `IN` e agrupe em memória.

### T-13: Validar na borda

**Antes**

```javascript
const aprovado = req.body.documento.startsWith('1');
```

**Depois**

```javascript
function validarCadastro(body) {
  const { nome, documento } = body ?? {};
  if (!nome || typeof documento !== 'string' || !documento) throw new ErroDeValidacao('Bad Request');
  return { nome, documento };
}
```

Mantenha as mensagens e os status que já existem. Se a atualização aceita algo que a criação recusa, unificar a regra muda o contrato: registre como remanescente.

### T-14: Unificar código duplicado

**Antes**

```python
def listar_todos():
    return [{"id": r["id"], "nome": r["nome"]} for r in db.execute("SELECT * FROM itens")]


def listar_por_loja(loja_id):
    return [{"id": r["id"], "nome": r["nome"]} for r in db.execute("SELECT * FROM itens WHERE loja_id = ?", (loja_id,))]
```

**Depois**

```python
def listar(loja_id=None):
    filtro, params = (" WHERE loja_id = ?", (loja_id,)) if loja_id is not None else ("", ())
    return [serializar_item(r) for r in db.execute("SELECT id, nome FROM itens" + filtro, params)]
```

Antes de criar uma função, procure uma pronta no projeto.

### T-15: Centralizar o tratamento de erros

**Antes**

```python
def buscar(id):
    try:
        return jsonify(model.buscar(id)), 200
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
```

**Depois**

```python
# middlewares/error_handler.py
def registrar_erros(app):
    @app.errorhandler(ErroDeNegocio)
    def negocio(erro):
        return jsonify({"erro": erro.mensagem}), erro.status

    @app.errorhandler(HTTPException)
    def http(erro):
        return jsonify({"erro": MENSAGENS.get(erro.code, "Requisição inválida")}), erro.code

    @app.errorhandler(Exception)
    def inesperado(erro):
        app.logger.exception("erro inesperado em %s %s", request.method, request.path)
        return jsonify({"erro": "Erro interno do servidor"}), 500
```

Confira o registro inicial: se o original devolvia 500 para JSON inválido, o handler precisa manter esse status. No Express 4, funções assíncronas exigem um wrapper que repasse a rejeição a `next`, e o middleware de erro fica por último.

### T-16: Substituir API deprecated

**Antes**

```python
criado_em = db.Column(db.DateTime, default=datetime.utcnow)
item = Item.query.get(item_id)
```

**Depois**

```python
def agora_utc():
    """Data UTC sem fuso, no mesmo formato já gravado no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


criado_em = db.Column(db.DateTime, default=agora_utc)
item = db.session.get(Item, item_id)
```

## LOW

### T-17: Nomear constantes e variáveis

**Antes**

```javascript
let u = req.body.usr;
if (t > 5000) d = t * 0.05;
```

**Depois**

```javascript
const LIMITE_DESCONTO = 5000;
const TAXA_DESCONTO = 0.05;

const { usr: nomeUsuario } = req.body;
const desconto = total > LIMITE_DESCONTO ? total * TAXA_DESCONTO : 0;
```

Os nomes dos campos na requisição e na resposta não mudam.

### T-18: Remover código morto e usar logger

**Antes**

```python
import json, os, sys

print("Item criado: " + str(item_id))
```

**Depois**

```python
import logging

logger = logging.getLogger(__name__)
logger.info("item criado id=%s", item_id)
```

Remova uma dependência do manifesto só depois de confirmar que nenhum módulo a importa.
