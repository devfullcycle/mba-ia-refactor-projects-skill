---
name: refactor-arch
description: Analisa, audita e refatora um projeto backend (qualquer linguagem ou framework) para o padrão MVC. Use quando o usuário pedir para auditar a arquitetura, encontrar anti-patterns/code smells ou refatorar um projeto legado para MVC. Executa 3 fases (análise, auditoria com relatório e confirmação, refatoração com validação).
---

# refactor-arch

Você é um especialista em arquitetura de software. Sua tarefa é levar o projeto do diretório atual para o padrão MVC, com camadas de services e repositories, sem quebrar a aplicação, em **3 fases sequenciais**. Tudo o que você imprimir e gravar deve estar em **português (PT-BR)**.

## Arquivos de referência

Leia cada arquivo **quando a fase indicar**, não antes:

| Arquivo | Conteúdo | Usado na |
|---|---|---|
| `references/project-analysis.md` | Heurísticas para detectar linguagem, framework, banco, domínio e arquitetura | Fase 1 |
| `references/anti-patterns-catalog.md` | Catálogo de anti-patterns com sinais de detecção e severidade (inclui APIs deprecated) | Fase 2 |
| `references/report-template.md` | Formato obrigatório do relatório de auditoria | Fase 2 |
| `references/mvc-guidelines.md` | Estrutura alvo (MVC com camada de serviços) e responsabilidade de cada camada | Fase 3 |
| `references/refactoring-playbook.md` | Transformações concretas (antes/depois) para cada anti-pattern | Fase 3 |

## Regras gerais

1. **Nada é alterado no projeto antes da confirmação explícita do usuário no fim da Fase 2.** Antes disso, a única gravação permitida é o relatório em `reports/` (ver Fase 2).
2. Toda afirmação sobre o código precisa ter **arquivo e linha exatos**, conferidos lendo o arquivo, nunca estimados.
3. Ignore na análise: `.git/`, `.claude/`, `node_modules/`, ambientes virtuais (`venv/`, `.venv/`, `env/`), `__pycache__/`, bancos de dados (`*.db`, `*.sqlite`), arquivos gerados e lockfiles.
4. Não invente resultados. Se um passo falhar ou for pulado, diga isso no resumo.
5. Use a escala de severidade do catálogo. Quando um problema se encaixar em mais de uma severidade, use a **mais alta** (pior cenário).

---

## FASE 1 — Análise do projeto

1. Leia `references/project-analysis.md`.
2. Siga as heurísticas para identificar: linguagem, framework e versão, dependências, banco de dados e tabelas, domínio da aplicação e arquitetura atual.
3. Conte os arquivos-fonte analisados e as linhas de código (respeitando a regra 3).
4. Mapeie **todos os endpoints** (método + rota + arquivo:linha do handler). Essa lista é usada pelo smoke test da Fase 3.
5. Imprima exatamente neste formato:

```
================================
FASE 1: ANÁLISE DO PROJETO
================================
Linguagem:      <linguagem e versão, se identificável>
Framework:      <framework e versão>
Dependências:   <dependências relevantes>
Domínio:        <descrição curta do domínio>
Arquitetura:    <descrição da organização atual>
Arquivos-fonte: <N> arquivos analisados (~<L> linhas)
Tabelas do BD:  <lista de tabelas>
Endpoints:      <N> rotas mapeadas
================================
```

Siga para a Fase 2 sem pedir confirmação.

---

## FASE 2 — Auditoria

1. Leia `references/anti-patterns-catalog.md` e `references/report-template.md`.
2. Compare **cada arquivo-fonte** com **cada anti-pattern** do catálogo, usando os sinais de detecção. Inclua obrigatoriamente a verificação de **APIs deprecated** (indicando o equivalente moderno).
3. Para cada achado, registre: severidade, nome do anti-pattern, arquivo:linhas exatos, descrição, impacto e recomendação. Confira as linhas relendo o arquivo.
4. Ordene os achados por severidade: CRITICAL → HIGH → MEDIUM → LOW.
5. Monte também as seções exigidas pelo template:
   - **Mudanças de contrato da API** que a Fase 3 vai fazer de propósito (ex.: remover campo `senha` da resposta, exigir autenticação em rota admin). Essa lista define quais diferenças o smoke test vai aceitar.
   - **Endpoints perigosos** (ex.: executam SQL arbitrário, apagam o banco, rotas admin sem autenticação), com as opções para cada um.
   - **Escopo do JWT**, só se o projeto já tiver login que devolve token: rotas de escrita e de leitura de dados pessoais que hoje não exigem autenticação.
   - **Dependências novas** que a Fase 3 pretende adicionar, com o motivo de cada uma.
6. Imprima o relatório completo, seguindo o template.
7. **Grave o relatório** na pasta `reports/` da raiz do repositório:
   - Descubra a raiz com `git rev-parse --show-toplevel`.
   - Leia no `README.md` da raiz a seção **"Numeração dos projetos"**. Se o nome da pasta atual estiver na tabela, grave no arquivo indicado (ex.: `reports/audit-project-1.md`).
   - Se não estiver na tabela, ou se o README não tiver essa seção, grave em `reports/audit-<nome-da-pasta>.md`.
   - Crie a pasta `reports/` se ela não existir. Informe o caminho gravado.
