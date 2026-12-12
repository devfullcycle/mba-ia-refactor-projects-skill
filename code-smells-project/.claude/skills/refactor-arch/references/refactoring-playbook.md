# Playbook de Refatoração — Fase 3

Padrões concretos de transformação para cada anti-pattern do catálogo (`anti-patterns-catalog.md`). Cada padrão traz: quais APs corrige, a camada de destino no MVC (`mvc-guidelines.md`), os passos, o código **antes/depois** em Python e em Node.js, o impacto no contrato da API e como verificar.

Regras para aplicar:
- Aplique os padrões **dentro da etapa** de `mvc-guidelines.md` (seção 8) indicada em cada um.
- Os exemplos são modelos. Adapte nomes, tabelas e formato de resposta ao projeto, **preservando o contrato** (rotas, status, campos), exceto as mudanças aprovadas no relatório.
- Toda mudança de contrato citada aqui só pode ser aplicada se estiver na seção "Mudanças de contrato da API" do relatório.

## Índice

| PB | Transformação | Corrige | Etapa |
|---|---|---|:-:|
| PB-01 | Queries parametrizadas | AP-01 | 4 |
| PB-02 | Configuração centralizada via variáveis de ambiente | AP-02, AP-07, AP-23 | 1 |
| PB-03 | Serialização segura e logs sem dados sensíveis | AP-03 | 5, 7 |
| PB-04 | Hash de senha forte com bcrypt | AP-04 | 5 |
| PB-05 | Middleware de autenticação/autorização | AP-05 | 8 |
| PB-06 | Decompor God Class em camadas MVC | AP-06 | 2–9 |
| PB-07 | Mover regra de negócio para services | AP-10 | 5, 6 |
| PB-08 | Error handler centralizado e respostas padronizadas | AP-08, AP-18, AP-19 | 3, 8 |
| PB-09 | Injeção de dependência e conexão por request | AP-11, AP-12 | 2, 9 |
| PB-10 | Transação para operações compostas | AP-13 | 2, 5 |
| PB-11 | Callbacks → async/await (e guard clauses) | AP-14, AP-08 | 4, 5 |
| PB-12 | Eliminar N+1 e paginar listagens | AP-15, AP-16 | 4 |
| PB-13 | Extrair duplicação | AP-17 | 4–7 |
| PB-14 | Validação de entrada com schema | AP-20 | 6 |
| PB-15 | Substituir APIs deprecated | AP-21 | 4, 10 |
| PB-16 | Integridade referencial no schema | AP-22 | 2 |
| PB-17 | Remover código morto, imports e dependências sem uso | AP-24, AP-28 | 10 |
| PB-18 | Logging no lugar de print/console.log | AP-25 | 9, 10 |
| PB-19 | Constantes nomeadas | AP-26 | 3, 5, 10 |
| PB-20 | Renomear e simplificar | AP-27, AP-29 | 10 |
| PB-21 | Eliminar execução dinâmica de código/comando | AP-09 | 5 |

---

## PB-01 — Queries parametrizadas

- **Corrige:** AP-01 · **Camada:** `repositories/`
- **Passos:**
  1. Troque todo valor interpolado por placeholder (`?` no SQLite, `%s` no psycopg2/pymysql, `$1` no pg) e passe os valores como parâmetros.
  2. Em `LIKE`, monte o curinga no **valor**, não no SQL.
  3. Nomes de coluna/ordenação dinâmicos: valide contra uma **lista permitida** (whitelist), porque identificadores não podem ser parâmetros.
  4. Login: busque pelo email (parametrizado) e verifique a senha no código (PB-04). Nunca compare a senha dentro do SQL.

**Python — antes**
```python
cursor.execute("SELECT * FROM users WHERE email = '" + email + "' AND senha = '" + senha + "'")
cursor.execute("SELECT * FROM items WHERE nome LIKE '%" + termo + "%' ORDER BY " + ordem)
```
**Python — depois**
```python
# src/repositories/item_repository.py
ORDENACOES_PERMITIDAS = {"nome", "preco", "id"}

row = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

coluna = ordem if ordem in ORDENACOES_PERMITIDAS else "id"
rows = db.execute(
    f"SELECT * FROM items WHERE nome LIKE ? ORDER BY {coluna}",  # coluna vem da whitelist
    (f"%{termo}%",),
).fetchall()
```

**Node — antes**
```js
db.get(`SELECT * FROM users WHERE email = '${email}'`, (err, row) => { /* ... */ });
```
**Node — depois**
```js
const row = await db.get('SELECT * FROM users WHERE email = ?', [email]);
```

- **Contrato:** sem mudança.
- **Verificação:** os sinais de AP-01 não encontram mais nada; uma chamada com `' OR 1=1 --` no campo vulnerável não autentica nem retorna dados extras.

---

## PB-02 — Configuração centralizada via variáveis de ambiente

- **Corrige:** AP-02, AP-07, AP-23 · **Camada:** `config/settings`, `.env.example`
- **Passos:**
  1. Liste todo literal de configuração: segredos, credenciais, caminho do banco, host, porta, debug, origens de CORS, chaves de integração.
  2. Crie `config/settings` lendo cada valor do ambiente, com os defaults de `mvc-guidelines.md` (seção 7): `SECRET_KEY` aleatória, `DEBUG=False`, `HOST=127.0.0.1`, porta original, `ADMIN_TOKEN` sem default.
  3. Adicione `python-dotenv`/`dotenv` para carregar `.env` em desenvolvimento.
  4. Crie `.env.example` com todas as variáveis (valores de exemplo, nunca reais) e garanta que `.env` está no `.gitignore`.
  5. Substitua os literais no código por leituras de `settings`. Debug, host e porta passam a vir da config.
  6. CORS: as origens vêm de `CORS_ORIGINS` (lista separada por vírgula). O default libera só `http://localhost:3000` e `http://localhost:5173`, para desenvolvimento, nunca `*`. Liste isso em "Mudanças de contrato" se o projeto liberava todas as origens.

**Python — antes**
```python
app.config['SECRET_KEY'] = 'chave-fixa-no-codigo'
CORS(app)
app.run(debug=True, host='0.0.0.0', port=5000)
```
**Python — depois**
```python
# src/config/settings.py
import os
import secrets
from dotenv import load_dotenv

load_dotenv()

def _bool(nome, padrao=False):
    return os.getenv(nome, str(padrao)).strip().lower() in {"1", "true", "yes", "on"}

def _lista(nome, padrao=""):
    return [v.strip() for v in os.getenv(nome, padrao).split(",") if v.strip()]

SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
DEBUG = _bool("DEBUG", False)
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "5000"))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///app.db")   # ORM
DATABASE_PATH = os.getenv("DATABASE_PATH", "app.db")          # driver puro: use um dos dois
CORS_ORIGINS = _lista("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")          # sem default: rotas protegidas bloqueadas
JWT_EXPIRES_MINUTES = int(os.getenv("JWT_EXPIRES_MINUTES", "60"))
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

# src/app.py
app.config.from_object(settings)
CORS(app, origins=settings.CORS_ORIGINS)

# app.py (raiz)
app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
```

