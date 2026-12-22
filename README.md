# Skill refactor-arch: auditoria e refatoração para MVC

Skill do Claude Code que analisa, audita e refatora projetos backend para o padrão MVC, em qualquer stack. Este repositório contém a skill, os três projetos legados do desafio e os testes que comparam cada projeto refatorado com o original.

O enunciado original está no fim deste arquivo, em [Enunciado do desafio](#enunciado-do-desafio).

## Análise Manual

Problemas encontrados pela leitura do código, antes da criação da skill. As linhas se referem ao commit original `6d1ce62`. O código `AP-NN` identifica o anti-pattern correspondente no catálogo da skill.

### Projeto 1: code-smells-project

API de e-commerce em Python/Flask. O código está dividido em arquivos, mas sem camadas: `models.py` reúne SQL, regra de negócio e formatação de todos os domínios.

| Severidade | Problema | Local | Por que é relevante |
| --- | --- | --- | --- |
| CRITICAL | AP-01: SQL montado por concatenação | `models.py:109-111`, `models.py:289-297`, `models.py:47-50` | O login aceita `' OR 1=1 --` como email e autentica sem senha. A mesma falha está em quase todas as consultas. |
| CRITICAL | AP-05: rotas administrativas sem autenticação | `app.py:47-57`, `app.py:59-78` | Qualquer pessoa pode executar SQL arbitrário ou apagar todas as tabelas com um POST. |
| CRITICAL | AP-02: chave secreta no código | `app.py:7` | Quem lê o repositório pode forjar qualquer dado assinado com ela, e trocar a chave exige novo deploy. |
| CRITICAL | AP-04: senhas e chave secreta nas respostas | `models.py:79-86`, `models.py:95-102`, `controllers.py:276-290` | `GET /usuarios` devolve a senha de todos, e `/health` devolve a `secret_key`. |
| CRITICAL | AP-06: senhas em texto puro | `models.py:126-129`, `database.py:75-79` | Um vazamento do banco expõe todas as senhas, muitas vezes reutilizadas em outros serviços. |
| HIGH | AP-08: conexão global compartilhada entre threads | `database.py:4-10` | Requisições simultâneas dividem a mesma transação, e uma pode confirmar dados parciais da outra. |
| HIGH | AP-10: pedido gravado em várias etapas sem rollback | `models.py:148-168` | Uma falha no meio deixa pedido e estoque inconsistentes na conexão, prontos para a próxima confirmação. |
| HIGH | AP-07: regra de negócio fora do lugar | `models.py:256-262`, `controllers.py:208-210` | O desconto fica no acesso a dados, e as notificações ficam no controller. Nenhum dos dois pode ser testado sozinho. |
| MEDIUM | AP-12: consultas N+1 na listagem de pedidos | `models.py:187-199`, `models.py:219-231` | Há uma consulta por pedido e outra por item, então o tempo cresce com o volume de vendas. |
| MEDIUM | AP-14: código duplicado | `models.py:171-201`, `models.py:203-233` | As duas listagens de pedidos são iguais, exceto pelo filtro. Uma correção pode ser feita em só uma delas. |
| MEDIUM | AP-13: validação incompleta na atualização | `controllers.py:81-90` | O PUT aceita nome vazio e categoria inexistente, que o POST recusa. |
| MEDIUM | AP-15: tratamento de erro repetido que expõe a exceção | `controllers.py:10-12`, `controllers.py:21-22` | Cada handler repete o bloco e devolve ao cliente o texto interno do erro. |
| LOW | AP-17: faixas de desconto como magic numbers | `models.py:257-262` | Os limites 10000, 5000 e 1000 não têm nome, e a regra comercial fica escondida. |
| LOW | AP-18: import sem uso e `print` como log | `models.py:2`, `controllers.py:8`, `controllers.py:57` | Não há nível nem formato de log, o que dificulta investigar problemas em produção. |

### Projeto 2: ecommerce-api-legacy

API de cursos em Node.js/Express, com checkout. A classe `AppManager` concentra banco, rotas e regras de negócio.

| Severidade | Problema | Local | Por que é relevante |
| --- | --- | --- | --- |
| CRITICAL | AP-02: credenciais de produção no código | `src/utils.js:1-7` | A senha do banco e a chave do gateway de pagamento ficam expostas a quem acessa o repositório. |
| CRITICAL | AP-04: cartão e chave do gateway no log | `src/AppManager.js:45` | O número completo do cartão é gravado em texto puro a cada checkout. |
| CRITICAL | AP-03: God Class | `src/AppManager.js:4-139` | Uma classe cria o banco, define rotas, cobra e gera relatório. Nada pode ser testado de forma isolada. |
| CRITICAL | AP-06: hash de senha caseiro | `src/utils.js:17-23`, `src/AppManager.js:68` | O resultado repete os 2 primeiros caracteres em base64, então senhas com o mesmo início colidem. Sem senha, usa `123456`. |
| HIGH | AP-10: checkout sem transação e exclusão com órfãos | `src/AppManager.js:50-63`, `src/AppManager.js:131-137` | Se o pagamento falha, a matrícula permanece. A exclusão deixa matrículas sem usuário, como a própria mensagem admite. |
| HIGH | AP-11: relatório financeiro aberto | `src/AppManager.js:80-129` | Qualquer pessoa vê nomes de alunos e valores pagos. |
| HIGH | AP-08: estado global mutável | `src/utils.js:9-15` | O cache cresce sem limite e nunca é lido. |
| MEDIUM | AP-12: consultas N+1 no relatório | `src/AppManager.js:89-127` | Há consultas por curso, matrícula, usuário e pagamento, controladas por contadores manuais. |
| MEDIUM | AP-13: tipos não validados no checkout | `src/AppManager.js:29-35`, `src/AppManager.js:46` | Um `card` numérico lança exceção dentro do callback e derruba o servidor. |
| MEDIUM | AP-15: erros ignorados | `src/AppManager.js:57-60`, `src/AppManager.js:92-93`, `src/AppManager.js:133-136` | A exclusão responde sucesso mesmo quando falha. |
| LOW | AP-17: nomes sem significado | `src/AppManager.js:29-33` | `u`, `e`, `p` e `cc` obrigam o leitor a deduzir cada valor. |
| LOW | AP-18: código morto | `src/utils.js:10`, `src/AppManager.js:2` | `totalRevenue` é exportado e importado, mas nunca usado. |

### Projeto 3: task-manager-api

API de tarefas em Python/Flask. Já tem `models/`, `routes/`, `services/` e `utils/`, mas as rotas concentram validação, regra de negócio e serialização.

| Severidade | Problema | Local | Por que é relevante |
| --- | --- | --- | --- |
| CRITICAL | AP-06: senhas em MD5 sem salt | `models/user.py:27-32` | MD5 é rápido e tem tabelas prontas, então senhas curtas são recuperadas em segundos. |
| CRITICAL | AP-04: hash da senha nas respostas | `models/user.py:16-25`, `routes/user_routes.py:207-211` | Consulta, cadastro, edição e login devolvem o hash ao cliente. |
| CRITICAL | AP-02: credenciais no código | `app.py:13`, `services/notification_service.py:7-10` | A chave secreta e a senha do email ficam no histórico do repositório. |
| HIGH | AP-07: regra de negócio nas rotas | `routes/report_routes.py:12-101`, `routes/task_routes.py:85-154` | A rota calcula, valida, grava e formata. A camada de serviço existe, mas não participa. |
| MEDIUM | AP-12: consultas N+1 | `routes/task_routes.py:41-57`, `routes/report_routes.py:55-61` | A listagem busca usuário e categoria a cada tarefa. |
| MEDIUM | AP-14: cálculo de atraso duplicado | `routes/task_routes.py:30-39`, `routes/task_routes.py:71-80`, `routes/user_routes.py:171-180` | `Task.is_overdue` já faz o mesmo e não é usado. |
| MEDIUM | AP-16: APIs deprecated | `models/task.py:15-16`, `routes/task_routes.py:67` | `datetime.utcnow` está deprecated desde o Python 3.12, e `Query.get` é legado no SQLAlchemy 2. |
| MEDIUM | AP-15: `except` genérico que esconde o erro | `routes/task_routes.py:62-63`, `routes/user_routes.py:130-132` | A falha vira um 500 sem nenhum registro da causa. |
| MEDIUM | AP-13: validação ausente em categorias | `routes/report_routes.py:196-202` | O PUT aceita nome nulo e cor inválida, e falha sem corpo JSON. |
| LOW | AP-17: valores repetidos em vez de constantes | `routes/task_routes.py:96-100`, `routes/task_routes.py:110-114` | `utils/helpers.py` já define esses limites, mas as rotas usam números soltos. |
| LOW | AP-18: imports sem uso | `app.py:7`, `routes/task_routes.py:7`, `utils/helpers.py:3-7` | Escondem as dependências reais de cada módulo. |

## Construção da Skill

A skill está em `.claude/skills/refactor-arch/`, com o mesmo conteúdo nos três projetos.

### Decisões de design

| Arquivo | Conteúdo | Quando é lido |
| --- | --- | --- |
| `SKILL.md` | As 3 fases, as regras que valem sempre e os formatos de saída | Ao invocar |
| `references/analise-projeto.md` | Sinais para reconhecer stack, banco, domínio e arquitetura | Fase 1 |
| `references/catalogo-antipatterns.md` | 18 anti-patterns com sinais de detecção, severidade e casos que não contam | Fase 2 |
| `references/template-relatorio.md` | Formato do relatório | Fase 2 |
| `references/guidelines-mvc.md` | Responsabilidade de cada camada e regras de contrato e segurança | Fases 2 e 3 |
| `references/playbook-refatoracao.md` | 18 transformações com exemplos de antes e depois | Fase 3 |

- **Referências por fase:** o `SKILL.md` controla o fluxo, e cada referência só é carregada quando é usada.
- **Pausa obrigatória:** a Fase 2 termina com a pergunta e encerra o turno. Antes da confirmação, só comandos de leitura são permitidos.
- **Contrato preservado:** rotas, métodos, status e formatos não mudam. As exceções são poucas e estão listadas nas guidelines, como retirar senhas das respostas e exigir token em rotas que executam SQL.
- **Prova por comparação:** antes de alterar o código, a skill registra as respostas da aplicação original em uma cópia temporária. Depois, repete as mesmas chamadas.
- **Falha declarada:** existe um formato próprio para validação que falhou, e a skill não pode anunciar sucesso nesse caso.

### Anti-patterns do catálogo

| Severidade | Anti-patterns | Por que entraram |
| --- | --- | --- |
| CRITICAL | AP-01 injeção, AP-02 credencial hardcoded, AP-03 God Class, AP-04 dado sensível em resposta ou log, AP-05 rota perigosa sem autenticação, AP-06 senha fraca | Permitem invasão ou vazamento, ou impedem qualquer separação em camadas |
| HIGH | AP-07 regra na camada errada, AP-08 estado global, AP-09 acoplamento sem injeção, AP-10 escrita sem transação, AP-11 dado pessoal exposto | Violam MVC e SOLID, corrompem dados ou impedem testes isolados |
| MEDIUM | AP-12 N+1, AP-13 validação incompleta, AP-14 duplicação, AP-15 erro engolido, AP-16 API deprecated | Afetam desempenho e manutenção |
| LOW | AP-17 magic numbers e nomes ruins, AP-18 código morto e log improvisado | Prejudicam a leitura |

A análise manual definiu a lista: todos os problemas encontrados nela têm um código no catálogo. Cada anti-pattern `AP-NN` tem a transformação `T-NN` no playbook. Um problema fora do catálogo é reportado como `AP-00`, para a lista não limitar a auditoria.

### Como a skill é agnóstica de tecnologia

- Os sinais de detecção descrevem comportamentos, como "consulta dentro de um laço", e não funções de um framework.
- A stack é deduzida de manifestos e imports, com sinais para várias linguagens.
- As guidelines definem responsabilidades, e não nomes de pastas. Um projeto que já tem camadas mantém as suas.
- Um teste impede que a skill cite nomes, tabelas ou arquivos dos três projetos.

### Desafios e soluções

| Desafio | Solução |
| --- | --- |
| O primeiro relatório prometia mudanças que as regras de contrato proíbem, como trocar um 500 por 400 | A Fase 2 passou a ler as regras de contrato antes de auditar |
| No projeto 1, a skill saiu do diretório e leu trechos dos testes | Entrou a regra de não sair do projeto. Nos projetos 2 e 3, os testes ficaram fora do repositório até o fim da execução |
| Corrigir uma falha pode quebrar clientes, como exigir login em rotas abertas | A skill mantém o contrato e lista o problema em `Remaining Anti-patterns` |
| Bancos existentes guardam senhas no formato antigo | No projeto 1, a conversão ocorre na subida. No projeto 3, o MD5 é trocado no primeiro login válido |

## Resultados

### Findings por severidade

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Resolvidos | Relatório |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1: code-smells-project | 6 | 7 | 4 | 2 | 19 | 16 | [audit-project-1.md](reports/audit-project-1.md) |
| 2: ecommerce-api-legacy | 5 | 7 | 4 | 2 | 18 | 12 | [audit-project-2.md](reports/audit-project-2.md) |
| 3: task-manager-api | 4 | 5 | 6 | 2 | 17 | 15 | [audit-project-3.md](reports/audit-project-3.md) |

A coluna "Resolvidos" traz a contagem da própria skill no resumo da Fase 3. As mensagens e os comandos de cada execução estão em [reports/execucoes](reports/execucoes), inclusive uma auditoria recusada no projeto 1, que não alterou nenhum arquivo.

**O que continua pendente:** corrigir estes pontos mudaria o contrato ou exigiria uma decisão de negócio.

- **Projeto 1:** dados pessoais e financeiros em rotas abertas, falta de chaves estrangeiras e validações permissivas.
- **Projeto 2:** relatório financeiro e exclusão de usuário sem autenticação, compra com email existente sem conferir a senha e matrículas órfãs após a exclusão. Duas correções são parciais: erros que ainda respondem como antes e uma dependência indireta deprecated.
- **Projeto 3:** rotas abertas, CORS para qualquer origem, token previsível e tipos errados que ainda respondem 500.

### Estrutura antes e depois

**Projeto 1: code-smells-project**

```
Antes                        Depois
app.py                       app.py               entry point
controllers.py               config/              variáveis de ambiente
models.py                    routes/              URLs e métodos
database.py                  controllers/         casos de uso e validação
                             services/            pedidos, relatório e notificações
                             models/              acesso ao banco, esquema e hash de senha
                             middlewares/         token de admin e erros
                             errors.py            exceções da aplicação
```

**Projeto 2: ecommerce-api-legacy**

```
Antes                        Depois
src/app.js                   src/app.js           entry point
src/AppManager.js            src/config/          variáveis de ambiente e logger
src/utils.js                 src/routes/          URLs e métodos
                             src/controllers/     entrada e resposta
                             src/services/        checkout, relatório e hash de senha
                             src/models/          conexão, transação e entidades
                             src/middlewares/     erros
                             src/errors.js        erros de negócio
```

**Projeto 3: task-manager-api**

```
Antes                        Depois
app.py                       app.py               create_app() e entry point
database.py                  database.py
seed.py                      seed.py
models/                      models/              também com as consultas
routes/                      routes/              só URLs, com categorias em arquivo próprio
services/ (sem uso)          services/            cálculo dos relatórios
utils/                       utils/               constantes, validação e exceções
                             config/              variáveis de ambiente
                             controllers/         casos de uso
                             middlewares/         erros
```

### Checklist de validação

| Fase | Item | Projeto 1 | Projeto 2 | Projeto 3 |
| --- | --- | --- | --- | --- |
| 1 | Linguagem detectada corretamente | ✅ Python | ✅ JavaScript | ✅ Python |
| 1 | Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express 4.22.1 | ✅ Flask 3.0.0 |
| 1 | Domínio da aplicação descrito corretamente | ✅ E-commerce | ✅ Cursos com checkout | ✅ Gestão de tarefas |
| 1 | Número de arquivos analisados condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |
| 2 | Relatório segue o template | ✅ | ✅ | ✅ |
| 2 | Cada finding tem arquivo e linhas exatos | ✅ | ✅ | ✅ |
| 2 | Findings ordenados por severidade | ✅ | ✅ | ✅ |
| 2 | Mínimo de 5 findings | ✅ 19 | ✅ 18 | ✅ 17 |
| 2 | Detecção de APIs deprecated incluída | ✅ Nenhuma encontrada | ✅ Dependências indiretas | ✅ `utcnow` e `Query.get` |
| 2 | Skill pausa e pede confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| 3 | Estrutura de diretórios segue padrão MVC | ✅ | ✅ | ✅ |
| 3 | Configuração extraída, sem valores hardcoded | ✅ | ✅ | ✅ |
| 3 | Models abstraem os dados | ✅ | ✅ | ✅ |
| 3 | Views/Routes separadas para roteamento | ✅ | ✅ | ✅ |
| 3 | Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| 3 | Error handling centralizado | ✅ | ✅ | ✅ |
| 3 | Entry point claro | ✅ `app.py` | ✅ `src/app.js` | ✅ `app.py` |
| 3 | Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| 3 | Endpoints originais respondem corretamente | ✅ 19/19 | ✅ 3/3 | ✅ 22/22 |

### Aplicações rodando após a refatoração

Respostas e logs reais, com trechos repetitivos retirados.

**Projeto 1: code-smells-project**

```
$ python app.py
WARNING config.settings: SECRET_KEY não definida; usando valor aleatório para este processo
WARNING config.settings: ADMIN_TOKEN não definido; as rotas /admin respondem 403
 * Debug mode: off
 * Running on http://127.0.0.1:5000

GET /health        200 {"ambiente":"producao","counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","db_path":"loja.db","debug":false,"status":"ok","versao":"1.0.0"}
GET /usuarios/1    200 {"dados":{"criado_em":"2026-12-22 19:42:12","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},"sucesso":true}
POST /admin/query  403 {"erro":"Acesso negado"}
POST /pedidos      201 {"dados":{"pedido_id":1,"total":5999.99},"mensagem":"Pedido criado com sucesso","sucesso":true}
```

**Projeto 2: ecommerce-api-legacy**

```
$ npm start
{"time":"2026-12-22T19:42:12.918Z","level":"info","message":"LMS em execução","port":3000}
{"time":"2026-12-22T19:42:13.026Z","level":"info","message":"checkout concluído","userId":2,"courseId":2,"enrollmentId":2}
{"time":"2026-12-22T19:42:13.028Z","level":"info","message":"pagamento recusado","userId":2,"courseId":2}

POST /api/checkout                200 {"msg":"Sucesso","enrollment_id":2}
POST /api/checkout                400 Pagamento recusado
GET /api/admin/financial-report   200 [{"course":"Clean Architecture","revenue":997,"students":[{"student":"Leonan","paid":997}]},{"course":"Docker","revenue":497,"students":[{"student":"Ana","paid":497}]}]
```

**Projeto 3: task-manager-api**

```
$ python seed.py && python app.py
Seed concluído com sucesso!
  3 usuários
  4 categorias
  10 tasks
WARNING config.settings: SECRET_KEY não definida; usando valor aleatório temporário
 * Debug mode: off
 * Running on http://127.0.0.1:5000

GET /tasks/stats   200 {"cancelled":1,"completion_rate":10.0,"done":1,"in_progress":2,"overdue":2,"pending":6,"total":10}
GET /tasks/999     404 {"error":"Task não encontrada"}
POST /categories   201 {"color":"#000000","created_at":"2026-12-22 19:42:14.003377","description":"","id":5,"name":"Docs"}
```

### Comportamento em stacks diferentes

- **Python/Flask em poucos arquivos:** a skill criou todas as camadas. O maior risco era o SQL concatenado, porque parametrizar as consultas muda a resposta de entradas que antes quebravam a sintaxe.
- **Node.js/Express:** o fluxo com callbacks virou `async/await`. Como o SQLite em memória usa uma única conexão, a skill criou uma fila para que uma requisição não entre na transação de outra.
- **Python/Flask com camadas parciais:** a skill manteve `models/`, `routes/`, `services/` e `utils/`, e acrescentou só o que faltava. Este foi o único projeto com APIs deprecated no próprio código: 38 usos, todos listados no relatório.

### Limites desta validação

- **Projeto 1:** a skill leu trechos dos testes durante a execução, então essa prova não é totalmente independente. Isso não ocorreu nos projetos 2 e 3.
- **Ajustes manuais:** houve quatro no código gerado. No projeto 1, uma revisão independente levou a dois: o total do pedido voltou a ter exatamente o valor do original, e `/admin/query` passou a recusar escritas que copiam a senha para outra coluna. No projeto 2, a validação de `card` e `pwd` foi movida para o controller, para recusar tudo o que não é texto. No projeto 3, um import redundante saiu do `app.py`.
- **SQL livre no projeto 1:** quem tem o token de admin ainda pode contornar a proteção da senha, por exemplo ao renomear a tabela. A defesa principal é o token.
- **Versão da skill:** ela foi corrigida entre as execuções, e a versão final não foi executada de novo nos três projetos.
- **Dependências do projeto 2:** em 22/12/2026, o `npm audit` apontava 6 vulnerabilidades em pacotes indiretos, sendo 1 crítica. Elas não foram corrigidas.
- **Histórico do git:** as credenciais removidas do código continuam nos commits antigos.

## Como Executar

### Pré-requisitos

- [Claude Code](https://code.claude.com/docs) instalado e autenticado
- Python 3.12 ou mais novo
- Node.js 20.17 ou mais novo, com npm
- Portas 3000 e 5000 livres

A validação deste repositório foi feita com Python 3.14 e Node.js 24.

### Executar a skill

Os projetos deste repositório já estão refatorados. Para ver a skill agir no código original, crie uma cópia de trabalho do commit inicial e leve a skill para ela:

```bash
git worktree add --detach ../refactor-arch-original 6d1ce62
for p in code-smells-project ecommerce-api-legacy task-manager-api; do
  mkdir -p ../refactor-arch-original/$p/.claude/skills
  cp -r $p/.claude/skills/refactor-arch ../refactor-arch-original/$p/.claude/skills/
done
mkdir -p ../refactor-arch-original/reports
cd ../refactor-arch-original
```

Depois, rode cada projeto a partir dessa cópia. O argumento é opcional e indica onde salvar o relatório:

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch ../reports/audit-project-1.md"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch ../reports/audit-project-2.md"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch ../reports/audit-project-3.md"
```

A skill mostra o relatório e pergunta se pode continuar. Responda `y` para refatorar ou `n` para encerrar sem mudanças.

### Subir os projetos refatorados

Em cada bloco, comece na raiz do repositório. Os projetos 1 e 3 usam a mesma porta, então suba um de cada vez.

```bash
# Projeto 1, em http://localhost:5000
cd code-smells-project
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

```bash
# Projeto 2, em http://localhost:3000
cd ecommerce-api-legacy
npm install
npm start
```

```bash
# Projeto 3, em http://localhost:5000
cd task-manager-api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py
python app.py
```

Nenhuma variável de ambiente é obrigatória. No projeto 1, as rotas `/admin` só funcionam com `ADMIN_TOKEN` definido e enviado no cabeçalho `X-Admin-Token`. As demais variáveis estão no `.env.example` de cada projeto.

### Validar a refatoração

Na raiz do repositório, com as portas 3000 e 5000 livres:

```bash
python3 -m unittest -v
```

Os testes sobem a versão original e a refatorada de cada projeto, enviam as mesmas requisições e comparam status e corpo. Eles também conferem segurança, estrutura, relatórios e o registro das execuções. A primeira execução precisa de internet para instalar as dependências, e o commit `6d1ce62` precisa estar no histórico local.

---

# Enunciado do desafio

# Criação de Skills — Refatoração Arquitetural Automatizada

Ao longo do curso você aprendeu o que são Skills e como elas permitem que um agente de IA atue como um especialista em tarefas específicas. Agora imagine o seguinte cenário: você herdou 3 projetos legados com problemas de arquitetura, segurança e qualidade de código. Revisar e corrigir tudo manualmente levaria dias.

Neste desafio, você vai criar uma Skill que automatiza esse processo — analisando, auditando e refatorando qualquer projeto para o padrão MVC, independente da tecnologia.

## Objetivo

Você deve entregar uma Skill capaz de:

- Analisar uma codebase detectando linguagem, framework e arquitetura atual
- Identificar anti-patterns e code smells, classificando por severidade com arquivo e linha exatos
- Gerar um relatório de auditoria estruturado com todos os achados
- Refatorar o projeto para o padrão MVC (Model-View-Controller), eliminando os problemas encontrados
- Validar o resultado garantindo que a aplicação continua funcionando após as mudanças

A skill deve ser agnóstica de tecnologia, funcionando com diferentes linguagens e frameworks.

## Contexto

### Definição de Severidades

Para padronizar a sua auditoria e os relatórios gerados pela IA, utilize a seguinte escala de classificação baseada em problemas de MVC e SOLID:

- **CRITICAL:** Falhas graves de arquitetura ou segurança que impedem o funcionamento correto, expõem dados sensíveis (ex: credenciais hardcoded, SQL Injection) ou violam completamente a separação de responsabilidades (ex: "God Class" contendo banco de dados, lógicas complexas e roteamento no mesmo arquivo).
- **HIGH:** Fortes violações do padrão MVC ou princípios SOLID que dificultam muito a manutenção e testes (ex: lógicas de negócio pesadas presas dentro de Controllers, forte acoplamento sem Injeção de Dependência, ou uso de estado global mutável em toda a aplicação).
- **MEDIUM:** Problemas de padronização, duplicação de código ou gargalos de performance moderada (ex: Queries N+1 no banco de dados, uso inadequado de middlewares, validações ausentes nas rotas).
- **LOW:** Melhorias de legibilidade, nomenclatura de variáveis ruins, ou "magic numbers" soltos pelo código.

### Exemplo de Uso no CLI

```bash
# Executar a skill no projeto com problemas
cd code-smells-project
claude "/refactor-arch"
```

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:      Flask 3.1.1
Dependencies:  flask-cors
Domain:        E-commerce API (produtos, pedidos, usuários)
Architecture:  Monolítica — tudo em 4 arquivos, sem separação de camadas
Source files:  4 files analyzed
DB tables:     produtos, usuarios, pedidos, itens_pedido
================================
```

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask
Files:   4 analyzed | ~800 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 2 | LOW: 3

## Findings

### [CRITICAL] God Class / God Method
File: models.py:1-350
Description: Arquivo único contém toda lógica de negócio, queries SQL, validação e formatação para 4 domínios diferentes.
Impact: Impossível testar em isolamento, qualquer mudança afeta tudo.
Recommendation: Separar em models e controllers por domínio.

### [CRITICAL] Hardcoded Credentials
File: app.py:8
Description: SECRET_KEY hardcoded como 'minha-chave-super-secreta-123'
...

================================
Total: 14 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
> y
```

```
[... refatoração executada ...]

================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
src/
├── config/settings.py
├── models/
│   ├── produto_model.py
│   └── usuario_model.py
├── views/
│   └── routes.py
├── controllers/
│   ├── produto_controller.py
│   └── pedido_controller.py
├── middlewares/error_handler.py
└── app.py (composition root)

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Zero anti-patterns remaining
================================
```

## Tecnologias obrigatórias

- **Ferramenta:** uma das três opções abaixo (não são aceitas outras ferramentas):
  - Claude Code
  - Gemini CLI
  - OpenAI Codex
- **Recurso:** Custom Skills (ou o equivalente na ferramenta escolhida)
- **Formato dos arquivos de referência:** Markdown
- **Projetos-alvo:** Python/Flask (2 projetos) e Node.js/Express (1 projeto) (fornecidos no repositório base)

> **Nota sobre a ferramenta:** Os exemplos deste documento usam o Claude Code (`.claude/skills/`) como referência, pois é a ferramenta utilizada no curso. Se você optar por Gemini CLI ou Codex, adapte o nome da pasta e o comando de invocação conforme a convenção dela — o conceito de skill e a estrutura interna (SKILL.md + arquivos de referência) permanecem os mesmos.

## Requisitos

### 1. Análise Manual dos Projetos

Antes de criar a skill, você deve entender os problemas que ela vai resolver.

**Tarefas:**

- Analisar o projeto `code-smells-project/` (Python/Flask — API de E-commerce)
- Analisar o projeto `ecommerce-api-legacy/` (Node.js/Express — LMS API com fluxo de checkout)
- Analisar o projeto `task-manager-api/` (Python/Flask — API de Task Manager)

Para cada projeto, identificar e documentar no mínimo 5 problemas, incluindo pelo menos:

- 1 de severidade CRITICAL ou HIGH
- 2 de severidade MEDIUM
- 2 de severidade LOW

Documentar os achados na seção "Análise Manual" do seu `README.md`

> **Dica:** Não precisa encontrar todos os problemas — foque nos que têm maior impacto arquitetural. Use os projetos como insumo para entender quais padrões sua skill precisa detectar.

> **Por que 3 projetos?** Dois são Python/Flask (com níveis de organização diferentes) e um é Node.js/Express. Sua skill precisa funcionar nos 3 para provar que é verdadeiramente agnóstica de tecnologia — lidando tanto com código completamente desestruturado quanto com projetos que já possuem alguma separação de camadas.

### 2. Criação da Skill

Agora que você conhece os problemas, crie uma skill que os detecte, gere um relatório de auditoria e corrija automaticamente.

**Tarefas:**

Criar a skill dentro do projeto `code-smells-project/` e implementar o SKILL.md com 3 fases sequenciais:

- **Fase 1 — Análise:** Detectar stack, mapear arquitetura atual, imprimir resumo
- **Fase 2 — Auditoria:** Cruzar código contra catálogo de anti-patterns, gerar relatório, pedir confirmação
- **Fase 3 — Refatoração:** Reestruturar para o padrão MVC, validar que funciona

Criar arquivos de referência em Markdown que forneçam à skill o conhecimento necessário para executar as 3 fases. Os arquivos devem cobrir **obrigatoriamente** as seguintes áreas de conhecimento:

| Área de conhecimento | O que deve conter |
|---|---|
| Análise de projeto | Heurísticas para detecção de linguagem, framework, banco de dados e mapeamento de arquitetura |
| Catálogo de anti-patterns | Anti-patterns com sinais de detecção e classificação de severidade |
| Template de relatório | Formato padronizado do relatório de auditoria (Fase 2) |
| Guidelines de arquitetura | Regras do padrão MVC alvo (camadas Models, Views/Routes e Controllers, responsabilidades de cada uma) |
| Playbook de refatoração | Padrões concretos de transformação para cada anti-pattern (com exemplos de código) |

> **Nota:** Você tem liberdade para organizar os arquivos de referência como preferir — pode usar os nomes e a quantidade de arquivos que fizer sentido para sua skill. O importante é que todas as 5 áreas de conhecimento estejam cobertas. O nome da skill (`refactor-arch`) e o arquivo `SKILL.md` são obrigatórios e não devem ser alterados. O path da skill segue a convenção da ferramenta escolhida (no Claude Code, por exemplo, é `.claude/skills/refactor-arch/`).

**Requisitos da skill:**

- Deve ser agnóstica de tecnologia — deve funcionar corretamente nos 3 projetos fornecidos, independente da stack ou nível de organização
- O catálogo de anti-patterns deve conter no mínimo 8 anti-patterns com severidade distribuída (CRITICAL, HIGH, MEDIUM, LOW)
- O catálogo deve incluir detecção de APIs deprecated — identificar uso de APIs obsoletas e recomendar o equivalente moderno
- O playbook deve ter no mínimo 8 padrões de transformação com exemplos de código antes/depois
- A Fase 2 deve pausar e pedir confirmação antes de modificar qualquer arquivo
- A Fase 3 deve validar o resultado (boot da aplicação + endpoints funcionando)

### 3. Execução da Skill

Execute sua skill nos 3 projetos e valide que ela funciona em todas as stacks.

#### Projeto 1 — code-smells-project (Python/Flask)

Invocar a skill no Claude Code:

```bash
claude "/refactor-arch"
```

> **Nota:** O comando acima é o exemplo com Claude Code. Se você estiver usando Gemini CLI ou Codex, utilize o comando equivalente para invocar uma skill na sua ferramenta.

- Verificar que a Fase 1 detecta corretamente a stack e imprime o resumo
- Verificar que a Fase 2 encontra no mínimo 5 dos problemas documentados na sua análise manual
- Confirmar a execução da Fase 3
- Verificar que a Fase 3:
  - Cria a estrutura de diretórios baseada em MVC
  - A aplicação inicia sem erros
  - Os endpoints originais continuam respondendo
- Salvar o relatório de auditoria (output da Fase 2) em `reports/audit-project-1.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 2 — ecommerce-api-legacy (Node.js/Express)

Prove que sua skill é reutilizável em outro projeto de backend, mas com stack diferente.

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `ecommerce-api-legacy/`
- Invocar a skill:

```bash
cd ../ecommerce-api-legacy
claude "/refactor-arch"
```

- Verificar que as 3 fases executam corretamente neste projeto
- Salvar o relatório em `reports/audit-project-2.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 3 — task-manager-api (Python/Flask)

Agora o teste com um projeto Python/Flask que já possui alguma organização de camadas (models, routes, services, utils).

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `task-manager-api/`
- Invocar a skill:

```bash
cd ../task-manager-api
claude "/refactor-arch"
```

- Verificar que:
  - A Fase 1 detecta corretamente Python/Flask como stack e identifica o domínio de Task Manager
  - A Fase 2 identifica problemas mesmo em um projeto parcialmente organizado
  - A Fase 3 melhora a estrutura sem quebrar a aplicação (todos os endpoints devem continuar respondendo)
- Salvar o relatório em `reports/audit-project-3.md`
- Commitar o código refatorado do projeto no repositório

> **Nota:** Este projeto já possui alguma separação de camadas, mas isso não significa que a arquitetura está adequada. A skill deve identificar tanto problemas de código (segurança, performance, qualidade) quanto oportunidades de melhoria arquitetural. Se houver mudanças estruturais necessárias, a skill deve propô-las e executá-las.

#### Validação

Para cada projeto refatorado, valide o seguinte checklist:

```markdown
## Checklist de Validação

### Fase 1 — Análise
- [ ] Linguagem detectada corretamente
- [ ] Framework detectado corretamente
- [ ] Domínio da aplicação descrito corretamente
- [ ] Número de arquivos analisados condiz com a realidade

### Fase 2 — Auditoria
- [ ] Relatório segue o template definido nos arquivos de referência
- [ ] Cada finding tem arquivo e linhas exatos
- [ ] Findings ordenados por severidade (CRITICAL → LOW)
- [ ] Mínimo de 5 findings identificados
- [ ] Detecção de APIs deprecated incluída (se aplicável)
- [ ] Skill pausa e pede confirmação antes da Fase 3

### Fase 3 — Refatoração
- [ ] Estrutura de diretórios segue padrão MVC
- [ ] Configuração extraída para módulo de config (sem hardcoded)
- [ ] Models criados para abstrair dados
- [ ] Views/Routes separadas para visualização ou roteamento
- [ ] Controllers concentram o fluxo da aplicação
- [ ] Error handling centralizado
- [ ] Entry point claro
- [ ] Aplicação inicia sem erros
- [ ] Endpoints originais respondem corretamente
```

> **Dica:** Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Entregável

Repositório público no GitHub (fork do repositório base) contendo:

- Skill completa em `.claude/skills/refactor-arch/` (dentro dos 3 projetos)
- Código refatorado dos 3 projetos (resultado da execução da Fase 3, commitado no repositório)
- Relatórios de auditoria em `reports/` (3 arquivos)
- `README.md` atualizado

### Estrutura do repositório

Faça um fork do repositório base contendo os três projetos com code smells.

> **Nota:** A estrutura abaixo usa Claude Code como exemplo (`.claude/skills/`). Se estiver usando outra ferramenta, adapte os caminhos conforme a convenção dela.

```
desafio-skills/
├── README.md                              # Sua documentação
│
├── code-smells-project/                   # Projeto 1 — Python/Flask (API de E-commerce)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← SUA SKILL AQUI
│   │           ├── SKILL.md
│   │           └── (arquivos de referência)
│   ├── app.py
│   ├── controllers.py
│   ├── models.py
│   ├── database.py
│   └── requirements.txt
│
├── ecommerce-api-legacy/                  # Projeto 2 — Node.js/Express (LMS API com checkout)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── src/
│   │   ├── app.js
│   │   ├── AppManager.js
│   │   └── utils.js
│   ├── api.http
│   └── package.json
│
├── task-manager-api/                      # Projeto 3 — Python/Flask (API de Task Manager)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── app.py
│   ├── database.py
│   ├── seed.py
│   ├── requirements.txt
│   ├── models/
│   ├── routes/
│   ├── services/
│   └── utils/
│
└── reports/                               # Relatórios gerados
    ├── audit-project-1.md                 # Saída da Fase 2 no projeto 1
    ├── audit-project-2.md                 # Saída da Fase 2 no projeto 2
    └── audit-project-3.md                 # Saída da Fase 2 no projeto 3
```

**O que você vai criar:**

- `.claude/skills/refactor-arch/` — A skill completa (SKILL.md + arquivos de referência)
- Código refatorado dos 3 projetos — resultado da execução da Fase 3, commitado no repositório
- `reports/audit-project-{1,2,3}.md` — Relatório de auditoria de cada projeto
- `README.md` — Documentação do seu processo

**O que já vem pronto:**

- `code-smells-project/` — API de E-commerce Python/Flask com code smells intencionais
- `ecommerce-api-legacy/` — LMS API Node.js/Express (com fluxo de checkout) e problemas de implementação
- `task-manager-api/` — API de Task Manager Python/Flask com organização parcial e problemas de segurança/qualidade

> **Dica:** Cada projeto contém problemas intencionais de diferentes severidades (CRITICAL, HIGH, MEDIUM, LOW), incluindo falhas de segurança, violações arquiteturais e problemas de qualidade de código. Parte do desafio é identificá-los por conta própria através da análise manual do código.

### README.md deve conter

**A) Seção "Análise Manual":**

- Lista dos problemas identificados manualmente em cada projeto
- Classificação por severidade
- Justificativa de por que cada problema é relevante

**B) Seção "Construção da Skill":**

