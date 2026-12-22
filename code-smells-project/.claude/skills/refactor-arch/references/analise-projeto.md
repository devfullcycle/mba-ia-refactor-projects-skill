# Análise de projeto

Heurísticas para a Fase 1. Confie primeiro no manifesto, depois nos imports e por último nas extensões. O README pode estar desatualizado: confirme no código.

## Linguagem e framework

| Manifesto | Linguagem | Frameworks (dependência ou import) |
| --- | --- | --- |
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | `flask`, `django`, `fastapi`, `bottle`, `tornado` |
| `package.json` | JavaScript ou TypeScript (há `tsconfig.json` ou `.ts`) | `express`, `fastify`, `koa`, `@nestjs/core`, `@hapi/hapi` |
| `pom.xml`, `build.gradle` | Java ou Kotlin | `spring-boot`, `quarkus`, `micronaut` |
| `go.mod` | Go | `gin-gonic/gin`, `labstack/echo`, `go-chi/chi`, `net/http` |
| `composer.json` | PHP | `laravel/framework`, `symfony/*`, `slim/slim` |
| `Gemfile` | Ruby | `rails`, `sinatra` |
| `*.csproj` | C# | `Microsoft.AspNetCore.*` |

- **Versão:** use a do lockfile quando existir; senão, a do manifesto. Diga `não declarada` se não houver.
- **Sem manifesto:** conte as extensões e leia os imports do ponto de entrada.
- **Mais de um backend no diretório:** liste todos e pergunte qual analisar.

## Ponto de entrada

Procure, nesta ordem: o script de início no manifesto (`scripts.start`, `main`), o comando do README e o arquivo que cria a aplicação e abre a porta. Anote comando, porta e variáveis de ambiente lidas.

## Endpoints

| Estilo | O que procurar |
| --- | --- |
| Decorator ou anotação | `@app.route`, `@bp.route`, `@router.get`, `@GetMapping`, `@Get()` |
| Registro em chamada | `add_url_rule`, `app.get(`, `router.post(`, `r.GET(`, `Route::get` |
| Arquivo de rotas | `urls.py`, `routes.rb`, `routes/web.php` |

Inclua rotas declaradas no entry point e o prefixo com que cada módulo é montado.

## Banco de dados

| Sinal | Conclusão |
| --- | --- |
| Driver: `sqlite3`, `psycopg2`, `pg`, `mysql2`, `pymongo`, `mongoose` | tipo do banco e acesso direto |
| ORM: `sqlalchemy`, `django.db`, `sequelize`, `typeorm`, `prisma`, `hibernate`, `gorm`, `eloquent` | entidades nos modelos |
| `CREATE TABLE`, migrations, `__tablename__`, `@Entity`, `Schema(` | nomes das tabelas ou coleções |
| `:memory:` | banco recriado a cada início |
| Arquivo local (`*.db`, `*.sqlite`) | banco persistente: a refatoração precisa aceitar dados existentes |

## Domínio

Deduza de tabelas, rotas e entidades, não do nome do diretório. Descreva em uma frase: tipo de sistema e entidades principais.

## Arquitetura atual

| Classificação | Sinais |
| --- | --- |
| Monolito em arquivo único | rotas, SQL e regras no mesmo arquivo ou classe |
| Arquivos por tipo, sem camadas reais | existem arquivos com nome de camada, mas as responsabilidades estão misturadas |
| Camadas parciais | há diretórios de camada, mas as rotas ainda têm regra, validação ou consulta |
| MVC ou em camadas | cada camada só faz o seu papel, e as dependências apontam para dentro |

Nome de diretório não prova separação. Abra os arquivos e veja onde estão a consulta, a regra e a resposta HTTP.

## Contagem de arquivos

Conte os arquivos de código escritos para o projeto, inclusive seeds, scripts e módulos vazios de pacote. Não conte testes, dependências instaladas, código gerado, lockfiles, documentação, configuração de ferramentas e `.claude/`.