**Node — antes**
```js
const config = { dbPass: "senha-fixa-no-codigo", apiKey: "chave-fixa-no-codigo", port: 3000 };
app.listen(config.port);
```
**Node — depois**
```js
// src/config/settings.js
require('dotenv').config();
const crypto = require('crypto');

const lista = (v) => (v || '').split(',').map((s) => s.trim()).filter(Boolean);

module.exports = Object.freeze({
  port: Number(process.env.PORT || 3000),
  host: process.env.HOST || '127.0.0.1',
  dbPath: process.env.DB_PATH || ':memory:',
  secretKey: process.env.SECRET_KEY || crypto.randomBytes(32).toString('hex'),
  jwtExpiresMinutes: Number(process.env.JWT_EXPIRES_MINUTES || 60),
  logLevel: process.env.LOG_LEVEL || 'info',
  dbPass: process.env.DB_PASS || '',
  apiKey: process.env.API_KEY || '',
  adminToken: process.env.ADMIN_TOKEN || null,   // sem default
  corsOrigins: lista(process.env.CORS_ORIGINS || 'http://localhost:3000,http://localhost:5173'),
});

// src/app.js
app.listen(settings.port, settings.host);
```

**`.env.example`**
```dotenv
# Chave para assinar sessões/tokens. Gere com: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=troque-por-um-valor-aleatorio
DEBUG=false
HOST=127.0.0.1
PORT=5000
# Token exigido nas rotas administrativas. Sem ele, essas rotas respondem 401.
ADMIN_TOKEN=
# Origens permitidas no CORS, separadas por vírgula.
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
LOG_LEVEL=INFO
# Validade do token de login, em minutos (se o projeto tiver login com token).
JWT_EXPIRES_MINUTES=60
```

- **Contrato:** o host padrão vira `127.0.0.1`; o CORS passa a aceitar só as origens configuradas (listar se aplicável).
- **Verificação:** os sinais de AP-02 e AP-07 não encontram mais nada fora de `.env.example`; a aplicação sobe sem `.env`; `DEBUG` é `False` por padrão.

---

## PB-03 — Serialização segura e logs sem dados sensíveis

- **Corrige:** AP-03 · **Camada:** `views/serializers`, `services/` (logs), rota de health
- **Passos:**
  1. Crie um serializer por entidade em `views/serializers` com **lista explícita** de campos públicos (whitelist). Nunca devolva `SELECT *` ou `__dict__` direto.
  2. Remova `password`/`senha`/hash de todo `to_dict`/`toJSON` e de todas as respostas.
  3. Endpoints de health/status devolvem só o necessário (status, versão, contagens públicas), nunca segredos, debug, caminho do banco ou ambiente.
  4. Nos logs: nunca registre senha, token ou segredo. Mascare cartão (`**** **** **** 1234`) e, se necessário, email.

**Python — antes**
```python
def to_dict(self):
    return {"id": self.id, "name": self.name, "email": self.email, "password": self.password}

return jsonify({"status": "ok", "secret_key": app.config["SECRET_KEY"], "debug": True, "db_path": "app.db"})
```
**Python — depois**
```python
# src/views/serializers.py
def user(u):
    return {"id": u["id"], "nome": u["nome"], "email": u["email"], "tipo": u["tipo"]}

# src/views/routes.py — health
return jsonify({"status": "ok", "versao": settings.APP_VERSION}), 200
```

**Node — antes**
```js
console.log(`Processando cartão ${cc} na chave ${config.apiKey}`);
```
**Node — depois**
```js
// src/utils/mask.js
const mascararCartao = (numero) => `**** **** **** ${String(numero).slice(-4)}`;

// src/services/paymentService.js
logger.info('Processando pagamento', { cartao: mascararCartao(cc) });
```

- **Contrato:** campos sensíveis somem das respostas (listar cada endpoint afetado).
- **Verificação:** nenhuma resposta do smoke test contém `password`, `senha`, `secret`, número de cartão completo; os sinais de AP-03 em logs não encontram mais nada.

---

## PB-04 — Hash de senha forte com bcrypt

- **Corrige:** AP-04 · **Camada:** `services/` (autenticação ou usuário)
- **Passos:**
  1. Adicione `bcrypt` (Python) / `bcryptjs` (npm, JS puro, sem compilação nativa) às dependências. Se o projeto já usa um hash forte (argon2, scrypt, bcrypt), mantenha-o.
  2. Crie no service de autenticação (ou de usuário) `gerar_hash`/`hashPassword` e `verificar_senha`/`verifyPassword`.
  3. Criação e atualização de usuário sempre gravam o hash. A senha passa a ser **obrigatória** (sem senha padrão).
  4. Login: busque o usuário pelo email e use a verificação do bcrypt. Erro genérico ("credenciais inválidas") tanto para email inexistente quanto para senha errada.
  5. O seed grava senhas já hasheadas. O banco antigo é apagado e recriado (sem migração).

**Python — antes**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
def check_password(self, pwd):
    return self.password == hashlib.md5(pwd.encode()).hexdigest()
```
**Python — depois**
```python
# src/services/auth_service.py
import bcrypt

class AuthService:
    def __init__(self, users):
        self._users = users                     # repository injetado

    def login(self, email, senha):
        user = self._users.buscar_por_email(email)
        if user is None or not self.verificar_senha(senha, user.senha_hash):
            raise UnauthorizedError("Credenciais inválidas")
        return user

    @staticmethod
    def gerar_hash(senha: str) -> str:
        return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verificar_senha(senha: str, senha_hash: str) -> bool:
        return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))
```

**Node — antes**
```js
const weakHash = (pwd) => Buffer.from(pwd).toString('base64');   // reversível
const senha = pwd || "changeme";
```
**Node — depois**
```js
// src/services/authService.js
const bcrypt = require('bcryptjs');
const BCRYPT_ROUNDS = 12;

const hashPassword = (senha) => bcrypt.hash(senha, BCRYPT_ROUNDS);
const verifyPassword = (senha, hash) => bcrypt.compare(senha, hash);
// senha é obrigatória: validada no controller (PB-14), sem default
```

- **Contrato:** requisição sem senha passa a responder 400 em vez de criar com senha padrão (listar).
- **Verificação:** o banco recriado tem hashes começando com `$2b$`/`$2a$`; login com a senha correta funciona e com a senha errada falha.

---

## PB-05 — Middleware de autenticação/autorização

- **Corrige:** AP-05 · **Camada:** `middlewares/auth`, aplicado em `views/routes`
- **Passos:**
  1. Crie o middleware que lê `Authorization: Bearer <token>` e compara com `settings.ADMIN_TOKEN` em **tempo constante**. Sem `ADMIN_TOKEN` configurado → sempre 401.
  2. Aplique às rotas que o usuário decidiu **manter** na pausa da Fase 2. Remova as que ele decidiu **remover**.
  3. Rotas administrativas e destrutivas não decididas individualmente (ex.: relatórios financeiros, exclusão de usuário) também recebem o middleware, e isso entra em "Mudanças de contrato".
  4. Auth falsa (token previsível ou nunca verificado, ex.: prefixo fixo + id): troque por **JWT** assinado com `SECRET_KEY` (HS256) e com expiração (`JWT_EXPIRES_MINUTES`), usando `PyJWT` (Python) ou `jsonwebtoken` (Node). Na verificação, fixe o algoritmo aceito. Só aplique se o projeto já tiver login que devolve token; não crie um login novo.
  5. Aplique `login_required`/`loginRequired` (que verifica o JWT) **somente** às rotas escolhidas pelo usuário em "Escopo do JWT". Login e cadastro continuam públicos.
  6. Escalada de privilégio: rotas públicas ignoram `role`/`tipo` vindo do corpo (sempre `user`). Só rota protegida pode definir papel.

**Python — antes**
```python
@app.route("/internal/purge", methods=["POST"])
def purge():
    ...
return jsonify({"token": "token-" + str(user.id)})
```
**Python — depois**
```python
# src/middlewares/auth.py
import hmac
from functools import wraps
from flask import current_app, g, request
from src.utils.errors import UnauthorizedError

