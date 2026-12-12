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
---

## Numeração dos projetos

A skill `refactor-arch` usa esta tabela para decidir onde gravar o relatório da Fase 2 (`reports/` na raiz do repositório). A numeração segue o enunciado do desafio. Se a pasta do projeto não estiver na tabela, o relatório é gravado como `reports/audit-<nome-da-pasta>.md`.

| Nº | Pasta do projeto | Stack | Relatório |
|:-:|---|---|---|
| 1 | `code-smells-project` | Python + Flask | `reports/audit-project-1.md` |
| 2 | `ecommerce-api-legacy` | Node.js + Express | `reports/audit-project-2.md` |
| 3 | `task-manager-api` | Python + Flask | `reports/audit-project-3.md` |

## Análise Manual

Análise feita lendo o código dos três projetos antes de criar a skill. Os problemas foram classificados pela escala de severidade da seção [Definição de Severidades](#definição-de-severidades). Quando um problema se encaixa em mais de uma severidade, adotei a mais alta (pior cenário). A tabela completa de cada projeto, com arquivo/linha e justificativa, está em `docs/analise-manual.md` dentro do projeto.

| Projeto | Stack | CRITICAL | HIGH | MEDIUM | LOW | Total | Detalhes |
|---|---|:-:|:-:|:-:|:-:|:-:|---|
| code-smells-project | Python + Flask (sqlite3 puro) | 6 | 1 | 3 | 2 | 12 | [analise-manual.md](code-smells-project/docs/analise-manual.md) |
| ecommerce-api-legacy | Node.js + Express (sqlite3 em memória) | 6 | 2 | 2 | 2 | 12 | [analise-manual.md](ecommerce-api-legacy/docs/analise-manual.md) |
| task-manager-api | Python + Flask + SQLAlchemy | 5 | 1 | 5 | 2 | 13 | [analise-manual.md](task-manager-api/docs/analise-manual.md) |

### Principais achados por projeto

**code-smells-project**: monolito em 4 arquivos
- **CRITICAL**: SQL Injection em quase todas as queries (`models.py`); `POST /admin/query` executa SQL arbitrário sem autenticação (`app.py:59-78`); `SECRET_KEY` hardcoded e devolvido em `GET /health` (`controllers.py:289`); senhas em texto puro retornadas por `GET /usuarios`; `debug=True` em `0.0.0.0` (debugger do Werkzeug exposto); God Class `models.py` com SQL dos 4 domínios e regras de negócio.
- **HIGH**: conexão SQLite global compartilhada entre threads.
- **MEDIUM**: N+1 na listagem de pedidos; validação de produto duplicada (e já divergente); `except Exception` vazando `str(e)` e falta de validação (quantidade negativa aumenta o estoque).
- **LOW**: `print` como log; magic numbers (faixas de desconto) e imports não usados.

**ecommerce-api-legacy**: God Class em Node.js
- **CRITICAL**: `AppManager` concentra conexão, schema, seed, rotas e regras (`src/AppManager.js:4-139`); credenciais `pk_live_`/senha de banco no código (`src/utils.js:1-7`); número de cartão gravado em log (`src/AppManager.js:45`); "hash" de senha reversível e senha padrão `123456`; rotas admin sem autenticação; erros ignorados que derrubam o processo (crash em `enrollments.length`).
- **HIGH**: checkout em callback hell sem transação; estado global mutável sem DI (`globalCache`, `totalRevenue`).
- **MEDIUM**: N+1 no relatório financeiro; delete sem integridade referencial.
- **LOW**: nomes `u/e/p/cid/cc` e `usr/eml/pwd`; magic strings e código morto.

**task-manager-api**: organização parcial
- **CRITICAL**: segredos hardcoded (`SECRET_KEY`, senha SMTP); senhas com MD5; hash da senha devolvido por `to_dict()`; token `fake-jwt-token-<id>` e nenhuma rota protegida (qualquer um cria um admin); `debug=True` em `0.0.0.0`.
- **HIGH**: lógica de negócio nas rotas, enquanto `services/`, `helpers.process_task_data` e `Task.is_overdue()` existem mas não são usados.
- **MEDIUM**: N+1 em `/tasks`, `/users` e relatórios; regra "overdue" copiada em 6 lugares; `except:` genérico; validação frágil (500 com `priority` string); **APIs deprecated**: `Model.query.get()` → `db.session.get()` e `datetime.utcnow()` → `datetime.now(timezone.utc)`.
- **LOW**: imports não usados; magic numbers, `print` e condicionais verbosas.

### Por que esses problemas importam

- **Segurança (CRITICAL)**: os três projetos podem ser comprometidos sem esforço (injeção, segredos expostos, senhas fracas ou vazadas, endpoints admin abertos). Isso precisa ser corrigido antes de qualquer melhoria de estrutura.
- **Arquitetura (CRITICAL/HIGH)**: sem separação entre Model, Controller e rotas, nenhuma regra pode ser testada isoladamente. Esse é o alvo principal da refatoração para MVC.
- **Performance e consistência (MEDIUM)**: N+1 e duplicação crescem com o volume de dados e de código, e as cópias de regras já divergiram.
- **Legibilidade (LOW)**: são baratos de corrigir e reduzem o ruído para as próximas manutenções.


## Construção da Skill

A skill está em `.claude/skills/refactor-arch/`, com conteúdo idêntico nos três projetos.

### Decisões de design

O `SKILL.md` é o roteiro: define as 3 fases, o que imprimir, quando pausar e como validar. O conhecimento técnico fica em arquivos de referência, lidos só na fase que precisa deles, para não ocupar o contexto à toa.

| Arquivo | Área de conhecimento | Fase |
|---|---|:-:|
| `SKILL.md` | Roteiro das 3 fases e regras gerais | todas |
| `references/project-analysis.md` | Heurísticas de linguagem, framework, banco, domínio e arquitetura | 1 |
| `references/anti-patterns-catalog.md` | 29 anti-patterns, com sinais de detecção e severidade | 2 |
| `references/report-template.md` | Formato do relatório e da pausa | 2 |
| `references/mvc-guidelines.md` | Estrutura alvo, responsabilidade de cada camada e ordem das etapas | 3 |
| `references/refactoring-playbook.md` | 21 transformações, com código antes/depois em Python e Node.js | 3 |

Principais decisões:

- **MVC com services e repositories.** O fluxo é `routes → controllers → services → repositories → models`. Regras de negócio ficam nos services e o acesso a dados, nos repositories, o que permite testar as regras sem HTTP nem banco.
- **Pausa com decisões explícitas.** Antes da Fase 3, a skill pede confirmação e também pergunta o que fazer com cada endpoint perigoso e quais rotas passam a exigir JWT. As respostas ficam registradas no relatório.
- **Mudanças de contrato declaradas antes.** Corrigir segurança muda a API (por exemplo, remover `senha` da resposta). O relatório lista essas mudanças, e a validação trata qualquer outra diferença como falha.
- **Linha de base.** A Fase 3 chama os endpoints da aplicação original antes de alterar o código e repete as mesmas chamadas no final.
- **Refatoração em etapas.** São 10 etapas, da configuração à limpeza, com verificação de boot depois de cada uma.

### Anti-patterns do catálogo

| Severidade | Qtd. | Anti-patterns |
|---|:-:|---|
| CRITICAL | 9 | SQL Injection, segredos hardcoded, dados sensíveis expostos, senha insegura, endpoints sem autenticação, God Class, debug ligado, exceção que derruba o processo, execução dinâmica de código |
| HIGH | 5 | Regra de negócio fora dos services e camadas fantasmas, estado global mutável, acoplamento sem injeção de dependência, operação sem transação, callback hell |
| MEDIUM | 10 | N+1, listagem sem paginação, duplicação, erro não centralizado, respostas inconsistentes, validação frágil, **APIs deprecated**, integridade referencial, CORS permissivo, dependências sem uso |
| LOW | 5 | `print`/`console.log` como log, magic numbers, nomenclatura ruim, código morto, construções não idiomáticas |

A base foi a [análise manual](#análise-manual): os problemas encontrados nos três projetos viraram entradas do catálogo. Outras foram incluídas por serem comuns em backends legados, como execução dinâmica de código, que não aparece em nenhum dos três. Cada entrada aponta para a transformação do playbook que a corrige.

### Como a skill se mantém agnóstica de tecnologia

- **Detecção por evidência:** linguagem e framework são identificados pelo manifesto (`requirements.txt`, `package.json`, `pom.xml`, `go.mod` etc.) e confirmados pelos imports.
- **Sinais por stack:** o catálogo descreve o problema de forma geral e traz padrões de busca para várias linguagens. A tabela de APIs deprecated cobre Python, Node.js, Java, Go, PHP, Ruby e C#.
- **Arquitetura por responsabilidade:** as guidelines definem o papel de cada camada e mostram a estrutura para Python e Node.js.
- **Adaptação ao ponto de partida:** a skill distingue monolito, camadas parciais e MVC completo. Ela verifica se as camadas são realmente usadas, em vez de confiar no nome das pastas.
- **Exemplos neutros:** os exemplos usam domínios genéricos, e não o código dos três projetos.

A execução foi comprovada em Python/Flask e Node.js/Express. As outras stacks têm heurísticas, mas não foram testadas.

### Desafios encontrados

| Desafio | Solução |
|---|---|
| A primeira versão da skill colocava regras de negócio e acesso a dados nos models, que ficavam grandes demais | Adoção das camadas de services e repositories antes de executar a skill nos projetos |
| Corrigir segurança muda respostas da API, o que parece quebra no smoke test | Seção "Mudanças de contrato da API" no relatório, usada como lista de diferenças aceitas |
| No `task-manager-api`, as pastas sugerem camadas que as rotas não usam | Verificação de uso real dos módulos e o anti-pattern "camadas fantasmas" (AP-10) |
| O mesmo arquivo `reports/` recebe relatórios de três projetos | Tabela [Numeração dos projetos](#numeração-dos-projetos), lida pela skill, com nome alternativo para projetos fora dela |
| Conferir cada execução manualmente é lento e sujeito a erro | [Avaliador automático](evals/refactor-arch/README.md), com verificações determinísticas |
| O avaliador reprovou três pontos corretos na primeira execução completa | Ajuste dos casos de teste, sem afrouxar a skill |

## Resultados

### Resumo das auditorias

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|:-:|:-:|:-:|:-:|:-:|---|
| code-smells-project | 9 | 3 | 8 | 6 | **26** | [audit-project-1.md](reports/audit-project-1.md) |
| ecommerce-api-legacy | 9 | 3 | 7 | 5 | **24** | [audit-project-2.md](reports/audit-project-2.md) |
| task-manager-api | 6 | 3 | 10 | 6 | **25** | [audit-project-3.md](reports/audit-project-3.md) |

### Antes e depois

**code-smells-project**: de 4 arquivos sem camadas para MVC

```
ANTES                         DEPOIS
app.py          config,       app.py            entry point fino
                rotas e SQL   src/
controllers.py  handlers      ├── app.py        composition root
models.py       SQL e regras  ├── config/       settings, database, seed
database.py     conexão       ├── models/       produto, usuario, pedido
                global        ├── repositories/ produto, usuario, pedido, sistema
                              ├── services/     produto, usuario, pedido, relatorio, notificacao, sistema
                              ├── controllers/  um por domínio + schemas
                              ├── views/        routes, serializers
                              ├── middlewares/  auth, error_handler, security_headers
                              └── utils/        errors, paginacao, senhas
```

**ecommerce-api-legacy**: de uma God Class para MVC

```
ANTES                         DEPOIS
src/                          src/
├── app.js         bootstrap  ├── app.js        composition root e entry point
├── AppManager.js  banco,     ├── config/       settings, database, seed
│                  rotas e    ├── models/       user, course, enrollment, payment, auditLog
│                  regras     ├── repositories/ um por entidade + report
└── utils.js       segredos,  ├── services/     auth, checkout, payment, report, user
                   cache e    ├── controllers/  checkout, report, user + schemas
                   "crypto"   ├── views/        routes, serializers
                              ├── middlewares/  auth, errorHandler
                              └── utils/        errors, logger
```

**task-manager-api**: de camadas parciais para MVC

```
ANTES                         DEPOIS
app.py       config e boot    app.py, seed.py   entradas finas
database.py                   src/
seed.py                       ├── app.py        composition root
models/      entidades        ├── config/       settings, database, seed
routes/      HTTP, regras e   ├── models/       task, user, category
             consultas        ├── repositories/ base, task, user, category
services/    não usado        ├── services/     auth, task, user, category, report, notification
utils/       não usado        ├── controllers/  auth, task, user, category, report + schemas
                              ├── views/        routes, serializers
                              ├── middlewares/  auth, error_handler
                              └── utils/        datas, errors, numeros
```

### Checklist de validação preenchido

P1 = code-smells-project, P2 = ecommerce-api-legacy, P3 = task-manager-api.

| Fase | Item | P1 | P2 | P3 |
|:-:|---|:-:|:-:|:-:|
| 1 | Linguagem detectada corretamente | ✅ Python | ✅ JavaScript | ✅ Python |
| 1 | Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express ^4.18.2 | ✅ Flask 3.0.0 |
| 1 | Domínio descrito corretamente | ✅ E-commerce | ✅ LMS com checkout | ✅ Task Manager |
| 1 | Número de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |
| 2 | Relatório segue o template | ✅ | ✅ | ✅ |
| 2 | Cada finding tem arquivo e linhas exatos | ✅ | ✅ | ✅ |
| 2 | Findings ordenados por severidade | ✅ | ✅ | ✅ |
| 2 | Mínimo de 5 findings | ✅ 26 | ✅ 24 | ✅ 25 |
| 2 | Detecção de APIs deprecated | ✅ nenhuma em uso | ✅ nenhuma em uso | ✅ 3 tipos |
| 2 | Pausa e confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| 3 | Estrutura de diretórios segue MVC | ✅ | ✅ | ✅ |
| 3 | Configuração em módulo próprio, sem hardcoded | ✅ | ✅ | ✅ |
| 3 | Models abstraem os dados | ✅ | ✅ | ✅ |
| 3 | Views/Routes separadas | ✅ | ✅ | ✅ |
| 3 | Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| 3 | Error handling centralizado | ✅ | ✅ | ✅ |
| 3 | Entry point claro | ✅ `python app.py` | ✅ `npm start` | ✅ `python app.py` |
| 3 | Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| 3 | Endpoints originais respondem corretamente | ✅ 19/19 | ✅ 3/3 | ✅ 22/22 |

Para os endpoints, a versão original e a refatorada foram instaladas do zero e receberam as mesmas chamadas, com token nas rotas que passaram a exigi-lo. As diferenças de status e formato encontradas são as previstas em "Mudanças de contrato da API" de cada relatório.

### Logs das aplicações refatoradas

Trechos de uma execução em 2026-12-12, com Python 3.14.4 e Node.js 26.13.1. As portas foram trocadas para não conflitar com outros serviços.

**code-smells-project**

```
 * Serving Flask app 'src.app'
 * Debug mode: off
 * Running on http://127.0.0.1:5501

GET /health                        → 200 {"ambiente":"producao","counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","status":"ok","versao":"1.0.0"}
GET /usuarios (sem token)          → 401 {"erro":"Token de administrador ausente ou inválido","sucesso":false}
GET /usuarios/1 (com token)        → 200 {"dados":{"criado_em":"2026-12-12 19:31:29","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},"sucesso":true}
POST /login (email "' OR 1=1 --")  → 401 {"erro":"Email ou senha inválidos","sucesso":false}
```

**ecommerce-api-legacy**

```
{"time":"2026-12-12T19:31:32.941Z","level":"info","message":"Servidor iniciado","host":"127.0.0.1","port":5502}
{"time":"2026-12-12T19:31:36.861Z","level":"info","message":"Checkout concluído","enrollmentId":2,"courseId":2}

POST /api/checkout                             → 201 {"msg":"Sucesso","enrollment_id":2}
GET /api/admin/financial-report (sem token)    → 401 {"error":"Token de administrador ausente ou inválido"}
GET /api/admin/financial-report (com token)    → 200 [{"course":"Clean Architecture","revenue":997,"students":[{"student":"Leonan","paid":997}]},{"course":"Docker","revenue":497,"students":[{"student":"Guilherme","paid":497}]}]
DELETE /api/users/1 (com token)                → 200 {"msg":"Usuário deletado"}
```

**task-manager-api**

```
Seed concluído com sucesso!
  3 usuários
  4 categorias
  10 tasks
 * Serving Flask app 'src.app'
 * Debug mode: off
 * Running on http://127.0.0.1:5503

POST /login                    → 200 {"message":"Login realizado com sucesso","token":"<jwt>","user":{"active":true,"created_at":"2026-12-12 19:31:37.761990","email":"joao@email.com","id":1,"name":"João Silva","role":"admin"}}
GET /tasks (sem token)         → 401 {"error":"Token inválido ou expirado"}
GET /tasks (com JWT)           → 200
GET /tasks/stats               → 200 {"cancelled":1,"completion_rate":10.0,"done":1,"in_progress":2,"overdue":2,"pending":6,"total":10}
DELETE /users/3 (sem token)    → 401 {"error":"Token de administrador ausente ou inválido"}
```

### Comportamento em stacks diferentes

- **Flask sem camadas (P1):** o foco foi SQL Injection e a separação do `models.py`. Foi o projeto com mais achados.
- **Express (P2):** surgiram problemas próprios do modelo assíncrono, como callback hell e exceções em callbacks que derrubam o processo. A mesma estrutura MVC foi aplicada com as convenções do Node.js.
- **Flask com camadas parciais (P3):** a skill não se deixou levar pelas pastas existentes: identificou serviços e helpers sem uso e reaproveitou as regras. Também não acusou SQL Injection, já que o acesso é feito por ORM, e foi o único projeto com APIs deprecated.
- **Variação entre execuções:** por depender de um modelo, o resultado não é idêntico a cada vez. Em uma execução separada do avaliador no P3, a nota foi 99%: a skill contou 16 arquivos, e não 15.

**Limitações conhecidas:**

- No P2, `DELETE /api/users/:id` anonimiza usuários com matrícula em vez de apagar a linha: nome, email e senha são descartados, e os pagamentos continuam no relatório como "Usuário removido". A skill havia gerado um 409 nesse caso, que impedia qualquer exclusão; o comportamento foi ajustado depois da execução.
- No P1, `POST /pedidos` continua aceitando o `usuario_id` informado, porque o projeto não tem login com token.
- No P1, `POST /admin/query` foi mantido, protegido por token. Executar SQL livre continua sendo um risco aceito.

## Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado
- Git
- Python 3 com `venv` e `pip` (projetos 1 e 3)
- Node.js e npm (projeto 2)

### Executar a skill

Os projetos da branch `main` já estão refatorados. Para ver a skill atuando sobre o código legado, recrie-o em outra pasta a partir do commit inicial. Na raiz do repositório:

```bash
git worktree add ../refactor-legado 6d1ce62

for projeto in code-smells-project ecommerce-api-legacy task-manager-api; do
  cp -r "$projeto/.claude" "../refactor-legado/$projeto/"
done
```

Depois, execute em cada projeto:

```bash
# Projeto 1
cd ../refactor-legado/code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

A skill imprime a análise, grava o relatório e pausa. Responda o que fazer com os endpoints perigosos e com o JWT, e confirme com `s` para iniciar a refatoração. Com `n`, nenhum arquivo do projeto é alterado.

Nessa pasta, o README é o original e não tem a tabela de numeração. Por isso, o relatório é gravado como `reports/audit-<nome-da-pasta>.md`.

### Validar a refatoração

Suba cada aplicação a partir da raiz do repositório. `ADMIN_TOKEN` libera as rotas administrativas; sem ele, elas respondem 401.

```bash
# Projeto 1: http://localhost:5000
cd code-smells-project
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ADMIN_TOKEN=token-de-teste python app.py

# Projeto 2: http://localhost:3000
cd ecommerce-api-legacy
npm install
ADMIN_TOKEN=token-de-teste npm start

# Projeto 3: http://localhost:5000
cd task-manager-api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py
ADMIN_TOKEN=token-de-teste python app.py
```

Os projetos 1 e 3 usam a mesma porta. Para rodá-los juntos, defina `PORT` em um deles.

Em outro terminal, confira as respostas:

```bash
# Projeto 1
curl http://localhost:5000/health
curl -i http://localhost:5000/usuarios                                             # 401
curl -H "Authorization: Bearer token-de-teste" http://localhost:5000/usuarios      # 200, sem o campo senha

# Projeto 2
curl -i -X POST http://localhost:3000/api/checkout -H "Content-Type: application/json" \
  -d '{"usr":"Guilherme","eml":"gui@fullcycle.com.br","pwd":"senhaforte","c_id":2,"card":"4111222233334444"}'   # 201
curl -H "Authorization: Bearer token-de-teste" http://localhost:3000/api/admin/financial-report                 # 200

# Projeto 3
curl http://localhost:5000/tasks/stats
curl -X POST http://localhost:5000/login -H "Content-Type: application/json" \
  -d '{"email":"joao@email.com","password":"1234"}'                                # devolve o JWT
curl -H "Authorization: Bearer <JWT>" http://localhost:5000/tasks                  # 200
```

Compare também o resultado com o relatório do projeto em `reports/`, em especial a seção "Mudanças de contrato da API".

Para repetir o processo de forma automática, com nota por categoria, use o [avaliador da skill](evals/refactor-arch/README.md). O comando `run` consome seu plano ou créditos do Claude.
