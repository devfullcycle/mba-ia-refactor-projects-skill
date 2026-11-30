# Playbook de Refatoração Arquitetural

Este playbook fornece padrões concretos de transformação com exemplos **Antes e Depois** para os anti-patterns catalogados. Estes padrões devem ser aplicados na **Fase 3 (Refatoração)** para transformar código legado no padrão MVC.

---

## Regra 0: Aplicação Integral da Recommendation (Ledger)

Os padrões abaixo resolvem o **anti-pattern principal** de cada finding, mas um finding só é encerrado quando **toda** a sua `Recommendation` foi aplicada. Uma Recommendation costuma agrupar vários sub-problemas citados na `Description`; aplicar só o padrão "óbvio" (ex.: extrair a credencial para `config/`) e deixar o resto (ex.: o endpoint destrutivo citado na mesma frase) é a falha mais comum desta fase.

### Como montar o Ledger

1. Copie a `Recommendation` de cada finding.
2. Quebre-a em **ações atômicas**: cada verbo de comando ("extrair", "remover", "proteger", "eliminar", "mascarar", "substituir"), cada item de lista separado por vírgula/`e`/`;` e cada sub-problema citado na `Description` vira uma linha.
3. Para cada linha escreva o **critério de aceite**, sempre em termos observáveis:
   - *Estático*: "a busca por `<literal/padrão>` em todo o código-fonte retorna 0 ocorrências" (inclui aliases, facades de compatibilidade, seeds e arquivos legados que permaneceram no repositório).
   - *Dinâmico*: "`<requisição>` sem credenciais retorna 401/403/404 e o estado do banco não muda".
4. Alternativas ("proteger **ou** eliminar", "remover **ou** restringir") → escolha **uma** e registre qual. A opção escolhida precisa ser implementada por completo (ver Padrão 12). Comentários, docstrings, renomear a função ou trocar a mensagem de retorno **não** são proteção.
5. Só então edite o código, marcando cada ação ao concluí-la.

### Exemplo — finding SEC-002 do `code-smells-project`

> Recommendation: "Extrair todas as credenciais e configurações sensíveis para variáveis de ambiente via módulo desacoplado (`config/settings.py`). Remover dados sensíveis do retorno da rota `/health` e proteger ou eliminar endpoints administrativos destrutivos."

| Ação | Critério de aceite |
|---|---|
| SEC-002.a Extrair credenciais para `config/settings.py` via env | Busca por `minha-chave-super-secreta-123` = 0; `SECRET_KEY` lida de `os.getenv` |
| SEC-002.b Remover dados sensíveis de `/health` | `GET /health` não contém `secret_key`, `db_path`, versões nem caminhos internos |
| SEC-002.c Proteger **ou** eliminar endpoints administrativos destrutivos (`/admin/reset-db`) | Opção escolhida registrada. `POST /admin/reset-db` sem credencial retorna 401/403/404 **e** as tabelas `itens_pedido`, `pedidos`, `produtos`, `usuarios` continuam com os mesmos registros |

Marcar SEC-002 como resolvido cobrindo só `.a` e `.b` é **proibido**.

### Exemplo — finding SEC-003 do `ecommerce-api-legacy`

> Recommendation: "Substituir o algoritmo inseguro por uma biblioteca criptográfica padrão da indústria com salt [...] e eliminar fallbacks de senhas triviais hardcoded."

| Ação | Critério de aceite |
|---|---|
| SEC-003.a Substituir `badCrypto()` por PBKDF2/bcrypt/scrypt com salt | Busca por `badCrypto` = 0 (inclusive aliases de compatibilidade) |
| SEC-003.b Eliminar fallbacks de senhas triviais (`p \|\| "123456"`) | Busca por `\|\| "123456"` / `\|\| '123'` = 0; checkout sem senha **não** cria usuário com senha conhecida (retorna 400 — ver Padrão 13) |
| SEC-003.c Seeds sem senhas triviais em texto puro | Seeds não usam `'123'`/`'123456'` literais; senha de seed vem de env ou é gerada aleatoriamente |

---

## Padrão 1: Eliminação de SQL Injection com Queries Parametrizadas