def _token_da_requisicao():
    cabecalho = request.headers.get("Authorization", "")
    return cabecalho[7:].strip() if cabecalho.lower().startswith("bearer ") else ""

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN")
        recebido = _token_da_requisicao()
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            raise UnauthorizedError("Token de administrador ausente ou inválido")
        return fn(*args, **kwargs)
    return wrapper

# src/views/routes.py
@bp.post("/internal/purge")
@admin_required
def purge():
    return jsonify(admin.limpar_dados()), 200        # controller → service → repository

# JWT no login (substitui o token previsível): emitido pela view/controller depois que o AuthService autentica
import jwt
from datetime import datetime, timedelta, timezone

def gerar_token(user_id):
    agora = datetime.now(timezone.utc)
    validade = timedelta(minutes=current_app.config["JWT_EXPIRES_MINUTES"])
    claims = {"sub": str(user_id), "iat": agora, "exp": agora + validade}
    return jwt.encode(claims, current_app.config["SECRET_KEY"], algorithm="HS256")

def verificar_token(token):
    try:
        return jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Token inválido ou expirado")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.user_id = int(verificar_token(_token_da_requisicao())["sub"])
        return fn(*args, **kwargs)
    return wrapper
```

**Node — antes**
```js
app.delete('/api/users/:id', (req, res) => { db.run("DELETE FROM users WHERE id = ?", [req.params.id]); res.send("ok"); });
```
**Node — depois**
```js
// src/middlewares/auth.js
const crypto = require('crypto');
const jwt = require('jsonwebtoken');
const { UnauthorizedError } = require('../utils/errors');

const sha256 = (v) => crypto.createHash('sha256').update(v).digest();   // só para comparar tokens, não para senhas

function adminRequired(settings) {
  return (req, res, next) => {
    const recebido = (req.get('Authorization') || '').replace(/^Bearer\s+/i, '');
    const esperado = settings.adminToken;
    const valido = Boolean(esperado)
      && crypto.timingSafeEqual(sha256(recebido), sha256(esperado));   // mesmo tamanho, tempo constante
    return valido ? next() : next(new UnauthorizedError('Token de administrador ausente ou inválido'));
  };
}

const gerarToken = (userId, settings) =>
  jwt.sign({}, settings.secretKey, { subject: String(userId), algorithm: 'HS256', expiresIn: settings.jwtExpiresMinutes * 60 });

function verificarToken(token, settings) {
  try {
    return jwt.verify(token, settings.secretKey, { algorithms: ['HS256'] });
  } catch {
    throw new UnauthorizedError('Token inválido ou expirado');
  }
}

const loginRequired = (settings) => (req, res, next) => {
  try {
    const token = (req.get('Authorization') || '').replace(/^Bearer\s+/i, '');
    req.userId = Number(verificarToken(token, settings).sub);
    next();
  } catch (err) {
    next(err);
  }
};

module.exports = { adminRequired, loginRequired, gerarToken, verificarToken };

// src/views/routes.js
router.delete('/api/users/:id', adminRequired(settings), asyncHandler(async (req, res) => {
  await users.remove(req.params.id);
  res.status(200).json({ message: 'Usuário removido' });
}));
```

- **Contrato:** rotas protegidas passam a exigir `Authorization: Bearer <ADMIN_TOKEN>` (401 sem ele); formato do token de login muda; rotas removidas deixam de existir (listar cada uma).
- **Verificação:** cada rota protegida responde 401 sem token e funciona com token; tokens no formato antigo, adulterados ou expirados são recusados.

---

## PB-06 — Decompor God Class em camadas MVC

- **Corrige:** AP-06 · **Camada:** todas (etapas 2–9)
- **Passos:**
  1. Faça um inventário do arquivo/classe: para cada função/bloco, anote a responsabilidade (config, conexão/schema, seed, SQL de entidade X, regra de negócio, rota, serialização).
  2. Mapeie cada item para o destino em `mvc-guidelines.md` (seção 3).
  3. Extraia na ordem das etapas: config → banco/seed → models → repositories → services → controllers (por entidade) → `views/routes` + serializers → middlewares → composition root.
  4. Depois que tudo estiver extraído e o boot passar, apague o arquivo original (etapa 10).

**Python — antes** (`models.py` com 4 domínios, SQL e regras)
```python
def criar_order(user_id, itens):
    cursor = get_db().cursor()
    total = 0
    for item in itens:
        p = cursor.execute("SELECT * FROM items WHERE id = " + str(item["item_id"])).fetchone()
        if p["estoque"] < item["quantidade"]:
            return {"erro": "Estoque insuficiente"}
        total += p["preco"] * item["quantidade"]
    cursor.execute("INSERT INTO orders ...")
    ...

def relatorio_mensal():
    ...
    if quantidade > 500: desconto = 0.15
```
**Python — depois**
```
src/models/{item,order}_model.py           → entidades Item e Order, STATUS_VALIDOS
src/repositories/item_repository.py        → ItemRepository.buscar(), .baixar_estoque()       (SQL)
src/repositories/order_repository.py       → OrderRepository.inserir(), .inserir_linha()      (SQL)
src/repositories/relatorio_repository.py   → RelatorioRepository.totais_do_mes()              (SQL agregado)
src/services/order_service.py              → OrderService.criar(): estoque, total, transação  (regras)
src/services/relatorio_service.py          → RelatorioService.mensal(): faixas de desconto    (regras)
src/controllers/order_controller.py        → criar(dados): valida e chama o service
src/views/routes.py                        → POST /orders → order_controller.criar
```

**Node — antes**
```js
class MainService {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  initDb() { this.db.serialize(() => { this.db.run("CREATE TABLE users ..."); /* seed */ }); }
  setupRoutes(app) {
    app.post('/api/booking', (req, res) => { /* validação + regra + 4 INSERTs */ });
    app.get('/api/admin/financial-report', (req, res) => { /* N+1 */ });
  }
}
```
**Node — depois**
```
src/config/database.js          → createDatabase(settings): conexão, schema, seed
src/models/paymentModel.js      → PAYMENT_STATUS
src/repositories/{user,reservation,payment}Repository.js → create(), findByEmail(), remove()...  (SQL)
src/services/bookingService.js  → book(dados): regras + transação
src/services/paymentService.js  → autorizar(valor)
src/services/reportService.js   → financialReport()
src/controllers/bookingController.js, reportController.js → validam e chamam o service
src/views/routes.js             → mapeia as rotas para os controllers
src/app.js                      → injeta repositories → services → controllers + listen
```

- **Contrato:** sem mudança (as rotas são as mesmas).
- **Verificação:** nenhum arquivo cumpre mais o critério de AP-06; boot e smoke test passam.

---

## PB-07 — Mover regra de negócio para services

- **Corrige:** AP-10 · **Camada:** regra e caso de uso → `services/`; consulta → `repositories/`; validação → `controllers/`; HTTP → `views/routes`
- **Passos:**
  1. Identifique, em cada handler, controller ou model, o que é regra de domínio (cálculos, decisões, estados, prazos).
  2. Mova cada regra para um método do service da entidade. Exceção: regra simples, que usa só os campos da própria entidade, fica (ou é **reaproveitada**, se já existir sem uso) como método puro do model.
  3. Mova as consultas para o repository. O controller fica só com: validar a entrada → chamar o service → devolver o resultado.
  4. O handler em `views/routes` fica com: extrair dados da requisição → chamar o controller → serializar → responder.
  5. Camadas fantasmas: apague as cópias da regra espalhadas nas rotas e use o método existente.

**Python — antes**
```python
@document_bp.route("/documents/<int:document_id>", methods=["GET"])
def get_document(document_id):
    document = Document.query.get(document_id)
    data = document.to_dict()
    if document.expires_at and document.expires_at < datetime.utcnow() and document.status not in ("done", "cancelled"):
        data["expired"] = True
    else:
        data["expired"] = False
    return jsonify(data)
