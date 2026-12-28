# Playbook de refatoração

Selecione apenas transformações ligadas a findings confirmados. Antes de cada incremento, fixe o contrato a preservar e um teste. Exemplos são ilustrativos; adapte APIs e bibliotecas à stack instalada.

## Sequência segura

1. Caracterize o comportamento atual com testes/smoke tests.
2. Extraia configuração e fronteiras sem alterar contratos.
3. Centralize erros e validação.
4. Separe rotas/controllers de regras e persistência.
5. Corrija segurança e atomicidade.
6. Otimize consultas somente com equivalência comprovada.
7. Remova caminhos antigos após testes passarem.

## 1 — SQL concatenado para consulta parametrizada

Antes:

```python
cursor.execute("SELECT * FROM users WHERE email = '" + email + "'")
```

Depois:

```python
cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
```

Valide casos válidos, caracteres especiais e payloads de injeção. Parâmetros protegem valores; nomes de tabela/coluna exigem allowlist.

## 2 — Segredo hardcoded para configuração validada

Antes:

```python
app.config["SECRET_KEY"] = "secret-123"
```

Depois:

```python
secret = os.environ.get("SECRET_KEY")
if not secret:
    raise RuntimeError("SECRET_KEY is required")
app.config["SECRET_KEY"] = secret
```

Não copie o segredo antigo para `.env` versionado. Recomende rotação quando houve exposição.

## 3 — Route pesada para route + controller + service

Antes:

```javascript
app.post('/records', async (req, res) => {
  // valida, aplica regras, persiste e monta a resposta
});
```

Depois:

```javascript
router.post('/records', recordController.create);

async function create(req, res, next) {
  try {
    const result = await recordService.execute(req.body);
    res.status(200).json(result);
  } catch (error) {
    next(error);
  }
}
```

```javascript
async function execute(input) {
  const command = recordSchema.parse(input);
  return unitOfWork.run(() => processRecord(command));
}
```

Mantenha URL, método, status e shape da resposta. O service não recebe `req`/`res`.

## 4 — God Module para componentes por responsabilidade

Antes:

```javascript
class LegacyCoordinator {
  initializeStorage() {}
  registerTransport() {}
  processRecord() {}
  generateSummary() {}
  removeRecord() {}
}
```

Depois:

```javascript
const recordService = new RecordService(recordRepository, externalAdapter);
const recordController = new RecordController(recordService);
registerRecordRoutes(router, recordController);
```

Extraia por fluxo, não por contagem de linhas. Faça um fluxo por incremento e mantenha um composition root explícito.

## 5 — Dependência global para injeção no composition root

Antes:

```python
db_connection = None

def get_records():
    return db_connection.execute("SELECT ...")
```

Depois:

```python
class RecordRepository:
    def __init__(self, connection):
        self.connection = connection

def create_app(config):
    connection = connect(config.database_url)
    records = RecordRepository(connection)
    return build_http_app(records)
```

Use o ciclo de vida nativo do framework para conexões por request quando aplicável.

## 6 — Exceções dispersas para handler central

Antes:

```python
try:
    save(item)
except:
    return jsonify({"error": "Falhou"}), 500
```

Depois:

```python
class ValidationError(Exception):
    pass

@app.errorhandler(ValidationError)
def handle_validation(error):
    return jsonify({"error": str(error)}), 400
```

Capture exceções apenas onde há recuperação ou tradução. Preserve logs internos e não exponha stack trace.

## 7 — Validação duplicada para schema de entrada

Antes:

```javascript
if (!body.ref || !body.qty) return res.status(400).send('Bad Request');
```

Depois:

```javascript
const input = schema.parse({
  reference: body.ref,
  quantity: body.qty
});
```

Se renomear campos internamente, preserve o contrato externo com um mapper. Teste campos ausentes, tipos, limites e extras.

## 8 — N+1 para carregamento em lote

Antes:

```python
parents = find_parents()
for parent in parents:
    parent.children = find_children(parent.id)
```

Depois:

```python
rows = find_parents_with_children()  # JOIN/eager loading
return group_rows_by_parent(rows)
```

Compare quantidade e ordenação dos itens. Meça queries quando a ferramenta permitir; não presuma ganho apenas pela forma do código.

## 9 — Escritas parciais para transação

Antes:

```javascript
const aggregate = await aggregates.create(data);
await relatedRecords.create(aggregate.id, details);
await audit.record(aggregate.id);
```

Depois:

```javascript
return db.transaction(async (tx) => {
  const aggregate = await aggregates.create(data, tx);
  await relatedRecords.create(aggregate.id, details, tx);
  await audit.record(aggregate.id, tx);
  return aggregate;
});
```

Defina se integrações externas exigem outbox/compensação. Teste falha em cada etapa e ausência de estado órfão.

## 10 — Password hash inseguro para algoritmo apropriado

Antes:

```python
account.password = hashlib.md5(password.encode()).hexdigest()
```

Depois:

```python
account.password_hash = password_hasher.hash(password)
password_hasher.verify(account.password_hash, candidate)
```

Use biblioteca madura e parâmetros atuais. Planeje migração no login ou reset; não invalide senhas silenciosamente.

## 11 — API deprecated para equivalente moderno

Antes:

```python
entity = Entity.query.get(entity_id)
```

Depois, quando confirmado para a versão do ORM:

```python
entity = db.session.get(Entity, entity_id)
```

Confirme a versão, semântica, tratamento de `None` e comportamento de cache. Faça upgrades de dependência separadamente quando forem necessários.

## 12 — Logging ad hoc para logging estruturado

Antes:

```javascript
console.log(`Processando ${sensitiveValue} com chave ${apiKey}`);
```

Depois:

```javascript
logger.info('operation_started', {
  operationId,
  adapter,
  correlationId
});
```

Nunca registre segredo, senha, token ou número completo de cartão. Teste redaction e níveis.

## Condições de parada

Pare o incremento quando:

- o teste de caracterização falhar sem causa entendida;
- faltar serviço/configuração essencial para validar;
- a mudança exigir alterar contrato não autorizado;
- surgir migração destrutiva ou rotação de segredo que dependa do usuário;
- o diff ultrapassar o finding e não puder ser separado com segurança.

Registre findings não resolvidos. Não mascare falha de validação para concluir a fase.