### Antes (Vulnerável):
```python
# Concatenação de string permite injeção arbitrária de comandos SQL
cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))
cursor.execute("INSERT INTO usuarios (nome, email) VALUES ('" + nome + "', '" + email + "')")
```

### Depois (Seguro):
```python
# Prepared statement com tupla de parâmetros do SQLite
cursor.execute("SELECT * FROM produtos WHERE id = ?", (id,))
cursor.execute("INSERT INTO usuarios (nome, email) VALUES (?, ?)", (nome, email))
```

---

## Padrão 2: Extração de Secrets Hardcoded para Módulo de Configuração

### Antes (Inseguro):
```javascript
// Credenciais críticas expostas no código-fonte
const config = {
    dbPass: "senha_super_secreta_prod_123",
    paymentGatewayKey: "pk_live_1234567890abcdef",
    port: 3000
};
```

### Depois (Seguro):
```javascript
// config/settings.js - leitura segura via variáveis de ambiente com defaults de dev
const config = {
    dbPass: process.env.DB_PASSWORD || "dev_password",
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || "pk_test_default",
    port: parseInt(process.env.PORT, 10) || 3000
};
module.exports = config;
```

---

## Padrão 3: Decomposição de God Class/File em Módulos MVC Coesos

### Antes (Monolítico):
```
// AppManager.js concentrando inicialização de banco, schemas,
// rotas HTTP, callbacks de pagamento, queries SQL e logs em 1 arquivo
class AppManager {
    initDb() { ... }
    setupRoutes(app) {
        app.post('/api/checkout', (req, res) => { ... });
        app.get('/api/admin/financial-report', (req, res) => { ... });
    }
}
```

### Depois (MVC Desacoplado):
```
src/
├── config/config.js           # Configurações de ambiente
├── models/
│   ├── database.js            # Conexão do banco de dados
│   ├── userModel.js           # Métodos de consulta e criação de usuários
│   ├── courseModel.js         # Métodos de consulta de cursos
│   └── paymentModel.js        # Transações de matrículas e pagamentos
├── controllers/
│   ├── checkoutController.js  # Lógica de orquestração do checkout
│   └── reportController.js    # Agregação do relatório financeiro
├── routes/
│   ├── checkoutRoutes.js      # Rotas Express dedicadas a checkout
│   └── reportRoutes.js        # Rotas Express dedicadas a relatórios
└── app.js                     # Composition Root limpo
```

---

## Padrão 4: Remoção de Consultas SQL de Controllers e Otimização de Health Check

### Antes (Controller Acoplado com Consulta Pesada):
```python
# controllers.py executando queries diretamente e fazendo contagens em rota de infraestrutura
def health_check():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) FROM produtos")
    produtos = cursor.fetchone()[0]
    return jsonify({"produtos": produtos, "status": "ok"})
```

### Depois (Camada Isolada com Checagem Atômica):
```python
# models/database.py
def check_connection():
    """Valida conectividade ativa sem sobrecarregar o banco com contagens."""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT 1")
        return cursor.fetchone() is not None
    except Exception:
        return False

# controllers/health_controller.py
from models.database import check_connection

def health_check():
    db_ok = check_connection()
    status_code = 200 if db_ok else 503
    return jsonify({
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "unreachable"
    }), status_code
```

---

## Padrão 5: Hashing Seguro e Ocultação de Senhas na Serialização

### Antes (Inseguro):
```python
# models/user.py
class User(db.Model):
    def set_password(self, pwd):
        self.password = hashlib.md5(pwd.encode()).hexdigest()  # MD5 fraco sem salt

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'password': self.password  # Expondo senha no payload público!
        }
```

### Depois (Seguro):
```python
# models/user.py
import hashlib
import os

class User(db.Model):
    def set_password(self, pwd):
        # Utilizando SHA-256 com salt ou algoritmo de derivação segura
        salt = os.urandom(16).hex()
        hash_val = hashlib.sha256((pwd + salt).encode()).hexdigest()
        self.password = f"{salt}${hash_val}"

    def check_password(self, pwd):
        if not self.password or '$' not in self.password:
            return False
        salt, expected_hash = self.password.split('$', 1)
        actual_hash = hashlib.sha256((pwd + salt).encode()).hexdigest()
        return actual_hash == expected_hash

    def to_dict(self):
        # Senha estritamente excluída da serialização pública
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at)
        }
```