```
**Python — depois**
```python
# src/models/document_model.py  (regra simples, reaproveitando is_expired)
class Document(db.Model):
    def is_expired(self, agora):
        return bool(self.expires_at and self.expires_at < agora and self.status not in STATUS_FINAIS)

# src/repositories/document_repository.py
class DocumentRepository:
    def __init__(self, session):
        self._session = session

    def buscar(self, document_id):
        return self._session.get(Document, document_id)

# src/services/document_service.py
class DocumentService:
    def __init__(self, documents):
        self._documents = documents

    def obter(self, document_id):
        document = self._documents.buscar(document_id)
        if document is None:
            raise NotFoundError("Documento não encontrado")
        return document

# src/controllers/document_controller.py
class DocumentController:
    def __init__(self, service):
        self._service = service

    def obter(self, document_id):
        return self._service.obter(document_id)

# src/views/routes.py
@bp.get("/documents/<int:document_id>")
def get_document(document_id):
    return jsonify(serializers.document(documents.obter(document_id))), 200

# src/views/serializers.py
def document(t):
    return {**_campos_document(t), "expired": t.is_expired(utc_agora())}
```

**Node — antes**
```js
app.post('/api/booking', (req, res) => {
  const status = req.body.amount <= 1000 ? "APPROVED" : "REJECTED";
  /* INSERTs ... */
});
```
**Node — depois**
```js
// src/models/paymentModel.js
const PAYMENT_STATUS = Object.freeze({ APPROVED: 'APPROVED', REJECTED: 'REJECTED' });

// src/services/paymentService.js
const LIMITE_APROVACAO = 1000;

class PaymentService {
  autorizar(valor) {
    return valor <= LIMITE_APROVACAO ? PAYMENT_STATUS.APPROVED : PAYMENT_STATUS.REJECTED;
  }
}

// src/services/bookingService.js
class BookingService {
  constructor({ payments, reservations, withTransaction }) {
    Object.assign(this, { payments, reservations, withTransaction });
  }
  async book(dados) {
    const status = this.payments.autorizar(dados.valor);
    /* transação com os INSERTs via repositories (PB-10) */
    return { status };
  }
}

// src/controllers/bookingController.js
class BookingController {
  constructor(service) { this.service = service; }
  create(dados) { return this.service.book(validar(bookingSchema, dados)); }
}
```

- **Contrato:** sem mudança.
- **Verificação:** handlers em `views/routes` têm poucas linhas e nenhum `if` de regra de negócio; controllers só chamam services; cada regra existe em um único método de service (ou do model, se for simples); services podem ser testados sem banco e sem HTTP.

---

## PB-08 — Error handler centralizado e respostas padronizadas

- **Corrige:** AP-08, AP-18, AP-19 · **Camada:** `utils/errors` (exceções) e `middlewares/error_handler` (conversão em HTTP)
- **Passos:**
  1. Crie em `utils/errors` a hierarquia de exceções de domínio (`AppError` com `status`; subclasses `ValidationError` 400, `UnauthorizedError` 401, `NotFoundError` 404, `ConflictError` 409, `BusinessRuleError` 422, ou os status que o projeto já usava).
  2. Registre um handler global: `AppError` → status + mensagem no formato do projeto; qualquer outra exceção → 500 genérico, com detalhes **só no log**.
  3. Remova os `try/except Exception` e `except:` de cada handler, que passam a só lançar exceções.
  4. Node: envolva handlers `async` com `asyncHandler` (Express 4 não captura rejeições), registre o middleware de erro **por último**, e trate `err` de todo callback restante.
  5. Padronize: todas as respostas em JSON, criação com 201, erro nunca com 200.

**Python — antes**
```python
@app.route("/items/<int:id>")
def get_item(id):
    try:
        ...
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

try:
    priority = int(request.args.get("priority"))
except:
    pass
```
**Python — depois**
```python
# src/utils/errors.py
class AppError(Exception):
    status = 500
    def __init__(self, mensagem, detalhes=None):
        super().__init__(mensagem)
        self.mensagem, self.detalhes = mensagem, detalhes

class ValidationError(AppError): status = 400
class UnauthorizedError(AppError): status = 401
class NotFoundError(AppError): status = 404
class ConflictError(AppError): status = 409
class BusinessRuleError(AppError): status = 422

# src/middlewares/error_handler.py
import logging
from flask import jsonify
from werkzeug.exceptions import HTTPException
from src.utils.errors import AppError

logger = logging.getLogger(__name__)

def register_error_handlers(app, chave_erro="erro"):
    @app.errorhandler(AppError)
    def _app_error(e):
        corpo = {chave_erro: e.mensagem}
        if e.detalhes:
            corpo["detalhes"] = e.detalhes
        return jsonify(corpo), e.status

    @app.errorhandler(HTTPException)          # 404, 405, 415... mantêm o status original
    def _http_error(e):
        return jsonify({chave_erro: e.description}), e.code

    @app.errorhandler(Exception)
    def _inesperado(e):
        logger.exception("Erro não tratado")
        return jsonify({chave_erro: "Erro interno do servidor"}), 500
```

**Node — antes**
```js
db.all("SELECT * FROM reservations WHERE event_id = ?", [c.id], (err, reservations) => {
  if (reservations.length === 0) { /* TypeError se err → processo cai */ }
});
app.delete('/api/users/:id', (req, res) => { db.run(sql, [id], (err) => {}); res.send("Usuário deletado"); });
```
**Node — depois**
```js
// src/utils/errors.js
class AppError extends Error {
  constructor(message, status = 500, details) { super(message); this.status = status; this.details = details; }
}
class ValidationError extends AppError { constructor(m, d) { super(m, 400, d); } }
class UnauthorizedError extends AppError { constructor(m) { super(m, 401); } }
class NotFoundError extends AppError { constructor(m) { super(m, 404); } }
class ConflictError extends AppError { constructor(m) { super(m, 409); } }
class BusinessRuleError extends AppError { constructor(m) { super(m, 422); } }

module.exports = { AppError, ValidationError, UnauthorizedError, NotFoundError, ConflictError, BusinessRuleError };

// src/middlewares/errorHandler.js
const logger = require('../utils/logger');
const { AppError } = require('../utils/errors');

const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function errorHandler(err, req, res, next) {   // registrado por último
  if (err instanceof AppError) {
    return res.status(err.status).json({ error: err.message, ...(err.details && { details: err.details }) });
  }
  const status = err.status ?? err.statusCode;   // ex.: JSON malformado no express.json() → 400
  if (status >= 400 && status < 500) return res.status(status).json({ error: 'Requisição inválida' });
  logger.error('Erro não tratado', { message: err.message, stack: err.stack });
  return res.status(500).json({ error: 'Erro interno do servidor' });
}

module.exports = { asyncHandler, errorHandler };

// src/services/userService.js
class UserService {
  constructor({ users }) { this.users = users; }
  async remove(id) {
    const { changes } = await this.users.remove(id);   // erro do banco → rejeição → errorHandler
    if (changes === 0) throw new NotFoundError('Usuário não encontrado');
  }
}

