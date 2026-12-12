# Guidelines de Arquitetura MVC — Fase 3

Este arquivo define a **arquitetura alvo** da refatoração: as camadas, a responsabilidade de cada uma, as regras de dependência entre elas e a **ordem das etapas** da Fase 3. Vale para qualquer linguagem. As seções 2 e 9 mostram como fica em Python e em Node.js, e para outras stacks use o equivalente idiomático.

## 1. Princípios

1. **Models gordos, controllers finos.** As regras de negócio (cálculos, validações de domínio, estados, regras de estoque/prazo/desconto) ficam nos **models**. Controllers só orquestram o fluxo.
2. **Views = rotas + serialização.** Como as aplicações são APIs JSON, a camada View mapeia HTTP → controller e transforma models em JSON (é aqui que campos sensíveis são removidos).
3. **Dependências apontam para dentro:** `views → controllers → models → config`. Nenhuma camada importa uma camada "acima" dela.
4. **Injeção de dependência pelo composition root.** O `src/app` cria a configuração, o banco e as integrações, e entrega essas dependências às camadas. Nenhum módulo cria conexões ou clientes externos por conta própria.
5. **Configuração só em `config/`.** Nenhum segredo, caminho de banco, porta, flag de debug ou origem de CORS fica fora de `config/settings`.
6. **Erros centralizados.** Controllers e models lançam exceções de domínio, e um único error handler as converte em resposta HTTP.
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
    │   ├── <entidade>_model.py   # acesso a dados + regras de domínio da entidade
    │   └── <integracao>_model.py # integrações externas (email, pagamento), com dependências injetadas
    ├── views/
    │   ├── __init__.py
    │   ├── routes.py             # todas as rotas: método + caminho → função do controller
    │   └── serializers.py        # model → dict/JSON (remove campos sensíveis)
    ├── controllers/
    │   ├── __init__.py
    │   └── <entidade>_controller.py  # fluxo do caso de uso: valida entrada, chama models, devolve dados
    ├── middlewares/
    │   ├── __init__.py
    │   ├── error_handler.py      # exceções de domínio → resposta HTTP padronizada
    │   └── auth.py               # verificação de token de admin (rotas protegidas)
    └── utils/                    # (opcional) funções puras e genéricas, sem regra de negócio
        ├── __init__.py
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
    │   ├── <entidade>Model.js
    │   └── <integracao>Model.js
    ├── views/
    │   ├── routes.js
    │   └── serializers.js
    ├── controllers/
    │   └── <entidade>Controller.js
    ├── middlewares/
    │   ├── errorHandler.js
    │   └── auth.js
    └── utils/
        └── <assunto>.js