---

## Padrão 6: Resolução do Problema N+1 com JOINs SQL Consolidados

### Antes (N+1 Queries em Loop):
```python
# models.py - 1 query de pedidos + N queries de itens + N*M queries de produtos
pedidos = cursor.execute("SELECT * FROM pedidos").fetchall()
for p in pedidos:
    itens = cursor.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(p["id"])).fetchall()
    for item in itens:
        prod = cursor.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"])).fetchone()
```

### Depois (Consulta Consolidada via JOIN):
```python
# models/pedido_model.py - 1 query única trazendo todos os dados relacionados
query = """
    SELECT 
        p.id AS pedido_id, p.usuario_id, p.status, p.total, p.criado_em,
        ip.id AS item_id, ip.produto_id, ip.quantidade, ip.preco_unitario,
        prod.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido ip ON p.id = ip.pedido_id
    LEFT JOIN produtos prod ON ip.produto_id = prod.id
    ORDER BY p.id
"""
cursor.execute(query)
rows = cursor.fetchall()
# Agrupamento eficiente em memória sem chamadas adicionais de rede/banco
```

---

## Padrão 7: Refatoração de Condicionais Aninhadas com Guard Clauses

### Antes (Alta Complexidade Ciclomática):
```python
def is_overdue(self):
    if self.due_date:
        if self.due_date < datetime.utcnow():
            if self.status != 'done' and self.status != 'cancelled':
                return True
            else:
                return False
        else:
            return False
    else:
        return False
```

### Depois (Guard Clauses Lineares e Limpas):
```python
def is_overdue(self):
    if not self.due_date:
        return False
    now = datetime.now(timezone.utc) if self.due_date.tzinfo else datetime.utcnow()
    return self.due_date < now and self.status not in ('done', 'cancelled')
```

---

## Padrão 8: Centralização de Error Handling e Eliminação de Falhas Silenciosas

### Antes (Exceções Engolidas sem Diagnóstico):
```python
try:
    tasks = Task.query.all()
    # ...
    return jsonify(result), 200
except:
    return jsonify({'error': 'Erro interno'}), 500  # Oculta o erro e o log
```

### Depois (Tratamento Estruturado e Centralizado):
```python
# middlewares/error_handler.py
import logging

def register_error_handlers(app):
    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        logging.exception("Exceção não tratada capturada pelo middleware global: %s", error)
        return jsonify({
            "error": "Ocorreu um erro interno no processamento",
            "tipo": error.__class__.__name__
        }), 500
```

---

## Padrão 9: Atualização de APIs Deprecated

### Antes (Python datetime.utcnow() obsoleto):
```python
from datetime import datetime
created_at = datetime.utcnow()  # Deprecated no Python 3.12+ (gera DeprecationWarning)
```

### Depois (API Moderna com Timezone Aware):
```python
from datetime import datetime, timezone
created_at = datetime.now(timezone.utc)
```

---

## Padrão 10: Roteamento Consistente e Declaração Explícita de Verbos HTTP

### Antes:
```python
@app.route("/")
def index():
    return {"status": "ok"}
```

### Depois:
```python
@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok"}), 200
```

---

## Padrão 11: Validação e Desvinculação Prévia de Registros Dependentes em Entidades Opcionais

### Antes (Deleção em Cascata Destrutiva ou Violação de Integridade):
```python
# models/category.py
# cascade='all, delete-orphan' apaga todas as tarefas do usuário quando a categoria é excluída!
tasks = db.relationship('Task', backref='category', cascade='all, delete-orphan')

# controllers/category_controller.py
def delete_category(cat_id):
    cat = Category.query.get(cat_id)
    db.session.delete(cat)  # Exclusão destrói todas as tarefas vinculadas
    db.session.commit()
```