// src/views/routes.js
router.delete('/api/users/:id', asyncHandler(async (req, res) => {
  await users.remove(req.params.id);                   // controller → service
  res.status(200).json({ message: 'Usuário removido' });
}));
```

- **Contrato:** respostas de erro passam a ter formato único; rotas que respondiam texto puro passam a JSON; status corrigidos (listar cada um).
- **Verificação:** nenhuma ocorrência de `except:`/`except Exception` em handlers nem `str(e)` em resposta; um erro forçado devolve 500 genérico **e a aplicação continua no ar**.

---

## PB-09 — Injeção de dependência e conexão por request

- **Corrige:** AP-11, AP-12 · **Camada:** `config/database`, `src/app` (composition root), construtores de repositories, services e controllers
- **Passos:**
  1. Remova conexões, caches e contadores globais de módulo.
  2. Python + driver puro: conexão por request com `flask.g` e `teardown_appcontext`. Python + Flask-SQLAlchemy: `db = SQLAlchemy()` em `config/database`, `db.init_app(app)` no composition root.
  3. Node: crie a conexão no composition root e passe-a aos repositories.
  4. Injete pelo construtor, em cadeia: `ItemRepository(get_db)` → `ItemService(items, transacao)` → `ItemController(service)`. Integrações: `EmailService(smtp_client, settings)`.
  5. Estado realmente necessário (ex.: cache) vira objeto criado no composition root e injetado. Estado sem uso é apagado.

**Python — antes**
```python
db_connection = None

def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("app.db", check_same_thread=False)
    return db_connection
```
**Python — depois**
```python
# src/config/database.py
import sqlite3
from flask import current_app, g

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def close_db(_exc=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()

def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        criar_schema(get_db())
        seed_se_vazio(get_db())
```

**Node — antes**
```js
// utils.js
let cache = {};
let counter = 0;
function saveToCache(key, data) { cache[key] = data; }
module.exports = { cache, counter, saveToCache };
```
**Node — depois**
```js
// src/app.js (composition root)
async function bootstrap() {
  const db = await createDatabase(settings);
  const repositories = { users: new UserRepository(db), payments: new PaymentRepository(db) };
  const withTransaction = createTransactionRunner(db);              // PB-10
  const userService = new UserService({ ...repositories, withTransaction });
  const app = createApp({ users: new UserController(userService), settings });
  app.listen(settings.port, settings.host);
}
// estado global sem leitores é removido; se for necessário, vira objeto criado aqui e injetado
```

- **Contrato:** sem mudança.
- **Verificação:** sem `global` em funções, sem `check_same_thread=False`, sem variáveis de módulo mutáveis exportadas; services podem ser instanciados com repositories falsos, e repositories com um banco de teste.

---

## PB-10 — Transação para operações compostas

- **Corrige:** AP-13 · **Camada:** helper em `config/database`; uso em `services/`
- **Passos:**
  1. Crie um helper de transação (`commit` no sucesso, `rollback` em qualquer erro, relançando a exceção).
  2. No service, envolva todas as escritas do caso de uso no helper.
  3. Repositories nunca fazem `commit`. Toda escrita, mesmo simples, é confirmada pelo service.
  4. Node + `sqlite3` com conexão única: serialize as transações com uma fila, para que duas requisições não intercalem `BEGIN`/`COMMIT`. Escritas avulsas na mesma conexão também passam pela fila.

**Python — antes**
```python
cursor.execute("INSERT INTO orders (user_id, total) VALUES (?, ?)", (uid, total))
order_id = cursor.lastrowid
for item in itens:
    cursor.execute("INSERT INTO order_items ...")
    cursor.execute("UPDATE items SET estoque = estoque - ? WHERE id = ?", (...))
get_db().commit()
```
**Python — depois**
```python
# src/config/database.py
from contextlib import contextmanager

@contextmanager
def transacao():
    db = get_db()
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise

# src/services/order_service.py
class OrderService:
    def __init__(self, orders, items, transacao):
        self._orders, self._items, self._transacao = orders, items, transacao

    def criar(self, user_id, linhas):
        with self._transacao():
            total = 0
            for linha in linhas:
                item = self._items.buscar(linha["item_id"])
                if item is None:
                    raise NotFoundError("Item não encontrado")
                if not self._items.baixar_estoque(item.id, linha["quantidade"]):
                    raise BusinessRuleError("Estoque insuficiente")
                total += item.preco * linha["quantidade"]
            return self._orders.inserir(user_id, total, linhas)

# Flask-SQLAlchemy: o mesmo helper, usando db.session.commit() e db.session.rollback()
```

**Node — antes**
```js
db.run("INSERT INTO reservations ...", [uid, cid], function (err) {
  db.run("INSERT INTO payments ...", [this.lastID, amount, status], function (err) { /* sem rollback */ });
});
```
**Node — depois**
```js
// src/config/database.js
// Criado uma vez no composition root e injetado nos services (a fila não é estado global de módulo).
function createTransactionRunner(db) {
  let fila = Promise.resolve();
  return function withTransaction(trabalho) {
    const execucao = fila.then(async () => {
      await db.run('BEGIN');
      try {
        const resultado = await trabalho(db);
        await db.run('COMMIT');
        return resultado;
      } catch (err) {
        await db.run('ROLLBACK');
        throw err;
      }
    });
    fila = execucao.catch(() => {});   // a fila continua mesmo após falha
    return execucao;
  };
}

// src/services/bookingService.js (dentro de book())
return this.withTransaction(async () => {
  const userId = await this.users.create(dadosUser);
  const reservationId = await this.reservations.create(userId, evento.id);
  await this.payments.create(reservationId, evento.price, status);
  await this.audit.log(`Reserva do evento ${evento.id} por ${userId}`);
  return { reservationId };
});
```

- **Contrato:** sem mudança.
- **Verificação:** forçar erro na última escrita (ex.: violar uma constraint em teste) não deixa registros parciais.

---

## PB-11 — Callbacks → async/await (e guard clauses)

- **Corrige:** AP-14, AP-08 · **Camada:** `config/database` (wrapper), `repositories/`, `services/`
- **Passos:**
  1. Node + `sqlite3`: crie um wrapper com Promises para `run`/`get`/`all` em `config/database`.
  2. Reescreva cada cadeia de callbacks como sequência de `await`. Laços com contador manual viram `for...of` com `await` ou `Promise.all`.
  3. Handlers `async` passam pelo `asyncHandler` (PB-08).
  4. Python (sem callbacks): troque o aninhamento profundo por **guard clauses** (retorno/exceção antecipados).

**Node — antes**
```js
db.get("SELECT * FROM events WHERE id = ?", [cid], (err, event) => {
  if (!event) return res.status(404).send("Evento não encontrado");
  db.get("SELECT * FROM users WHERE email = ?", [email], (err, user) => {
    db.run("INSERT INTO users ...", [nome, email, hash], function (err) {
      db.run("INSERT INTO reservations ...", [this.lastID, cid], function (err) { /* ... */ });
    });
  });
});
```
**Node — depois**
```js
// src/config/database.js
function promisify(raw) {
  return {
    run: (sql, params = []) => new Promise((resolve, reject) =>
      raw.run(sql, params, function onRun(err) { return err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); })),
    get: (sql, params = []) => new Promise((resolve, reject) =>
      raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)))),
    all: (sql, params = []) => new Promise((resolve, reject) =>
      raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)))),
  };
}

// src/services/bookingService.js
const evento = await this.events.findById(dados.eventoId);
if (!evento) throw new NotFoundError('Evento não encontrado');
const user = (await this.users.findByEmail(dados.email)) ?? (await this.users.create(dados));
```

**Python — antes**
```python
def atualizar(document_id, data):
    document = Document.query.get(document_id)
    if document:
        if data:
            if "status" in data:
                if data["status"] in STATUS_VALIDOS:
                    document.status = data["status"]
