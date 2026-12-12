# Análise de Projeto — Heurísticas da Fase 1

Este arquivo ensina a identificar a stack, o domínio e a arquitetura de **qualquer** projeto backend. Siga a ordem das seções. Sempre confirme cada conclusão com evidência (arquivo e trecho). Se não houver evidência, escreva "não identificado" em vez de supor.

## 1. Ordem de investigação

1. Liste a árvore de arquivos do projeto, respeitando as exclusões do `SKILL.md` (regra 3).
2. Encontre os **arquivos de manifesto** (seção 2) → linguagem e dependências.
3. Leia as dependências → **framework** e versão (seção 3), **banco/ORM** (seção 4).
4. Encontre o **entry point** (seção 5).
5. Mapeie os **endpoints** (seção 6).
6. Extraia **tabelas/entidades** (seção 4) → deduza o **domínio** (seção 7).
7. Classifique a **arquitetura** (seção 8).
8. Conte **arquivos e linhas** (seção 9).

## 2. Linguagem — arquivos de manifesto

| Linguagem | Manifesto / sinais | Onde ver a versão da linguagem |
|---|---|---|
| Python | `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `setup.cfg`; arquivos `*.py` | `pyproject.toml` (`requires-python`), `.python-version`, `runtime.txt` |
| JavaScript | `package.json`; arquivos `*.js`, `*.mjs`, `*.cjs` | `package.json` (`engines.node`), `.nvmrc` |
| TypeScript | `package.json` + `tsconfig.json`; arquivos `*.ts` | `typescript` em `devDependencies` |
| Java | `pom.xml`, `build.gradle`, `build.gradle.kts`; `*.java` | `<java.version>`, `sourceCompatibility` |
| Kotlin | `build.gradle.kts` com plugin `kotlin`; `*.kt` | `jvmToolchain`, `kotlin(...)` |
| Go | `go.mod`; `*.go` | linha `go 1.xx` do `go.mod` |
| Ruby | `Gemfile`, `*.gemspec`; `*.rb` | `.ruby-version`, `ruby '...'` no Gemfile |
| PHP | `composer.json`; `*.php` | `require.php` no `composer.json` |
| C# | `*.csproj`, `*.sln`; `*.cs` | `<TargetFramework>` (ex.: `net8.0`) |

Se houver mais de uma linguagem, a principal é a que contém o entry point e a maioria das linhas de código.

## 3. Framework

Procure o nome do pacote nas dependências **e** confirme pelo import/uso no código.

| Linguagem | Framework | Dependência | Sinal no código |
|---|---|---|---|
| Python | Flask | `Flask` / `flask` | `from flask import Flask`, `Flask(__name__)`, `Blueprint(` |
| Python | Django | `Django` | `settings.py`, `urls.py`, `manage.py`, `INSTALLED_APPS` |
| Python | FastAPI | `fastapi` | `FastAPI()`, `APIRouter(`, decorators `@app.get` |
| JS/TS | Express | `express` | `require('express')` / `import express`, `express()`, `express.Router()` |
| JS/TS | NestJS | `@nestjs/core` | `@Controller(`, `@Module(`, `NestFactory.create` |
| JS/TS | Fastify / Koa | `fastify` / `koa` | `fastify()`, `new Koa()` |
| Java/Kotlin | Spring Boot | `spring-boot-starter-web` | `@SpringBootApplication`, `@RestController` |
| Go | Gin / Echo / Fiber / net/http | `gin-gonic/gin`, `labstack/echo`, `gofiber/fiber` | `gin.Default()`, `echo.New()`, `http.HandleFunc` |
| Ruby | Rails / Sinatra | `rails` / `sinatra` | `config/routes.rb`, `ApplicationController`; `get '/' do` |
| PHP | Laravel / Slim | `laravel/framework` / `slim/slim` | `routes/api.php`, `Route::get(`; `$app->get(` |
| C# | ASP.NET Core | `Microsoft.AspNetCore.*` | `WebApplication.CreateBuilder`, `[ApiController]`, `app.MapGet(` |

**Versão:** use a versão declarada no manifesto exatamente como está (ex.: `Flask==3.1.1` → "Flask 3.1.1"; `"express": "^4.18.2"` → "Express ^4.18.2"). Se o lockfile existir, a versão resolvida pode ser informada entre parênteses.

**Dependências relevantes:** liste as bibliotecas de runtime que importam para a arquitetura (ORM, driver de banco, CORS, validação, auth, HTTP client). Marque as declaradas e **não importadas** em nenhum arquivo como "sem uso" (isso vira achado na Fase 2).

## 4. Banco de dados e tabelas

### 4.1 Tecnologia

| Sinal | Banco / acesso |
|---|---|
| `import sqlite3`, `sqlite3` (npm), `*.db`, `:memory:` | SQLite com driver puro |
| `psycopg2`, `pg`, `postgresql://` | PostgreSQL |
| `pymysql`, `mysql2`, `mysql://` | MySQL/MariaDB |
| `pymongo`, `mongoose`, `mongodb://` | MongoDB |
| `SQLAlchemy`, `Flask-SQLAlchemy`, `db.Model` | ORM SQLAlchemy (descubra o banco pela URI) |
| `django.db.models` | ORM do Django |
| `sequelize`, `typeorm`, `prisma`, `knex` | ORM/query builder Node (banco pela config) |
| `JpaRepository`, `@Entity` | JPA/Hibernate |
| `gorm` | GORM (Go) |
| `ActiveRecord`, `db/schema.rb` | ActiveRecord (Rails) |
| `Eloquent`, `database/migrations` | Eloquent (Laravel) |
| `DbContext`, `DbSet<` | Entity Framework |

Informe também **como** o acesso é feito: driver puro com SQL escrito à mão, query builder ou ORM. Isso influencia os achados (ex.: SQL concatenado só existe com SQL escrito à mão).

### 4.2 Tabelas / entidades

Procure, nesta ordem:
1. `CREATE TABLE <nome>` em strings SQL, scripts `.sql` ou migrations.
2. Classes de modelo do ORM (`class X(db.Model)`, `__tablename__`, `@Entity`, `sequelize.define('x'`, `mongoose.model('X'`).
3. Nomes usados em `INSERT INTO`, `FROM`, `UPDATE` quando não houver schema explícito.

Liste os nomes das tabelas como aparecem no código.

## 5. Entry point e comando de execução

| Stack | Onde procurar |
|---|---|
| Python | arquivo com `if __name__ == "__main__":` e `app.run(...)`; `wsgi.py`/`asgi.py`; `manage.py` |
| Node | `package.json` → `scripts.start` e `main`; arquivo que chama `app.listen(` |
| Java | classe com `public static void main` + `SpringApplication.run` |
| Go | `package main` com `func main()` |
| Ruby / PHP / C# | `config.ru` / `public/index.php` / `Program.cs` |

Registre o **comando de execução atual** (ex.: `python app.py`, `npm start`). A Fase 3 precisa mantê-lo funcionando. Registre também host, porta e flags de debug encontrados.

## 6. Mapeamento de endpoints

Liste **todas** as rotas no formato `MÉTODO /caminho → arquivo:linha (função)`.

| Framework | Como as rotas são declaradas | Atenção a |
|---|---|---|
| Flask | `@app.route('/x', methods=[...])`, `@bp.route`, `@bp.get/post`, `app.add_url_rule` | **prefixo** do `register_blueprint(bp, url_prefix=...)` e do `Blueprint(..., url_prefix=...)`; sem `methods` = só `GET` |
| Django | `urls.py`: `path(...)`, `re_path(...)`, `include(...)` | prefixos vindos de `include` |
| FastAPI | `@app.get/post/...`, `@router.get` | `include_router(router, prefix=...)` |
| Express | `app.get/post/put/patch/delete(...)`, `router.METHOD(...)`, `app.route('/x').get(...)` | **prefixo** de `app.use('/api', router)`; rotas registradas dentro de classes ou funções |
| NestJS | `@Controller('x')` + `@Get()/@Post()` | prefixo global `app.setGlobalPrefix` |
| Spring | `@RequestMapping` na classe + `@GetMapping` etc. | combinação classe + método |
| Go | `r.GET(...)`, `e.GET(...)`, `http.HandleFunc(...)` | grupos `r.Group("/api")` |
| Rails / Laravel | `config/routes.rb` (`resources`) / `Route::get(...)` | rotas geradas por `resources` |
| ASP.NET | `[HttpGet("x")]` + `[Route]`, `app.MapGet(...)` | rota base do controller |

Para cada rota, anote também:
- parâmetros de caminho e de query usados;
- corpo esperado (campos lidos de `request.json`/`req.body`);
- se tem autenticação/autorização;
- se é **destrutiva** (apaga ou reseta dados) ou **perigosa** (executa SQL/código vindo da requisição).

Procure exemplos de payload em `api.http`, `*.http`, coleções Postman, README e testes. Eles serão usados no smoke test.

## 7. Domínio da aplicação

Deduza o domínio a partir de, nesta ordem: README do projeto, nomes das tabelas/entidades, substantivos das rotas e nomes de funções de negócio. Descreva em uma linha, citando as entidades principais.

Exemplos de leitura:
- tabelas `books`, `loans`, `members` → "API de Biblioteca (livros, empréstimos, membros)";
- tabelas `rooms`, `guests`, `bookings` + rota `/availability` → "Reservas de hotel (quartos, hóspedes, reservas) com consulta de disponibilidade";
- modelos `Patient`, `Doctor`, `Appointment` + rotas `/schedule` → "Agendamento médico (pacientes, médicos, consultas)".

## 8. Classificação da arquitetura atual

Escolha **uma** categoria e justifique em uma linha com evidência.

| Categoria | Critérios objetivos |
|---|---|
| **A. Monolito sem camadas / God Class** | Um arquivo ou classe concentra pelo menos 3 destes: conexão/schema do banco, SQL ou consultas, regras de negócio, registro de rotas, configuração. Ou: todo o código cabe em ≤ 4 arquivos, sem pastas de camada. |
| **B. Camadas parciais** | Existem pastas ou arquivos de camada (`models/`, `routes/`, `controllers/`, `services/`, `utils/`), mas **pelo menos uma** destas acontece: rotas contêm regra de negócio ou consultas diretas; uma camada existe mas não é importada/usada; não há config separada; não há tratamento de erro centralizado. |
| **C. MVC / camadas completas** | Models representam as entidades, o acesso a dados está isolado (repositories ou equivalente), services têm as regras de negócio, controllers só validam e delegam, rotas só fazem o mapeamento HTTP, config e error handling são centralizados. |

**Regra importante:** não confie no nome das pastas. Para cada pasta de camada, verifique com busca (`grep`) se os módulos dela são **importados e chamados** por outras camadas. Uma pasta `services/` que ninguém importa não conta como camada.

Formato da linha "Arquitetura" na Fase 1: `<Categoria> — <descrição curta com a evidência>`. Exemplo: `A. Monolito sem camadas — tudo em 4 arquivos; um arquivo mistura SQL e regras de negócio`.

## 9. Contagem de arquivos e linhas

Conte só arquivos-fonte da linguagem principal e dos templates/views, respeitando as exclusões. Exemplo de comando (ajuste as extensões):

```bash
find . -type f \( -name '*.py' -o -name '*.js' -o -name '*.ts' \) \
  -not -path './.git/*' -not -path './.claude/*' -not -path '*/node_modules/*' \
  -not -path '*/venv/*' -not -path '*/.venv/*' -not -path '*/__pycache__/*' \
  | sort | tee /dev/stderr | xargs wc -l | tail -1
```

Informe o número de arquivos e o total de linhas (aproximado com `~`). Inclua scripts como `seed.py` se forem executados pela aplicação.

## 10. Checklist antes de imprimir a Fase 1

- [ ] Linguagem confirmada por manifesto **e** por arquivos-fonte
- [ ] Framework confirmado por dependência **e** por import no código, com a versão do manifesto
- [ ] Banco e forma de acesso identificados; tabelas listadas
- [ ] Domínio descrito com as entidades principais
- [ ] Arquitetura classificada (A/B/C) com evidência, e uso real das camadas verificado
- [ ] Número de arquivos e linhas igual ao resultado do comando de contagem
- [ ] Todos os endpoints mapeados com prefixos aplicados, payloads de exemplo e marcação de rotas perigosas/destrutivas
- [ ] Comando de execução, host, porta e debug registrados