### Depois (Validação e Desvinculação com SET NULL):
```python
# models/category.py
# Sem cascade destrutivo em entidades de classificação opcional
tasks = db.relationship('Task', backref='category', lazy=True)

# models/task.py
category_id = db.Column(db.Integer, db.ForeignKey('categories.id', ondelete='SET NULL'), nullable=True)

# controllers/category_controller.py
def delete_category(cat_id):
    cat = db.session.get(Category, cat_id)
    if not cat:
        return {'error': 'Categoria não encontrada'}, 404

    # Validação e desvinculação prévia das entidades dependentes
    dependent_tasks = Task.query.filter_by(category_id=cat_id).all()
    if dependent_tasks:
        for task in dependent_tasks:
            task.category_id = None

    db.session.delete(cat)
    db.session.commit()
    return {'message': 'Categoria deletada'}, 200
```


---

## Padrão 12: Proteção ou Eliminação de Endpoints Administrativos Destrutivos

Aplica-se a qualquer rota que apague, trunque, re-semeie ou altere dados em massa (`/admin/reset-db`, `/admin/seed`, `/admin/drop`, `DELETE` em lote, etc.).

### Antes (Destrutivo e Aberto):
```python
@system_bp.route("/admin/reset-db", methods=["POST"])
def reset_database():
    """Reseta dados de desenvolvimento de forma controlada."""  # docstring NÃO é proteção
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM itens_pedido")
    cursor.execute("DELETE FROM pedidos")
    cursor.execute("DELETE FROM produtos")
    cursor.execute("DELETE FROM usuarios")
    db.commit()
    return jsonify({"mensagem": "Banco de dados resetado"}), 200
```

### Depois — Opção A (Eliminar, preferencial quando a rota não faz parte do contrato de negócio):
Remover a rota e a função; o reset de ambiente de desenvolvimento passa a ser um comando offline (ex.: `flask reset-db` / `npm run db:reset`) que não é exposto via HTTP.

### Depois — Opção B (Proteger com guarda real, desabilitada por padrão):
```python
# config/settings.py
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")                       # sem default: ausente = rota inacessível
ENABLE_ADMIN_RESET = os.getenv("ENABLE_ADMIN_RESET", "false").lower() in ("true", "1", "yes")

# middlewares/auth.py
import hmac
from functools import wraps
from flask import current_app, request, jsonify

def require_admin_token(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN")
        provided = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(provided, expected):
            return jsonify({"erro": "Não autorizado", "sucesso": False}), 401
        return view(*args, **kwargs)
    return wrapper

# views/system_routes.py
@system_bp.route("/admin/reset-db", methods=["POST"])
@require_admin_token
def reset_database():
    if not current_app.config.get("ENABLE_ADMIN_RESET"):
        return jsonify({"erro": "Recurso não encontrado"}), 404   # desabilitado por padrão
    return SystemController.reset_database()                     # SQL fica no Model (ARCH-002)
```

```javascript
// Equivalente Express
function requireAdminToken(req, res, next) {
    const expected = config.adminToken;                         // process.env.ADMIN_TOKEN, sem default
    const provided = req.get('X-Admin-Token') || '';
    if (!expected || provided.length !== expected.length ||
        !crypto.timingSafeEqual(Buffer.from(provided), Buffer.from(expected))) {
        return res.status(401).json({ error: 'Não autorizado' });
    }
    next();
}
router.post('/admin/reset-db', requireAdminToken, AdminController.resetDb);
```

### Critérios de aceite (conferidos na re-auditoria)
- A guarda **não** tem segredo default no código (ausência da variável de ambiente = acesso negado).
- `POST` sem header / com token errado → 401/403/404 **e** contagem das tabelas inalterada.
- Comparação de token em tempo constante (`hmac.compare_digest` / `crypto.timingSafeEqual`).
- Nenhuma query SQL direta na rota/controller (delegada ao Model).

---

## Padrão 13: Eliminação de Fallbacks de Senhas e Credenciais Triviais

### Antes (Senha Padrão Previsível):
```javascript
user = await UserModel.create({
    name: username,
    email: email,
    password: password || "123456"   // qualquer conta criada sem senha fica acessível com "123456"
});
```
```python
senha = dados.get("senha") or "123456"
```