```

**Nomenclatura:** use o nome de entidade que o projeto já usa (ex.: `order`, `cliente`), sem traduzir. Siga a convenção da linguagem: `snake_case` com sufixo `_model`/`_controller` em Python e `camelCase` com sufixo `Model`/`Controller` em JS/TS. Em outras stacks, siga a convenção idiomática (ex.: `ItemController.java`).

**Entry point:** o arquivo e o comando de execução originais continuam funcionando. Se o entry original já está dentro de `src/` (ex.: `src/app.js` com `npm start`), ele **é** o composition root. Se está na raiz (ex.: `app.py`), ele vira um arquivo fino que importa `src/app`.

## 3. Responsabilidades por camada

| Camada | DEVE | NÃO DEVE |
|---|---|---|
| **config/** | Ler variáveis de ambiente e expor valores tipados; definir defaults seguros só para desenvolvimento (debug desligado, chave aleatória gerada no boot); criar a conexão/sessão de banco por request ou por app; criar o schema com FKs; executar o seed; oferecer o helper de transação | Ter regras de negócio, rotas ou SQL de domínio |
| **models/** | Encapsular o acesso a dados da entidade (SQL parametrizado ou ORM); implementar as **regras de domínio** (cálculo de total, desconto, estoque, prazo/expired, transições de status, hash/verificação de senha); lançar exceções de domínio (`NotFoundError`, `ValidationError`, `BusinessRuleError`); encapsular integrações externas recebendo cliente e credenciais por injeção | Ler `request`/`req`; montar resposta HTTP; ler variáveis de ambiente diretamente; criar conexões globais |
| **controllers/** | Receber dados já extraídos da requisição; validar formato e presença da entrada (schema/validator); chamar models na ordem do caso de uso; abrir transação quando o caso de uso tem várias escritas; devolver dados (não respostas HTTP prontas, exceto status de sucesso) | Escrever SQL; conter regras de domínio (cálculos, decisões de negócio); conhecer detalhes do framework além do necessário |
| **views/routes** | Declarar cada rota (método + caminho), extrair parâmetros/corpo, aplicar middlewares de rota (ex.: auth), chamar o controller e devolver a resposta com o status correto | Ter lógica, validação de domínio, acesso a banco |
| **views/serializers** | Converter models/linhas em dicts/JSON com os campos públicos e nomes do contrato da API; **omitir** senha, hash e segredos | Consultar banco ou aplicar regra de negócio |
| **middlewares/** | `error_handler`: mapear exceções de domínio para status HTTP e formato de erro do projeto, registrar o erro no log, nunca vazar stack/`str(e)` interno; `auth`: validar token de admin vindo da config | Ter regras de domínio |
| **utils/** | Funções puras e genéricas (formatar data, validar formato de email/cor, paginação) | Ter regra de negócio, estado ou acesso a banco/HTTP |
| **src/app** (composition root) | Criar o app, carregar a config, inicializar o banco, instanciar integrações e injetá-las, registrar middlewares, error handler e rotas, configurar CORS e logging | Ter rotas de negócio ou regras |

## 4. Regras de dependência

```
views/routes ──► controllers ──► models ──► config/database
     │                              │
     ├──► views/serializers         └──► utils
     └──► middlewares (auth)
