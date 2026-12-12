# Guidelines de Arquitetura MVC com Camada de Serviços — Fase 3

Este arquivo define a **arquitetura alvo** da refatoração: as camadas, a responsabilidade de cada uma, as regras de dependência entre elas e a **ordem das etapas** da Fase 3. Vale para qualquer linguagem. As seções 2 e 10 mostram como fica em Python e em Node.js, e para outras stacks use o equivalente idiomático.

## 1. Princípios

1. **Regras de negócio em services.** Controllers são finos (entrada e saída), **services** têm as regras e os casos de uso, **repositories** têm o acesso a dados e **models** representam as entidades. Não use fat models nem fat controllers.
2. **Views = rotas + serialização.** Como as aplicações são APIs JSON, a camada View mapeia HTTP → controller e transforma models em JSON (é aqui que campos sensíveis são removidos).
3. **Dependências apontam para dentro:** `views → controllers → services → repositories → models`. Nenhuma camada importa uma camada "acima" dela.
4. **Injeção de dependência pelo composition root.** O `src/app` cria a configuração, o banco e as integrações, e entrega essas dependências às camadas. Nenhum módulo cria conexões ou clientes externos por conta própria.
5. **Configuração só em `config/`.** Nenhum segredo, caminho de banco, porta, flag de debug ou origem de CORS fica fora de `config/settings`.
6. **Erros centralizados.** Controllers, services e models lançam exceções de domínio, e um único error handler as converte em resposta HTTP.
7. **Comportamento preservado.** Rotas, métodos, status e formato das respostas continuam iguais, exceto as mudanças listadas em "Mudanças de contrato da API" do relatório.

## 2. Estrutura alvo

### Python (Flask e similares)

```
<projeto>/
├── app.py                        # entry point fino: cria o app via src.app e roda (mesmo comando de antes)
├── .env.example                  # variáveis de ambiente documentadas (sem valores reais)
├── requirements.txt
└── src/
    ├── __init__.py
    ├── app.py                    # composition root: create_app() monta config, banco, middlewares e rotas
    ├── config/
    │   ├── __init__.py
    │   ├── settings.py           # lê variáveis de ambiente, com defaults seguros só para desenvolvimento
    │   ├── database.py           # conexão por request / extensão do ORM, schema, PRAGMAs, transação
    │   └── seed.py               # dados iniciais (chamado pelo database.py ou pelo script de seed)
    ├── models/
    │   ├── __init__.py
    │   └── <entidade>_model.py   # entidade: campos, constantes e regras simples sobre os próprios campos
    ├── repositories/
    │   ├── __init__.py
    │   └── <entidade>_repository.py  # acesso a dados: SQL parametrizado ou consultas do ORM
    ├── services/
    │   ├── __init__.py
    │   ├── <entidade>_service.py     # regras de negócio, casos de uso e transações
    │   └── <integracao>_service.py   # integrações externas (email, pagamento), com dependências injetadas
    ├── views/
    │   ├── __init__.py
    │   ├── routes.py             # todas as rotas: método + caminho → função do controller
    │   └── serializers.py        # model → dict/JSON (remove campos sensíveis)
    ├── controllers/
    │   ├── __init__.py
    │   └── <entidade>_controller.py  # valida a entrada, chama o service e devolve o resultado
    ├── middlewares/
    │   ├── __init__.py
    │   ├── error_handler.py      # exceções de domínio → resposta HTTP padronizada
    │   └── auth.py               # verificação de token de admin (rotas protegidas)
    └── utils/                    # código puro e genérico, sem regra de negócio
        ├── __init__.py
        ├── errors.py             # exceções de domínio (AppError e subclasses)
        └── <assunto>.py
```

### Node.js (Express e similares)

```
<projeto>/
├── package.json                  # "start" continua apontando para o mesmo arquivo de antes
├── .env.example
└── src/
    ├── app.js                    # composition root: createApp() + listen quando executado diretamente
    ├── config/
    │   ├── settings.js
    │   ├── database.js
    │   └── seed.js
    ├── models/
    │   └── <entidade>Model.js
    ├── repositories/
    │   └── <entidade>Repository.js
    ├── services/
    │   ├── <entidade>Service.js
    │   └── <integracao>Service.js
    ├── views/
    │   ├── routes.js
    │   └── serializers.js
    ├── controllers/
    │   └── <entidade>Controller.js
    ├── middlewares/
    │   ├── errorHandler.js
    │   └── auth.js
    └── utils/
        ├── errors.js
        ├── logger.js
        └── <assunto>.js
```