```
**Python — depois**
```python
# src/services/document_service.py — dados já validados no controller (status inválido → 400)
def atualizar(self, document_id, dados):
    with self._transacao():
        document = self.obter(document_id)          # inexistente → NotFoundError
        if "status" in dados:
            self._validar_transicao(document, dados["status"])   # regra de negócio
            document.status = dados["status"]
    return document
```

- **Contrato:** sem mudança.
- **Verificação:** nenhuma função com 3 ou mais níveis de callback; nenhum contador manual de pendências.

---

## PB-12 — Eliminar N+1 e paginar listagens

- **Corrige:** AP-15, AP-16 · **Camada:** `repositories/` (consultas); agregações com regra → `services/`
- **Passos:**
  1. Substitua "consulta por item" por `JOIN` (SQL) ou eager loading (`joinedload`/`selectinload` no SQLAlchemy; `include`/`populate` em ORMs JS).
  2. Várias contagens viram uma consulta agregada com `GROUP BY`/`CASE`.
  3. Monte a estrutura aninhada (order → itens) em memória a partir das linhas do `JOIN`.
  4. Paginação: aceite `page`/`limit` (ou `offset`), com default que **preserve o contrato** (sem limite, ou limite alto). Se limitar por padrão, liste em "Mudanças de contrato".

**Python — antes**
```python
orders = cursor.execute("SELECT * FROM orders").fetchall()
for p in orders:
    itens = cursor.execute("SELECT * FROM order_items WHERE order_id = " + str(p["id"])).fetchall()
    for i in itens:
        item = cursor.execute("SELECT nome FROM items WHERE id = " + str(i["item_id"])).fetchone()

documents = Document.query.all()
for t in documents:
    user = User.query.get(t.user_id)
```
**Python — depois**
```python
# src/repositories/order_repository.py
SQL_ORDERS = """
    SELECT p.id, p.user_id, p.status, p.total, p.criado_em,
           i.item_id, i.quantidade, i.preco_unitario, pr.nome AS item_nome
    FROM orders p
    LEFT JOIN order_items i ON i.order_id = p.id
    LEFT JOIN items pr ON pr.id = i.item_id
    ORDER BY p.id
"""

def listar(self):
    orders = {}
    for row in self._get_db().execute(SQL_ORDERS):
        order = orders.setdefault(row["id"], {**_cabecalho(row), "itens": []})
        if row["item_id"] is not None:
            order["itens"].append(_item(row))
    return list(orders.values())

# SQLAlchemy
from sqlalchemy.orm import joinedload
documents = db.session.execute(
    db.select(Document).options(joinedload(Document.user), joinedload(Document.category))
).scalars().all()

contagens = dict(db.session.execute(
    db.select(Document.status, db.func.count(Document.id)).group_by(Document.status)
).all())
```

**Node — antes**
```js
db.all("SELECT * FROM events", [], (err, events) => {
  events.forEach((c) => {
    db.all("SELECT * FROM reservations WHERE event_id = ?", [c.id], (err, ens) => {
      ens.forEach((e) => { db.get("SELECT * FROM users WHERE id = ?", [e.user_id] /* ... */); });
    });
  });
});
```
**Node — depois**
```js
// src/repositories/reportRepository.js
const SQL_RELATORIO = `
  SELECT c.id AS event_id, c.title, u.name AS guest, p.amount, p.status
  FROM events c
  LEFT JOIN reservations e ON e.event_id = c.id
  LEFT JOIN users u ON u.id = e.user_id
  LEFT JOIN payments p ON p.reservation_id = e.id
  ORDER BY c.id`;

const linhasDoRelatorio = (db) => db.all(SQL_RELATORIO);

// src/services/reportService.js — a regra do que conta como receita fica no service
async function financialReport(reports) {
  const linhas = await reports.linhasDoRelatorio();
  const porEvento = new Map();
  for (const l of linhas) {
    const evento = porEvento.get(l.event_id) ?? { event: l.title, revenue: 0, guests: [] };
    if (l.guest) {
      evento.guests.push({ guest: l.guest, paid: l.amount ?? 0 });
      if (l.status === PAYMENT_STATUS.APPROVED) evento.revenue += l.amount;
    }
    porEvento.set(l.event_id, evento);
  }
  return [...porEvento.values()];
}
```

- **Contrato:** sem mudança, desde que a estrutura e a ordem da resposta sejam mantidas.
- **Verificação:** o número de consultas por requisição não depende mais do volume de dados; o smoke test devolve a mesma estrutura.

---

## PB-13 — Extrair duplicação

- **Corrige:** AP-17 · **Camada:** onde a lógica pertence (regra → service; consulta → repository; validação → schema no controller; formato → serializer; função pura → `utils/`)
- **Passos:**
  1. Agrupe as cópias e escolha a versão **correta** (se divergirem, a mais restritiva, e registre a diferença).
  2. Extraia para um único lugar, na camada certa.
  3. Substitua todas as cópias por chamadas e apague as cópias.
  4. Funções quase iguais que diferem por um filtro viram uma função com parâmetro opcional.

**Python — antes**
```python
def listar_orders():
    ...  # 30 linhas
def listar_orders_user(user_id):
    ...  # as mesmas 30 linhas + WHERE user_id = ...
```
**Python — depois**
```python
def listar(self, user_id=None):
    sql, params = SQL_ORDERS, ()
    if user_id is not None:
        sql, params = SQL_ORDERS.replace("ORDER BY", "WHERE p.user_id = ? ORDER BY"), (user_id,)
    return self._montar(self._get_db().execute(sql, params))
```

**Node — antes**
```js
res.json(rows.map((r) => ({ id: r.id, name: r.name, email: r.email })));   // repetido em 3 rotas
```
**Node — depois**
```js
// src/views/serializers.js
const user = (u) => ({ id: u.id, name: u.name, email: u.email });
module.exports = { user };

// src/views/routes.js
res.json(rows.map(serializers.user));
```

- **Contrato:** sem mudança. Se a versão unificada for mais restritiva do que uma cópia antiga, liste essa diferença.
- **Verificação:** cada regra/validação/formato existe em um único lugar (`grep` pela condição repetida encontra uma única definição).

---

## PB-14 — Validação de entrada com schema

- **Corrige:** AP-20 · **Camada:** schemas usados pelos `controllers/` (no próprio controller ou em `src/controllers/schemas.*` quando compartilhados)
- **Biblioteca:** use a que o projeto já declara (ex.: `marshmallow`). Se não houver nenhuma, adicione **`marshmallow`** (Python) ou **`zod`** (Node).
- **Passos:**
  1. Para cada rota que lê corpo/query, defina um schema com presença, tipo, faixa e formato.
  2. No controller, valide antes de qualquer outra coisa. Falha → `ValidationError` (400) com os detalhes.
  3. Trate corpo ausente (`None`/`undefined`) como objeto vazio, para que a resposta seja 400 e não 500.
  4. Regras de faixa de negócio (ex.: quantidade ≥ 1) também ficam no schema, e o service as reforça.
  5. Use limites compatíveis com os payloads reais do projeto (`api.http`, README). Validação mais restritiva que quebre esses payloads entra em "Mudanças de contrato".

**Python — antes**
```python
data = request.get_json()
email = data.get("email")            # body vazio → AttributeError → 500
quantidade = item["quantidade"]       # negativa aumenta o estoque
```
**Python — depois**
```python
# src/controllers/schemas.py
from marshmallow import Schema, fields, validate, ValidationError as SchemaError
from src.utils.errors import ValidationError