### Depois (Senha Obrigatória e Validada na Fronteira):
```javascript
if (!username || !email || !password || !courseId || !cardNumber) {
    return res.status(400).json({ error: 'Campos obrigatórios: username, email, password, courseId, cardNumber' });
}
if (password.length < 8) {
    return res.status(400).json({ error: 'A senha deve ter no mínimo 8 caracteres' });
}
user = await UserModel.create({ name: username, email, password });

// utils/security.js — a função de hash também NÃO pode inventar senha
function hashPassword(password) {
    if (!password) throw new Error('password é obrigatório');
    ...
}
```

### Regras
- Nenhum `|| "<senha>"`, `or "<senha>"`, `?? "<senha>"` ou default de parâmetro com senha literal em controllers, models, utils ou seeds.
- Funções de hash não geram senha silenciosamente para entradas vazias (isso esconde o bug e cria contas inacessíveis/sem dono).
- Seeds de desenvolvimento leem a senha de variável de ambiente ou geram uma aleatória e a imprimem apenas no boot local.
- Aliases legados (`badCrypto = hashPassword`) também são removidos: "eliminar" vale para todo o código-fonte.

---

## Protocolo de Re-auditoria (última etapa obrigatória da Fase 3)

A re-auditoria é **uma auditoria do código final**, não um resumo do que foi feito. Ela é executada com os arquivos reabertos do disco e responde, para cada finding, a duas perguntas: *"cada ação do Ledger está no código?"* e *"o Impact ainda pode acontecer?"*.

### Passo a passo por finding
1. **Ledger** — para cada ação (`<ID>.a`, `<ID>.b`, ...), anotar `✔`/`✘` com evidência `arquivo:linha` do código atual.
2. **Varredura estática do Impact** — buscar em **todo** o código-fonte (excluindo `venv/`, `node_modules/`) os sinais citados na `Description`: literais (`"123456"`, `minha-chave`), rotas (`/admin/reset-db`), funções (`badCrypto`, `DELETE FROM`), padrões (`+ str(`, f-strings em SQL). Registrar o comando e o número de ocorrências restantes.
3. **Reprodução dinâmica do Impact** — quando o Impact descreve algo observável via HTTP ou execução, subir a aplicação e executar o cenário exatamente como descrito. Exemplos:

   | Impact descrito | Reprodução obrigatória | Resultado exigido |
   |---|---|---|
   | "qualquer requisição POST não autenticada apaga todas as tabelas" | Contar registros → `POST /admin/reset-db` sem header → contar de novo | Status 401/403/404 **e** contagens idênticas |
   | "contas criadas com senha padrão trivial" | `POST /api/checkout` sem `password` | Status 400 **e** nenhum usuário novo; login com `"123456"` falha |
   | "SQL Injection / bypass de login" | Login com `' OR '1'='1` | 401 e nenhum dado vazado |
   | "senha exposta na API" | `GET /usuarios`, `GET /users/:id` | Nenhum campo `senha`/`password`/`pass` no JSON |
   | "registros órfãos após exclusão" | Excluir pai → consultar filhos | Nenhum filho órfão |
   | "health check executa COUNT(*)" | Ler o handler e o model chamado | Apenas `SELECT 1` |

4. **Status** — `RESOLVIDO` somente se todas as ações estão `✔` **e** os passos 2 e 3 não reproduzem o Impact. Qualquer outra situação é `PARCIAL` ou `NÃO RESOLVIDO`, e a Fase 3 volta à correção.
5. **Regressão** — após o loop, repetir a validação de boot e os testes de endpoints principais.

### Antipadrões de re-auditoria (proibidos)
- Evidência que cita apenas parte da Recommendation (ex.: SEC-002 com evidência sobre `config/settings.py` e `/health`, sem mencionar `/admin/reset-db`).
- Aceitar docstring/comentário ("de forma controlada", "desativado", "@deprecated") como prova de correção.
- Declarar "removido" sem a busca textual que comprove 0 ocorrências.
- Copiar a evidência da re-auditoria anterior sem reabrir os arquivos.