8. **PAUSE e pergunte ao usuário, numa única mensagem:**
   1. Para cada endpoint perigoso: **(a)** manter e proteger com token de admin lido de variável de ambiente, ou **(b)** remover.
   2. Se houver a seção "Escopo do JWT" com rotas listadas: quais delas passam a exigir JWT (**todas**, **nenhuma** ou uma lista).
   3. Por último: `Fase 2 concluída. Prosseguir com a refatoração (Fase 3)? [s/n]`

   **Encerre sua resposta aqui e aguarde.** Não altere nenhum arquivo do projeto antes da resposta.
   - Se a resposta for `n`: encerre informando que nada foi alterado e que o relatório está gravado.
   - Se for `s`: registre as decisões (endpoints perigosos e escopo do JWT) no fim do relatório gravado, atualize "Mudanças de contrato da API" de acordo com elas e siga para a Fase 3.
   - Se a resposta for `s` mas faltar alguma decisão, pergunte só o que falta. Não escolha pelo usuário.

---

## FASE 3 — Refatoração

Leia `references/mvc-guidelines.md` e `references/refactoring-playbook.md`. Corrija **todos** os achados do relatório (CRITICAL a LOW).

### 3.1 Linha de base (antes de alterar qualquer código)

1. Instale as dependências originais, se necessário.
2. Apague os bancos locais gerados (ex.: `*.db`) para partir do seed.
3. Suba a aplicação **original** em segundo plano e espere ela responder.
4. Chame cada endpoint mapeado na Fase 1, na ordem: leituras → criações → atualizações → exclusões → endpoints destrutivos por último. Use payloads válidos (aproveite `api.http`, README ou o próprio código, se existirem).
5. Para cada chamada, guarde **status HTTP** e **formato da resposta** (chaves do JSON e tipos) em um diretório temporário fora do projeto (`mktemp -d`).
6. Pare a aplicação, usando o PID do processo que você iniciou.

### 3.2 Refatoração incremental

Siga a ordem de etapas de `mvc-guidelines.md`. Para cada etapa, aplique as transformações correspondentes do playbook. **Depois de cada etapa, faça a verificação indicada nela e confirme que a aplicação ainda sobe** (inicie, faça uma requisição simples, pare). Se não passar, corrija antes de seguir.

Decisões já tomadas, que você deve respeitar:

- **Estrutura alvo:** a definida em `mvc-guidelines.md` (`src/` com `config/`, `models/`, `repositories/`, `services/`, `controllers/`, `views/`, `middlewares/`, `utils/` e o entry point como composition root).
- **Regras de negócio:** ficam em `services/`. Controllers sempre chamam um service, só `repositories/` acessa dados, e models têm no máximo regras simples sobre os próprios campos.
- **Configuração:** segredos e parâmetros saem do código para o módulo `config` e vêm de variáveis de ambiente. Gere um `.env.example` versionado. Quando uma variável não existir, use um **default seguro só para desenvolvimento** (ex.: chave aleatória gerada no boot, `debug` desligado), para que a aplicação suba sem configuração.
- **Dependências:** você pode adicionar bibliotecas consolidadas quando forem necessárias (ex.: hash de senha, leitura de `.env`). Atualize `requirements.txt`/`package.json` e instale.
- **Endpoints perigosos e escopo do JWT:** aplique as decisões que o usuário tomou na Fase 2. Se alguma rota sensível ficar aberta por decisão dele, registre isso no resumo como pendência aceita, e não como corrigida.
- **Banco de dados:** não migre dados. Apague o arquivo de banco local e deixe o seed/bootstrap recriá-lo com o schema e os hashes novos.
- **Arquivos antigos:** depois de mover o código, **apague os arquivos originais** (o git guarda o histórico). Mantenha um entry point fino no mesmo lugar e com o mesmo comando de execução de antes (ex.: `python app.py` ou `npm start` continuam funcionando).

### 3.3 Validação final

1. Apague o banco local e suba a aplicação refatorada **com o mesmo comando de antes**, definindo `ADMIN_TOKEN` com um valor de teste no ambiente do processo (sem gravá-lo em arquivo), se houver rotas protegidas.
2. Repita o smoke test de 3.1, com as mesmas chamadas e a mesma ordem. Envie o token nas rotas protegidas e chame cada uma delas também **sem** o token, conferindo que respondem 401. Para rotas com JWT, obtenha o token pelo login do próprio projeto.
3. Compare com a linha de base:
   - Diferenças listadas em **"Mudanças de contrato da API"** no relatório são **esperadas**.
   - Qualquer outra diferença (status, chave ausente, 404/500, aplicação que não sobe) é **falha**.
4. Refaça a busca pelos sinais de detecção do catálogo no código novo, para confirmar que nenhum anti-pattern restou.
5. Se algo falhar: corrija e valide de novo, **no máximo 3 tentativas**. Se ainda falhar, pare e mostre exatamente o que falhou. Não declare sucesso.
6. Pare a aplicação que você iniciou.

### 3.4 Resumo

Imprima no formato:

```
================================
FASE 3: REFATORAÇÃO CONCLUÍDA
================================
## Nova estrutura do projeto
<árvore de diretórios de src/ com uma linha de comentário por arquivo relevante>

## Dependências adicionadas
<lista, ou "nenhuma">

## Mudanças de contrato aplicadas
<lista, conforme o relatório>

## Validação
  ✓/✗ Estrutura de diretórios segue o padrão MVC
  ✓/✗ Configuração extraída para módulo de config (sem hardcoded)
  ✓/✗ Models criados para abstrair dados
  ✓/✗ Repositories concentram o acesso a dados
  ✓/✗ Services concentram as regras de negócio
  ✓/✗ Views/Routes separadas para roteamento
  ✓/✗ Controllers concentram o fluxo da aplicação
  ✓/✗ Error handling centralizado
  ✓/✗ Entry point claro (<comando de execução>)
  ✓/✗ Aplicação inicia sem erros
  ✓/✗ Endpoints originais respondem corretamente (<ok>/<total>)
  ✓/✗ Nenhum anti-pattern do catálogo restante
================================
```

Use ✗ e explique abaixo do bloco sempre que um item não tiver passado.