- Decisões de design: como estruturou o SKILL.md e os arquivos de referência
- Quais anti-patterns incluiu no catálogo e por quê
- Como garantiu que a skill é agnóstica de tecnologia
- Desafios encontrados e como resolveu

**C) Seção "Resultados":**

- Resumo dos relatórios de auditoria dos 3 projetos (quantos findings por severidade em cada)
- Comparação antes/depois da estrutura de cada projeto
- Checklist de validação preenchido para cada projeto
- Screenshots ou logs mostrando as aplicações rodando após refatoração
- Observações sobre como a skill se comportou em stacks diferentes

**D) Seção "Como Executar":**

- Pré-requisitos (a ferramenta escolhida — Claude Code, Gemini CLI ou Codex — instalada e configurada)
- Comandos para executar a skill em cada projeto
- Como validar que a refatoração funcionou

### Ordem de execução sugerida

**1. Analisar os projetos manualmente**

Leia o código dos três projetos e documente os problemas encontrados.

**2. Criar a skill**

Escreva o SKILL.md e os arquivos de referência.

**3. Executar nos 3 projetos**

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

Salve a saída da Fase 2 de cada projeto em `reports/audit-project-{1,2,3}.md`.

**4. Iterar**

Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Critérios de Aceite

A skill deve atingir os seguintes mínimos em **todos os 3 projetos**:

| Critério | Requisito |
|---|---|
| Fase 1 detecta stack corretamente | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 encontra >= 5 findings | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 inclui pelo menos 1 CRITICAL ou HIGH | OBRIGATÓRIO (3/3 projetos) |
| Fase 3 aplicação funciona após refatoração | OBRIGATÓRIO (3/3 projetos) |

**IMPORTANTE:** Todos os critérios devem ser atingidos nos 3 projetos, não apenas em um!

> **Sobre o projeto 3 (task-manager-api):** Este projeto já possui alguma organização. "aplicação funciona" significa que a API inicia sem erros e todos os endpoints continuam respondendo corretamente.

## Referências

- [Claude Code: Skills](https://docs.anthropic.com/en/docs/claude-code/skills) — Documentação oficial sobre como criar e estruturar Skills
- [Claude Code: Overview](https://docs.anthropic.com/en/docs/claude-code/overview) — Visão geral do Claude Code e suas capacidades
- [The Complete Guide to Building Skills for Claude (PDF)](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) — Guia completo da Anthropic sobre construção de Skills
- [Equipping Agents for the Real World with Agent Skills](https://claude.com/blog/equipping-agents-for-the-real-world-with-agent-skills) — Blog oficial da Anthropic sobre Agent Skills

---

## Dicas Finais

- **Comece pela análise manual** — entender os problemas profundamente é essencial para criar uma skill que os detecte.
- **O SKILL.md é um prompt** — ele instrui o agente sobre o que fazer, enquanto os arquivos de referência fornecem o conhecimento de domínio.
- **Seja específico nos sinais de detecção** — "código ruim" não ajuda; "query SQL dentro de loop for" é acionável.
- **Teste incrementalmente** — não tente criar a skill perfeita de primeira.
- **A skill deve ser copiável** — se ela só funciona em um projeto específico, está acoplada demais. Teste nos 3 projetos para validar.
- **Projetos diferentes exigem adaptação** — a Fase 3 de um projeto já parcialmente organizado não vai ter as mesmas transformações de um monolito. Sua skill deve se adaptar ao contexto.
- **Pedir confirmação na Fase 2 é obrigatório** — o humano deve revisar o relatório antes de qualquer modificação.
- **Consulte as referências do curso** — revise a documentação oficial da ferramenta escolhida e os materiais das aulas para relembrar a estrutura e anatomia de uma skill.