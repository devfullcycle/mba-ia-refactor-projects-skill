# Catálogo de anti-patterns

Cada anti-pattern `AP-NN` tem a transformação `T-NN` de mesmo número no playbook. Um sinal é uma suspeita: confirme no código antes de reportar.

## CRITICAL

### AP-01: Injeção de SQL ou comando

**Severidade:** CRITICAL

**Sinais de detecção:**

- SQL montado com `+`, `%`, `.format()`, f-string ou template literal que inclui variável
- `ORDER BY`, nome de tabela ou coluna vindo da requisição sem lista permitida
- `eval`, `exec`, `os.system`, `shell=True` ou `child_process.exec` com entrada externa

**Não é:** consulta com parâmetros (`?`, `%s`, `:nome`) passados separadamente, ou concatenação só de constantes.

**Impacto:** leitura, alteração ou destruição de dados e desvio de autenticação.

### AP-02: Credencial hardcoded

**Severidade:** CRITICAL

**Sinais de detecção:**

- Literal atribuído a nome com `secret`, `password`, `senha`, `pass`, `token`, `key` ou `credential`
- Prefixos de chave real, como `pk_live_`, `sk_`, `AKIA`, `ghp_`, ou URL com usuário e senha
- Valor real usado como padrão na leitura da variável de ambiente

**Não é:** senha de usuário de exemplo no seed (avalie em AP-06) ou nome de campo.

**Impacto:** o segredo fica no histórico do repositório e precisa ser trocado em caso de acesso indevido.

### AP-03: God Class ou módulo

**Severidade:** CRITICAL

**Sinais de detecção:**

- Uma classe ou arquivo reúne duas ou mais destas funções: conexão, SQL, rotas, regra de negócio, integração
- Um módulo atende vários domínios sem relação entre si
- Qualquer mudança no sistema passa pelo mesmo arquivo

**Impacto:** não é possível testar em isolamento, e toda alteração afeta o restante.

### AP-04: Dado sensível em resposta ou log

**Severidade:** CRITICAL

**Sinais de detecção:**

- Serialização que inclui senha, hash, token, chave ou `SELECT *` devolvido sem filtro
- Rota de saúde ou diagnóstico que devolve configuração
- `print`, `console.log` ou logger com cartão, senha, chave ou corpo da requisição

**Impacto:** vazamento por qualquer cliente ou por quem lê o log.

### AP-05: Rota perigosa sem autenticação

**Severidade:** CRITICAL

**Sinais de detecção:**

- Rota que executa SQL, código ou comando recebido na requisição
- Rota que apaga ou recria todos os dados, sem verificação de identidade
- Prefixo `admin`, `debug` ou `internal` sem guard ou middleware

**Impacto:** uma única requisição anônima compromete ou destrói o sistema.

### AP-06: Senha em texto puro ou com hash fraco

**Severidade:** CRITICAL

**Sinais de detecção:**

- Senha gravada como recebida ou comparada na própria consulta SQL
- MD5, SHA-1 ou SHA-256 direto, base64 ou algoritmo caseiro
- Hash sem salt, truncado, ou senha padrão quando o campo vem vazio

**Impacto:** um vazamento do banco expõe as senhas dos usuários.

## HIGH

### AP-07: Regra de negócio na camada errada

**Severidade:** HIGH

**Sinais de detecção:**

- Rota ou controller que calcula totais, descontos, estados ou relatórios
- Função de acesso a dados que decide regra comercial
- Handler longo que valida, consulta, calcula, grava e notifica

**Impacto:** a regra só pode ser testada por HTTP ou com banco, e tende a ser copiada.

### AP-08: Estado global mutável

**Severidade:** HIGH

**Sinais de detecção:**

- `global` em Python, `let` ou objeto de módulo alterado por funções
- Conexão única compartilhada entre threads ou requisições
- Cache em memória sem limite nem expiração

**Impacto:** requisições interferem entre si, e o resultado depende da ordem de execução.

### AP-09: Acoplamento sem injeção de dependência

**Severidade:** HIGH

**Sinais de detecção:**

- Classe que cria no construtor o próprio banco, cliente HTTP ou serviço de email
- Módulo que conecta a um recurso externo ao ser importado
- Teste que exige trocar atributos internos para isolar a dependência

**Impacto:** não é possível substituir a dependência em teste ou em outro ambiente.

### AP-10: Escrita múltipla sem transação ou integridade

**Severidade:** HIGH

**Sinais de detecção:**

- Dois ou mais `INSERT`, `UPDATE` ou `DELETE` dependentes, sem transação ou sem rollback no erro
- Verificação de saldo ou estoque separada da redução
- Exclusão que deixa registros filhos órfãos

**Impacto:** uma falha no meio, ou duas requisições simultâneas, deixa os dados inconsistentes.

### AP-11: Dado pessoal ou financeiro exposto sem autenticação

**Severidade:** HIGH

**Sinais de detecção:**