src/app ──► todas as camadas (só para montar e injetar)
```

- `models` nunca importam `controllers`, `views`, `flask.request` ou `express`.
- `controllers` nunca importam `views`.
- Só `config/settings` lê variáveis de ambiente.
- Integrações (email, pagamento) ficam em `models/<integracao>_model` e recebem credenciais e clientes pelo construtor. O composition root faz essa injeção.

## 5. Injeção de dependência e estado

- **Conexão de banco:** nunca uma conexão global compartilhada entre requisições.
  - SQLite/driver puro: abra uma conexão por request (`flask.g` + `teardown_appcontext`; no Node, uma instância criada no composition root e passada aos models, com acesso serializado).
  - ORM com extensão (ex.: Flask-SQLAlchemy): o objeto `db` da extensão pode ficar em `config/database` e ser inicializado com `init_app` no composition root. A sessão já tem escopo de request.
- **Models com dependências:** recebem a conexão/sessão ou o cliente externo por parâmetro ou construtor, para que testes possam passar um dublê.
- **Estado mutável de módulo é proibido** (caches, contadores, listas acumuladas). Se o estado for necessário, ele vira dependência criada no composition root ou dado persistido.

## 6. Tratamento de erros

- Defina as exceções de domínio em `middlewares/error_handler` (ou em um módulo `errors` importado por ele): `ValidationError` → 400, `UnauthorizedError` → 401, `ForbiddenError` → 403, `NotFoundError` → 404, `ConflictError`/`BusinessRuleError` → 409/422 (use o status que o projeto já usava, se houver). Erros HTTP do próprio framework (404, 405, 415...) mantêm o status original.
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

Siga esta ordem. A nova estrutura é construída **ao lado** do código antigo, que continua sendo a aplicação em execução até a etapa 7. Depois de cada etapa, faça a verificação indicada. Se ela falhar, corrija antes de seguir.

| # | Etapa | O que fazer | Verificação |
|:-:|---|---|---|
| 1 | **Config** | Criar `src/config/settings`, `.env.example`; adicionar e instalar dependências novas aprovadas | Importar o módulo sem erro (`python -c "import src.config.settings"` / `node -e "require('./src/config/settings')"`); app antiga ainda sobe |
| 2 | **Banco** | Criar `src/config/database` (conexão por request, schema com FKs, PRAGMAs, helper de transação) e `src/config/seed` | Importar sem erro; criar o banco num arquivo temporário e conferir as tabelas |
| 3 | **Models** | Mover acesso a dados (parametrizado) e regras de domínio para `src/models/`; hash de senha forte; integrações com dependências injetadas | Importar todos os models sem erro |
| 4 | **Controllers** | Criar `src/controllers/` com o fluxo de cada caso de uso, validação de entrada e transações | Importar sem erro |
| 5 | **Views** | Criar `src/views/routes` (todas as rotas originais, com mesmos métodos e caminhos) e `src/views/serializers` | Importar sem erro; conferir que o número de rotas é igual ao mapeado na Fase 1 |
| 6 | **Middlewares** | Criar `error_handler` e `auth`; aplicar `auth` às rotas conforme as decisões sobre endpoints perigosos e escopo do JWT | Importar sem erro |
| 7 | **Composition root e entry point** | Criar `src/app` (create_app/createApp) e transformar o entry original em entry fino. A partir daqui, a aplicação nova é a que roda | **Boot completo** com o comando original + uma requisição a um endpoint de leitura |
| 8 | **Limpeza** | Apagar os arquivos e pastas antigos; remover código morto, imports e dependências sem uso; trocar `print` por logging; extrair constantes; renomear nomes internos ruins; substituir APIs deprecated; apagar o banco local para o seed recriar | Boot completo + requisição; `grep` pelos sinais do catálogo não encontra mais ocorrências |

Depois da etapa 8, faça a validação final do `SKILL.md` (3.3).

## 9. Adaptação ao ponto de partida

Use a categoria definida na Fase 1 (`project-analysis.md`, seção 8):

- **A. Monolito / God Class:** extraia cada responsabilidade do arquivo gigante para a camada correta, seguindo as etapas 1–8. Divida models e controllers por entidade.
- **B. Camadas parciais:** **reaproveite** o que já existe em vez de reescrever. Mova `models/` para `src/models/` (renomeando para o padrão), transforme o conteúdo das rotas antigas em controllers + `views/routes`, e use os helpers, constantes e métodos de model que estavam sem uso (ex.: um `is_expired()` no model ou uma lista de status válidos), apagando as cópias duplicadas. `services/` com integrações externas vira `models/<integracao>_model`. `utils/` com funções puras vai para `src/utils/`, e o que for regra de negócio vai para o model, enquanto validação de entrada vai para o controller.
- **C. MVC completo:** corrija só os achados, sem mover arquivos sem necessidade.

Scripts auxiliares que já existiam na raiz (ex.: `seed.py`) continuam existindo como atalhos finos que chamam `src/config/seed`.

## 10. Exemplo mínimo (Python/Flask)

```python
# src/models/item_model.py
class ItemModel:
    def __init__(self, db):
        self.db = db

    def buscar(self, item_id):
        row = self.db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise NotFoundError("Item não encontrado")
        return dict(row)

    def baixar_estoque(self, item_id, quantidade):
        item = self.buscar(item_id)
        if quantidade <= 0 or item["estoque"] < quantidade:   # regra de domínio no model
            raise BusinessRuleError("Estoque insuficiente")
        self.db.execute("UPDATE items SET estoque = estoque - ? WHERE id = ?", (quantidade, item_id))

# src/controllers/item_controller.py
def obter_item(db, item_id):
    return ItemModel(db).buscar(item_id)

# src/views/routes.py
bp = Blueprint("api", __name__)

@bp.get("/items/<int:item_id>")
def get_item(item_id):
    item = item_controller.obter_item(get_db(), item_id)
    return jsonify({"dados": serializers.item(item), "sucesso": True}), 200

# src/app.py
def create_app():
    app = Flask(__name__)
    app.config.from_object(settings)   # só nomes em MAIÚSCULAS
    database.init_app(app)
    register_error_handlers(app)
    app.register_blueprint(routes.bp)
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
const buildRoutes = require('./views/routes');
const { errorHandler } = require('./middlewares/errorHandler');
const logger = require('./utils/logger');

function createApp(db) {
  const app = express();
  app.use(express.json());
  app.use(buildRoutes({ db, settings }));   // dependências injetadas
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
- [ ] Models criados para abstrair os dados, com as regras de domínio
- [ ] Views/Routes separadas (`views/routes` + `views/serializers`)
- [ ] Controllers concentram o fluxo da aplicação, sem SQL e sem regra de domínio
- [ ] Error handling centralizado em `middlewares/error_handler`
- [ ] Entry point claro: `src/app` como composition root e o comando original funcionando