class OrderItemSchema(Schema):
    item_id = fields.Int(required=True, strict=True)
    quantidade = fields.Int(required=True, strict=True, validate=validate.Range(min=1))

class OrderSchema(Schema):
    user_id = fields.Int(required=True, strict=True)
    itens = fields.List(fields.Nested(OrderItemSchema), required=True, validate=validate.Length(min=1))

class LoginSchema(Schema):
    email = fields.Email(required=True)
    senha = fields.Str(required=True, validate=validate.Length(min=1))

def validar(schema, dados):
    try:
        return schema.load(dados or {})
    except SchemaError as e:
        raise ValidationError("Dados inválidos", detalhes=e.messages)

# src/controllers/auth_controller.py
def login(self, dados):
    dados = validar(LoginSchema(), dados)
    return self._service.login(dados["email"], dados["senha"])
```

**Node — antes**
```js
const { nm, ml, pwd, ev_id } = req.body;   // tudo opcional, sem tipo
```
**Node — depois**
```js
// src/controllers/schemas.js
const { z } = require('zod');
const { ValidationError } = require('../utils/errors');

const bookingSchema = z.object({
  nm: z.string().trim().min(1),
  ml: z.string().email(),
  pwd: z.string().min(1),
  ev_id: z.coerce.number().int().positive(),
});

function validar(schema, dados) {
  const resultado = schema.safeParse(dados ?? {});
  if (!resultado.success) throw new ValidationError('Dados inválidos', resultado.error.flatten().fieldErrors);
  return resultado.data;
}

module.exports = { bookingSchema, validar };
```

- **Contrato:** entradas inválidas passam de 500 (ou sucesso indevido) para 400 (listar os casos relevantes).
- **Verificação:** body vazio, tipo errado e valor fora da faixa devolvem 400 com detalhes; os payloads válidos do smoke test continuam funcionando.

---

## PB-15 — Substituir APIs deprecated

- **Corrige:** AP-21 · **Camada:** onde a API é usada
- **Passos:**
  1. Para cada uso listado na seção "APIs deprecated" do relatório, aplique o equivalente moderno da tabela do catálogo (seção 8).
  2. Centralize helpers quando o uso for espalhado (ex.: `utc_agora()` em `src/utils/datas`).
  3. **Preserve o formato serializado.** Ao trocar `datetime.utcnow()` (ingênuo) por `datetime.now(timezone.utc)` (com fuso), a saída ganha `+00:00`. Se as colunas forem `DateTime` sem fuso, use `datetime.now(timezone.utc).replace(tzinfo=None)` no helper ou ajuste o serializer para manter o formato antigo.
  4. Rode com avisos ligados (`python -W error::DeprecationWarning`, `node --throw-deprecation`) para conferir.

**Python — antes**
```python
document = Document.query.get(document_id)
document.updated_at = datetime.utcnow()
```
**Python — depois**
```python
# src/utils/datas.py
from datetime import datetime, timezone