- Rota aberta que lista nomes, emails, pedidos, pagamentos ou faturamento
- Relatório administrativo sem guard
- Token falso ou previsível, ou token emitido que nenhuma rota verifica

**Impacto:** exposição de dados de terceiros a qualquer pessoa.

## MEDIUM

### AP-12: Query N+1

**Severidade:** MEDIUM

**Sinais de detecção:**

- Consulta dentro de `for`, `forEach` ou `map` sobre o resultado de outra consulta
- Relacionamento do ORM com carga tardia acessado em loop
- Várias contagens separadas que um `GROUP BY` resolveria
- Todos os registros carregados para contar ou filtrar em memória

**Impacto:** o número de consultas cresce com o volume de dados.

### AP-13: Validação ausente ou incompleta

**Severidade:** MEDIUM

**Sinais de detecção:**

- Campo da requisição usado sem checar presença, tipo ou limite
- Criação e atualização da mesma entidade com regras diferentes
- Conversão (`int`, `float`, `parseInt`) sem tratamento de valor inválido

**Impacto:** dados inválidos no banco, respostas 500 ou queda do processo.

### AP-14: Duplicação de código

**Severidade:** MEDIUM

**Sinais de detecção:**

- Mesmo bloco de serialização, validação ou cálculo em dois ou mais lugares
- Funções quase idênticas que só mudam um filtro
- Função utilitária pronta que ninguém usa, com a lógica repetida nas rotas

**Impacto:** correções aplicadas em um lugar e esquecidas nos outros.

### AP-15: Erro engolido ou sem tratamento central

**Severidade:** MEDIUM

**Sinais de detecção:**

- `except:` ou `catch` vazio, ou que responde erro sem registrar a causa
- O mesmo `try/except` repetido em cada handler
- Callback que recebe `err` e o ignora
- Texto da exceção devolvido ao cliente

**Impacto:** falhas invisíveis, respostas inconsistentes e detalhes internos expostos.

### AP-16: API deprecated

**Severidade:** MEDIUM

**Sinais de detecção:**

- Uso de item da tabela abaixo em versão que já o desaconselha ou removeu
- Aviso de deprecação no código, no lockfile ou no changelog da dependência
- Pacote abandonado que o framework ou a linguagem já substitui

Confira a versão usada pelo projeto antes de reportar. A tabela não é completa: avalie também outras APIs obsoletas que você reconheça com segurança.

| Obsoleto | Ecossistema | Equivalente moderno |
| --- | --- | --- |
| `datetime.utcnow()`, `datetime.utcfromtimestamp()` | Python 3.12+ | `datetime.now(timezone.utc)`; se o banco guarda data sem fuso, `.replace(tzinfo=None)` |
| `Model.query.get(id)`, `Query.get()` | Python, SQLAlchemy 2 | `db.session.get(Model, id)` |
| `@app.before_first_request` | Python, Flask 2.3+ | inicialização na criação da aplicação |
| `imp`, `distutils` | Python 3.12+ | `importlib`, `setuptools` |
| `@app.on_event("startup")` | Python, FastAPI | parâmetro `lifespan` |
| `new Buffer(x)` | Node.js | `Buffer.from(x)`, `Buffer.alloc(n)` |
| `url.parse()` | Node.js | `new URL()` |
| `crypto.createCipher()` | Node.js | `crypto.createCipheriv()` |
| `fs.exists()` | Node.js | `fs.access()` ou `fs.existsSync()` |
| `str.substr()` | Node.js | `str.slice()` ou `str.substring()` |
| `req.param()`, `res.send(status)`, `app.del()` | Node.js, Express 4 | `req.params`, `req.body` ou `req.query`; `res.sendStatus()`; `app.delete()` |
| `request` (pacote npm) | Node.js | `fetch` nativo ou `undici` |
| `ioutil.ReadAll`, `ioutil.ReadFile` | Go 1.16+ | `io.ReadAll`, `os.ReadFile` |
| `new Integer(x)`, `new Date(ano, mês, dia)` | Java | `Integer.valueOf(x)`, `java.time.LocalDate` |
| `mysql_query()` e família | PHP | PDO ou `mysqli` com parâmetros |

**Impacto:** a atualização da linguagem ou da biblioteca quebra a aplicação.

## LOW

### AP-17: Magic numbers e nomes ruins

**Severidade:** LOW

**Sinais de detecção:**

- Número ou texto com significado de negócio no meio da lógica
- Lista de valores válidos repetida em vez de constante
- Variáveis de uma letra ou abreviações fora de índices curtos

**Impacto:** a intenção fica escondida, e a mudança exige procurar cada ocorrência.

### AP-18: Código morto e log improvisado

**Severidade:** LOW

**Sinais de detecção:**

- Import, variável, função ou dependência sem uso
- `print` ou `console.log` como registro de operação
- Código comentado ou ramo inalcançável

**Impacto:** ruído na leitura e logs sem nível, difíceis de filtrar.