**Nomenclatura:** use o nome de entidade que o projeto já usa (ex.: `order`, `cliente`), sem traduzir. Siga a convenção da linguagem: `snake_case` com sufixo `_model`/`_repository`/`_service`/`_controller` em Python e `camelCase` com sufixo `Model`/`Repository`/`Service`/`Controller` em JS/TS. Em outras stacks, siga a convenção idiomática (ex.: `ItemController.java`).

**Frameworks com estrutura própria** (Django, Rails, Laravel, Spring, NestJS, ASP.NET): mantenha as pastas e convenções exigidas pelo framework e aplique as mesmas responsabilidades dentro delas. Em ORMs Active Record, o model continua sendo a classe do ORM, e as consultas ficam no repository.

**Entry point:** o arquivo e o comando de execução originais continuam funcionando. Se o entry original já está dentro de `src/` (ex.: `src/app.js` com `npm start`), ele **é** o composition root. Se está na raiz (ex.: `app.py`), ele vira um arquivo fino que importa `src/app`.

## 3. Responsabilidades por camada

| Camada | DEVE | NÃO DEVE |
|---|---|---|
| **config/** | Ler variáveis de ambiente e expor valores tipados; definir defaults seguros só para desenvolvimento (debug desligado, chave aleatória gerada no boot); criar a conexão/sessão de banco por request ou por app; criar o schema com FKs; executar o seed; oferecer o helper de transação | Ter regras de negócio, rotas ou SQL de domínio |
| **models/** | Representar a entidade (classe do ORM, dataclass ou classe simples); declarar constantes do domínio da entidade (ex.: status válidos); ter **regras simples**: métodos puros que usam só os campos da própria entidade (ex.: `is_expired(agora)`, `is_admin()`) | Consultar o banco; depender de outra entidade, de services ou de repositories; ler `request`/`req`; montar resposta HTTP |
| **repositories/** | Encapsular **todo** o acesso a dados da entidade (SQL parametrizado ou ORM); evitar N+1; converter linhas em models; receber a conexão/sessão por injeção; devolver vazio (`None`/`undefined`) quando não encontrar | Ter regra de negócio; fazer `commit`/`rollback`; decidir status HTTP |
| **services/** | Implementar os **casos de uso** e as **regras de negócio** (cálculo de total, desconto, estoque, transições de status, hash e verificação de senha); coordenar repositories e outros services; **abrir a transação** quando houver escrita; lançar exceções de domínio (`NotFoundError`, `BusinessRuleError`, `ConflictError`); encapsular integrações externas com cliente e credenciais injetados | Escrever SQL ou montar consultas; ler `request`/`req`; montar resposta HTTP; ler variáveis de ambiente; criar conexões |
| **controllers/** | Receber dados já extraídos da requisição; validar presença, tipo e formato (schema); chamar **sempre um service**, inclusive em CRUD simples; devolver o resultado | Chamar repositories; escrever SQL; abrir transação; ter regra de negócio |
| **views/routes** | Declarar cada rota (método + caminho), extrair parâmetros/corpo, aplicar middlewares de rota (ex.: auth), chamar o controller e devolver a resposta com o status correto | Ter lógica, validação de domínio, acesso a banco |
| **views/serializers** | Converter models/linhas em dicts/JSON com os campos públicos e nomes do contrato da API; **omitir** senha, hash e segredos | Consultar banco ou aplicar regra de negócio |
| **middlewares/** | `error_handler`: mapear exceções de domínio para status HTTP e formato de erro do projeto, registrar o erro no log, nunca vazar stack/`str(e)` interno; `auth`: validar token de admin vindo da config | Ter regras de domínio |
| **utils/** | Exceções de domínio (`errors`), logger e funções puras e genéricas (formatar data, validar formato de email/cor, paginação) | Ter regra de negócio, estado ou acesso a banco/HTTP |
| **src/app** (composition root) | Criar o app, carregar a config, inicializar o banco, instanciar repositories, services e controllers injetando as dependências, registrar middlewares, error handler e rotas, configurar CORS e logging | Ter rotas de negócio ou regras |

## 4. Regras de dependência

```
views/routes ──► controllers ──► services ──► repositories ──► models
     │                              │                │
     ├──► views/serializers         ├──► models      └──► conexão/sessão injetada
     └──► middlewares (auth)        └──► outros services (integrações)
src/app ──► todas as camadas (só para montar e injetar)
qualquer camada ──► utils
```

- `services`, `repositories` e `models` nunca importam `controllers`, `views`, `middlewares`, `flask.request` ou `express`.
- `controllers` nunca acessam `repositories`. Todo caso de uso passa por um service, mesmo que ele só repasse a chamada.
- `repositories` nunca chamam services. Um service que precisa de dados de outra entidade usa o repository ou o service dela, sem criar dependência circular entre services.
- `controllers` nunca importam `views`.
- Só `config/settings` lê variáveis de ambiente.
- Integrações (email, pagamento) ficam em `services/<integracao>_service` e recebem credenciais e clientes pelo construtor. O composition root faz essa injeção.

## 5. Injeção de dependência e estado

- **Conexão de banco:** nunca uma conexão global compartilhada entre requisições.
  - SQLite/driver puro: abra uma conexão por request (`flask.g` + `teardown_appcontext`; no Node, uma instância criada no composition root e passada aos repositories, com acesso serializado).
  - ORM com extensão (ex.: Flask-SQLAlchemy): o objeto `db` da extensão pode ficar em `config/database` e ser inicializado com `init_app` no composition root. A sessão já tem escopo de request.
- **Cadeia de injeção:** repositories recebem a conexão/sessão (ou a função que devolve a conexão do request), services recebem repositories, integrações e o helper de transação, e controllers recebem services. Assim, a regra de negócio pode ser testada com repositories falsos, sem banco e sem HTTP.
- **Transações:** só o service abre, com o helper de `config/database`. Repositories nunca confirmam escritas.
- **Estado mutável de módulo é proibido** (caches, contadores, listas acumuladas). Se o estado for necessário, ele vira dependência criada no composition root ou dado persistido.

## 6. Tratamento de erros

- Defina as exceções de domínio em `utils/errors`. O `middlewares/error_handler` só as converte em resposta: `ValidationError` → 400, `UnauthorizedError` → 401, `ForbiddenError` → 403, `NotFoundError` → 404, `ConflictError`/`BusinessRuleError` → 409/422 (use o status que o projeto já usava, se houver). Erros HTTP do próprio framework (404, 405, 415...) mantêm o status original.
- Exceções não previstas → 500, com mensagem genérica na resposta e detalhes só no log.
- **Formato do erro:** mantenha o formato que o projeto já usa (ex.: `{"erro": "..."}` ou `{"error": "..."}`). Padronize as rotas que fugiam desse formato e liste essa mudança em "Mudanças de contrato da API".
- Python: `@app.errorhandler(AppError)` + `@app.errorhandler(Exception)`. Express: middleware `(err, req, res, next)` registrado por último, e handlers `async` envolvidos por um wrapper que repassa o erro a `next`.

## 7. Configuração

- `settings` expõe, no mínimo: `SECRET_KEY`, `DEBUG` (default `False`), `HOST`, `PORT`, caminho/URI do banco, origens de CORS, `ADMIN_TOKEN` (se houver rotas protegidas) e credenciais de integrações.
- **Defaults só para desenvolvimento:** se a variável não existir, use um valor seguro:
  - `SECRET_KEY`: aleatória, gerada no boot;
  - `DEBUG`: `False`;
  - `HOST`: `127.0.0.1` (para expor na rede, defina `HOST=0.0.0.0` no `.env`);
  - `CORS_ORIGINS`: `http://localhost:3000,http://localhost:5173` (nunca `*`);
  - `PORT`: a porta original do projeto, para que o comando de execução e o smoke test continuem funcionando;
  - `ADMIN_TOKEN`: **sem default**. Se não estiver definido, as rotas protegidas **sempre** respondem 401, e o boot registra um aviso no log dizendo que elas estão bloqueadas.
- `.env.example` lista todas as variáveis com descrição e valores de exemplo, nunca valores reais. Carregue `.env` (ex.: `python-dotenv`, `dotenv`) se a dependência for adicionada.

## 8. Ordem das etapas da Fase 3

Siga esta ordem. A nova estrutura é construída **ao lado** do código antigo, que continua sendo a aplicação em execução até a etapa 9. Depois de cada etapa, faça a verificação indicada. Se ela falhar, corrija antes de seguir.

| # | Etapa | O que fazer | Verificação |
|:-:|---|---|---|
| 1 | **Config** | Criar `src/config/settings`, `.env.example`; adicionar e instalar dependências novas aprovadas | Importar o módulo sem erro (`python -c "import src.config.settings"` / `node -e "require('./src/config/settings')"`); app antiga ainda sobe |
| 2 | **Banco** | Criar `src/config/database` (conexão por request, schema com FKs, PRAGMAs, helper de transação) e `src/config/seed` | Importar sem erro; criar o banco num arquivo temporário e conferir as tabelas |
| 3 | **Models** | Criar `src/utils/errors` e `src/models/` com as entidades, constantes e regras simples | Importar sem erro |
| 4 | **Repositories** | Mover todo o acesso a dados para `src/repositories/`, parametrizado e sem N+1 | Importar sem erro; executar uma leitura de cada repository no banco temporário |
| 5 | **Services** | Mover regras de negócio e casos de uso para `src/services/`, com transações; hash de senha forte; integrações com dependências injetadas | Importar sem erro; nenhum SQL e nenhum objeto HTTP na pasta |
| 6 | **Controllers** | Criar `src/controllers/` com validação de entrada e chamada ao service | Importar sem erro; nenhum import de `repositories` |
| 7 | **Views** | Criar `src/views/routes` (todas as rotas originais, com mesmos métodos e caminhos) e `src/views/serializers` | Importar sem erro; conferir que o número de rotas é igual ao mapeado na Fase 1 |
| 8 | **Middlewares** | Criar `error_handler` e `auth`; aplicar `auth` às rotas conforme as decisões sobre endpoints perigosos e escopo do JWT | Importar sem erro |
| 9 | **Composition root e entry point** | Criar `src/app` (create_app/createApp) e transformar o entry original em entry fino. A partir daqui, a aplicação nova é a que roda | **Boot completo** com o comando original + uma requisição a um endpoint de leitura |
| 10 | **Limpeza** | Apagar os arquivos e pastas antigos; remover código morto, imports e dependências sem uso; trocar `print` por logging; extrair constantes; renomear nomes internos ruins; substituir APIs deprecated; apagar o banco local para o seed recriar | Boot completo + requisição; `grep` pelos sinais do catálogo não encontra mais ocorrências |

Depois da etapa 10, faça a validação final do `SKILL.md` (3.3).

## 9. Adaptação ao ponto de partida

Use a categoria definida na Fase 1 (`project-analysis.md`, seção 8):

- **A. Monolito / God Class:** extraia cada responsabilidade do arquivo gigante para a camada correta, seguindo as etapas 1–10. Divida models, repositories, services e controllers por entidade.
- **B. Camadas parciais:** **reaproveite** o que já existe em vez de reescrever. Mova `models/` para `src/models/` (renomeando para o padrão), leve as consultas deles e das rotas para `src/repositories/`, distribua o conteúdo das rotas antigas entre services, controllers e `views/routes`, e use os helpers, constantes e métodos de model que estavam sem uso (ex.: um `is_expired()` no model ou uma lista de status válidos), apagando as cópias duplicadas. `services/` existentes vão para `src/services/`, sem SQL e com as dependências injetadas. `utils/` com funções puras vai para `src/utils/`, e o que for regra de negócio vai para o service, enquanto validação de entrada vai para o controller.
- **C. Camadas completas:** corrija só os achados, sem mover arquivos sem necessidade. Nomes diferentes para a mesma responsabilidade (ex.: `usecases/`, `dao/`) são aceitos.

Scripts auxiliares que já existiam na raiz (ex.: `seed.py`) continuam existindo como atalhos finos que chamam `src/config/seed`.

## 10. Exemplo mínimo (Python/Flask)

```python
# src/models/item_model.py
@dataclass
class Item:
    id: int
    nome: str
    preco: float
    estoque: int

    def tem_estoque(self, quantidade):          # regra simples: só os próprios campos
        return self.estoque >= quantidade

# src/repositories/item_repository.py
class ItemRepository:
    def __init__(self, get_db):                 # função que devolve a conexão do request
        self._get_db = get_db

    def buscar(self, item_id):
        row = self._get_db().execute(
            "SELECT id, nome, preco, estoque FROM items WHERE id = ?", (item_id,)
        ).fetchone()
        return Item(**dict(row)) if row else None

    def baixar_estoque(self, item_id, quantidade):
        cursor = self._get_db().execute(
            "UPDATE items SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, item_id, quantidade),
        )
        return cursor.rowcount == 1

# src/services/item_service.py
class ItemService:
    def __init__(self, items, transacao):
        self._items, self._transacao = items, transacao

    def obter(self, item_id):
        item = self._items.buscar(item_id)
        if item is None:
            raise NotFoundError("Item não encontrado")
        return item

    def retirar(self, item_id, quantidade):     # regra de negócio + transação
        with self._transacao():
            item = self.obter(item_id)
            if not item.tem_estoque(quantidade) or not self._items.baixar_estoque(item_id, quantidade):
                raise BusinessRuleError("Estoque insuficiente")
        return self.obter(item_id)

# src/controllers/item_controller.py
class ItemController:
    def __init__(self, service):
        self._service = service

    def obter(self, item_id):
        return self._service.obter(item_id)

    def retirar(self, item_id, dados):
        dados = validar(RetiradaSchema(), dados)
        return self._service.retirar(item_id, dados["quantidade"])

# src/views/routes.py
def criar_rotas(items):
    bp = Blueprint("api", __name__)

    @bp.get("/items/<int:item_id>")
    def get_item(item_id):
        return jsonify(serializers.item(items.obter(item_id))), 200

    return bp

# src/app.py (composition root)
def create_app():
    app = Flask(__name__)
    app.config.from_object(settings)   # só nomes em MAIÚSCULAS
    database.init_app(app)
    item_service = ItemService(ItemRepository(database.get_db), database.transacao)
    app.register_blueprint(criar_rotas(items=ItemController(item_service)))
    register_error_handlers(app)
    return app

# app.py (raiz, entry fino)
from src.app import create_app
from src.config import settings

app = create_app()

if __name__ == "__main__":
    app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
```

```js
// src/app.js (Node: o entry original é o composition root)
const express = require('express');
const settings = require('./config/settings');
const { createDatabase } = require('./config/database');
const ItemRepository = require('./repositories/itemRepository');
const ItemService = require('./services/itemService');
const ItemController = require('./controllers/itemController');
const buildRoutes = require('./views/routes');
const { errorHandler } = require('./middlewares/errorHandler');
const logger = require('./utils/logger');

function createApp(db) {
  const itemService = new ItemService({ items: new ItemRepository(db) });
  const items = new ItemController(itemService);

  const app = express();
  app.use(express.json());
  app.use(buildRoutes({ items, settings }));   // dependências injetadas
  app.use(errorHandler);                    // sempre por último
  return app;
}

if (require.main === module) {
  createDatabase(settings).then((db) => {
    createApp(db).listen(settings.port, settings.host, () => logger.info(`Servidor na porta ${settings.port}`));
  });
}

module.exports = { createApp };
```

## 11. Checklist da estrutura (Fase 3 do desafio)

- [ ] Estrutura de diretórios segue o padrão MVC da seção 2
- [ ] Configuração extraída para `config/settings` (nenhum valor hardcoded fora dele)
- [ ] Models criados para abstrair os dados (entidades, constantes e regras simples)
- [ ] Repositories concentram todo o acesso a dados, sem regra de negócio nem `commit`
- [ ] Services concentram as regras de negócio e as transações, sem SQL e sem objetos HTTP
- [ ] Views/Routes separadas (`views/routes` + `views/serializers`)
- [ ] Controllers concentram o fluxo entre HTTP e services (validar, delegar, devolver), sem SQL, sem regra de negócio e sem acesso a repositories
- [ ] Error handling centralizado em `middlewares/error_handler`
- [ ] Entry point claro: `src/app` como composition root e o comando original funcionando