def utc_agora():
    """UTC sem tzinfo, para manter o formato das colunas DateTime existentes."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

# uso
document = db.session.get(Document, document_id)
document.updated_at = utc_agora()
```

**Node — antes**
```js
const raw = new Buffer(pwd);
const { pathname } = url.parse(req.url);
res.send(404);
```
**Node — depois**
```js
const raw = Buffer.from(pwd);
const { pathname } = new URL(req.url, `http://${req.headers.host}`);
res.sendStatus(404);
```

- **Contrato:** sem mudança (preserve o formato de datas).
- **Verificação:** a aplicação sobe com avisos de deprecated transformados em erro, sem falhar; `grep` pelos usos antigos não encontra mais nada.

---

## PB-16 — Integridade referencial no schema

- **Corrige:** AP-22 · **Camada:** `config/database` (schema) e models do ORM
- **Passos:**
  1. Adicione `FOREIGN KEY ... REFERENCES` em toda coluna `*_id`.
  2. Escolha a ação por tipo de dado: **`ON DELETE CASCADE`** para detalhes que não existem sem o pai (ex.: itens do order); **`ON DELETE RESTRICT`** para registros financeiros/auditoria (ex.: pagamentos, reservas pagas). A exclusão do pai, então, responde 409.
  3. SQLite: execute `PRAGMA foreign_keys = ON` em **toda** conexão.
  4. ORM: `ForeignKey(...)` nas colunas e `relationship(..., cascade=...)` coerente com a escolha.
  5. O banco é recriado pelo seed (sem migração). Garanta que o seed respeita a ordem pai → filho.

**Python — antes**
```sql
CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER, item_id INTEGER, quantidade INTEGER);
```
**Python — depois**
```python
SCHEMA = """
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE RESTRICT,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario REAL NOT NULL
);
"""

# Flask-SQLAlchemy
class Document(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"))
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="SET NULL"))
```

**Node — antes**
```js
db.run("CREATE TABLE payments (id INTEGER PRIMARY KEY, reservation_id INTEGER, amount REAL, status TEXT)");
app.delete('/api/users/:id', removeUser);   // deixa reservas e pagamentos órfãos
```
**Node — depois**
```js
await db.run('PRAGMA foreign_keys = ON');
await db.run(`CREATE TABLE payments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  reservation_id INTEGER NOT NULL REFERENCES reservations(id) ON DELETE RESTRICT,
  amount REAL NOT NULL,
  status TEXT NOT NULL
)`);

// src/services/userService.js
try {
  await this.users.remove(id);
} catch (err) {
  if (err.code === 'SQLITE_CONSTRAINT') throw new ConflictError('Usuário possui reservas/pagamentos vinculados');
  throw err;
}
```

- **Contrato:** exclusões que antes deixavam órfãos podem passar a responder 409 (listar).
- **Verificação:** tentar apagar um pai com filhos protegidos responde 409; não restam linhas órfãs após exclusões em cascata.

---

## PB-17 — Remover código morto, imports e dependências sem uso

- **Corrige:** AP-24, AP-28 · **Camada:** todas · **Etapa:** 10
- **Passos:**
  1. Para cada import/require, confirme o uso no arquivo e remova os não usados.
  2. Para cada função/variável/export, `grep` pelo nome no projeto e remova o que não tem chamadas (depois de confirmar que não é rota nem entry point).
  3. Para cada dependência do manifesto, `grep` pelo import e remova as sem uso. Adicione as importadas e não declaradas.
  4. Fixe as versões (`==` em `requirements.txt`; versão exata ou `^` coerente no `package.json`) e reinstale.

**Python — antes**
```python
import os, sys, json, time, hashlib, math
from utils.helpers import format_date, calculate_percentage   # nunca usados
```
```text
# requirements.txt
flask
requests
```
**Python — depois**
```python
from flask import Blueprint, jsonify, request
```
```text
# requirements.txt
Flask==3.0.0
Flask-SQLAlchemy==3.1.1
bcrypt==4.2.1
python-dotenv==1.0.1
```

**Node — antes**
```js
const { config, formatName, counter } = require('./utils');   // formatName e counter sem uso
const self = this;                                                             // não usado com arrow functions
```
**Node — depois**
```js
const settings = require('./config/settings');
```

- **Contrato:** sem mudança.
- **Verificação:** boot e smoke test passam; `grep` por cada dependência do manifesto encontra pelo menos um import.

---

## PB-18 — Logging no lugar de print/console.log

- **Corrige:** AP-25 · **Camada:** configuração no composition root; `utils/logger` no Node
- **Passos:**
  1. Python: configure o `logging` uma vez no composition root (nível vindo da config) e use `logger = logging.getLogger(__name__)` em cada módulo.
  2. Node: crie `src/utils/logger.js` com níveis, escrevendo em `process.stdout`/`process.stderr`. Ele é o **único** lugar que escreve direto na saída.
  3. Troque cada `print`/`console.log` pelo nível adequado (`info`, `warning`, `error`). Nunca registre dados sensíveis (PB-03).

**Python — antes**
```python
print("Order criado: " + str(order_id))
print("Tentativa de login: " + email)
```
**Python — depois**
```python
# src/app.py
logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

# src/services/order_service.py
logger = logging.getLogger(__name__)
logger.info("Order criado", extra={"order_id": order_id})
logger.info("Tentativa de login")          # sem o email
```

**Node — antes**
```js
console.log("Servidor rodando na porta 3000");
```
**Node — depois**
```js
// src/utils/logger.js
const settings = require('../config/settings');

const NIVEIS = { debug: 10, info: 20, warn: 30, error: 40 };
const minimo = NIVEIS[settings.logLevel] ?? NIVEIS.info;

function escrever(nivel, mensagem, extra) {
  if (NIVEIS[nivel] < minimo) return;
  const linha = JSON.stringify({ time: new Date().toISOString(), level: nivel, message: mensagem, ...extra });
  (nivel === 'error' ? process.stderr : process.stdout).write(`${linha}\n`);
}

module.exports = Object.fromEntries(Object.keys(NIVEIS).map((n) => [n, (m, e) => escrever(n, m, e)]));

// uso
logger.info('Servidor iniciado', { port: settings.port });
```

- **Contrato:** sem mudança.
- **Verificação:** os sinais de AP-25 não encontram mais nada fora de `utils/logger` e de scripts CLI.

---

## PB-19 — Constantes nomeadas

- **Corrige:** AP-26 · **Camada:** constantes da entidade → `models/`; parâmetros de regra → `services/`; parâmetros de ambiente → `config/settings`
- **Passos:**
  1. Liste os literais com significado (limites, faixas, status, categorias, versões).
  2. Constantes que descrevem a entidade (status válidos, limites de um campo) ficam no model. Parâmetros de uma regra de negócio (faixas de desconto, limite de aprovação) ficam no service que a implementa. Valores que mudam por ambiente vão para `settings`.
  3. Se o projeto já tinha as constantes sem uso (ex.: em `utils/helpers`), **mova e reaproveite**, em vez de criar outras.
  4. Substitua todos os literais pelas constantes.

**Python — antes**
```python
if quantidade > 500:
    desconto = 0.15
elif quantidade > 100:
    desconto = 0.05
if status not in ["open", "closed", "archived"]: ...
```
**Python — depois**
```python
# src/services/order_service.py
FAIXAS_DESCONTO = ((500, 0.15), (100, 0.05))   # (quantidade mínima, desconto)

def desconto_por_quantidade(quantidade):
    return next((taxa for minimo, taxa in FAIXAS_DESCONTO if quantidade > minimo), 0.0)

# src/models/order_model.py
STATUS_VALIDOS = ("open", "closed", "archived")
```

**Node — antes**
```js
let status = valor <= 1000 ? "APPROVED" : "REJECTED";
```
**Node — depois**
```js
const PAYMENT_STATUS = Object.freeze({ APPROVED: 'APPROVED', REJECTED: 'REJECTED' });
const LIMITE_APROVACAO = 1000;
const status = valor <= LIMITE_APROVACAO ? PAYMENT_STATUS.APPROVED : PAYMENT_STATUS.REJECTED;
```

- **Contrato:** sem mudança (os valores continuam os mesmos).
- **Verificação:** os sinais de AP-26 só encontram as definições das constantes.

---

## PB-20 — Renomear e simplificar

- **Corrige:** AP-27, AP-29 · **Camada:** todas · **Etapa:** 10
- **Passos:**
  1. Renomeie variáveis, funções e classes **internas** para nomes que descrevam o propósito.
  2. **Campos do contrato da API** (corpo da requisição/resposta) mantêm o nome original. Faça o mapeamento na borda (controller/serializer), a menos que a mudança esteja aprovada.
  3. Simplifique as condicionais: retorne a própria expressão booleana; use `isinstance`, `is None`, `const`/`let`, desestruturação.

**Python — antes**
```python
def is_admin(self):
    if self.role == "admin":
        return True
    else:
        return False

if type(tags) == list: ...
if x == None: ...
```
**Python — depois**
```python
def is_admin(self):
    return self.role == ROLE_ADMIN

if isinstance(tags, list): ...
if x is None: ...
```

**Node — antes**
```js
const n = req.body.nm, e = req.body.ml, p = req.body.pwd, x = req.body.ev_id;
function doIt2(d) { /* ... */ }
```
**Node — depois**
```js
// contrato mantido (nm, ml, pwd, ev_id); nomes internos claros
const { nm: nome, ml: email, pwd: senha, ev_id: eventoId } = validar(bookingSchema, req.body);
function registrarReserva(dados) { /* ... */ }
```

- **Contrato:** sem mudança (os nomes do contrato são preservados).
- **Verificação:** os sinais de AP-27 e AP-29 não encontram mais nada; o smoke test continua enviando os mesmos campos.

---

## PB-21 — Eliminar execução dinâmica de código/comando

- **Corrige:** AP-09 · **Camada:** `services/`
- **Passos:**
  1. `eval`/`exec`/`new Function` com entrada externa: substitua por um parser específico (`json.loads`/`JSON.parse`, `ast.literal_eval` para literais) ou por um mapa de operações permitidas.
  2. Shell: troque `os.system`/`shell=True`/`child_process.exec` por chamadas com **lista de argumentos** (`subprocess.run([...])`, `execFile`) e valide os argumentos.
  3. Desserialização: `yaml.safe_load`, JSON no lugar de `pickle`/`BinaryFormatter`.
  4. Endpoint que executa SQL arbitrário: aplique a decisão do usuário (remover, ou manter protegido por PB-05). Se mantiver, considere trocá-lo por consultas fixas pré-definidas.

**Python — antes**
```python
resultado = eval(request.args["expr"])
os.system("convert " + request.args["arquivo"] + " out.png")
dados = yaml.load(request.data)
```
**Python — depois**
```python
OPERACOES = {"soma": lambda a, b: a + b, "media": lambda a, b: (a + b) / 2}

def calcular(operacao, a, b):
    if operacao not in OPERACOES:
        raise ValidationError("Operação não permitida")
    return OPERACOES[operacao](a, b)

subprocess.run(["convert", caminho_validado, "out.png"], check=True)
dados = yaml.safe_load(request.data)
```

**Node — antes**
```js
const filtro = eval(`(${req.query.filtro})`);
exec(`zip -r backup.zip ${req.body.pasta}`);
```
**Node — depois**
```js
const filtro = JSON.parse(req.query.filtro ?? '{}');
execFile('zip', ['-r', 'backup.zip', pastaValidada], (err) => { /* tratar err */ });
```

- **Contrato:** endpoints removidos/protegidos e entradas que deixam de ser executadas (listar).
- **Verificação:** os sinais de AP-09 não encontram mais nada; entradas maliciosas são rejeitadas com 400.

---

## Verificação geral após aplicar o playbook

- [ ] Cada achado do relatório foi corrigido pelo PB indicado (ou o motivo de não ter sido está no resumo da Fase 3)
- [ ] Nenhum sinal de detecção do catálogo é encontrado no código novo (exceto definições de constantes e `utils/logger`)
- [ ] Apenas as mudanças de contrato aprovadas aparecem na comparação do smoke test
- [ ] A aplicação sobe com o comando original, sem `.env`, com debug desligado
