# Refactor Arch

Skill para analisar e refatorar aplicações legadas de forma incremental e auditável. Antes de modificar o código, ela apresenta o que foi analisado, os problemas encontrados, o plano de refatoração, os riscos e as validações previstas. A refatoração só começa depois de uma confirmação explícita do usuário.

Compatível com Codex, GitHub Copilot e Claude Code por meio do formato aberto `SKILL.md`.

## O que a skill faz

O workflow possui três fases:

1. **Análise:** identifica stack, entry points, arquitetura atual, domínio, persistência, integrações e cobertura.
2. **Auditoria:** estabelece uma baseline, confirma anti-patterns e code smells, classifica severidades e propõe um plano incremental.
3. **Refatoração e validação:** executa somente o plano autorizado, valida cada incremento e compara o comportamento final com a baseline.

Durante a execução, o agente mostra cada passo no formato `FASE n — PASSO x/y` e mantém o estado em `docs/refactoring/workflow-state.md`. As Fases 1 e 2 não modificam código-fonte, configuração ou dependências do projeto.

## Pré-requisitos

- Codex, GitHub Copilot ou Claude Code com acesso aos arquivos do projeto.
- Permissão para criar os relatórios e, após a confirmação, modificar o projeto.
- Runtime, dependências e serviços exigidos pela aplicação para executar testes, boot e endpoints.
- Python 3 para usar o instalador e a descoberta automatizada incluídos na skill.

Python não é necessário para o agente carregar e ler a skill. Sem Python, faça a instalação manual descrita abaixo. A descoberta automatizada da Fase 1, executada por `scripts/codebase_disclosure.py`, ficará indisponível; na versão atual, isso impede a execução integral do workflow automatizado.

## Instalação automática

Na raiz deste repositório, execute:

```bash
python refactor-arch/scripts/install_skill.py \
  --agent all \
  --scope project \
  --project-root /caminho/do/projeto
```

Substitua `/caminho/do/projeto` pelo projeto que será analisado. O comando instala a skill nos diretórios de projeto dos três agentes.

Para instalar somente em um agente, substitua `all` por `codex`, `copilot` ou `claude`:

```bash
python refactor-arch/scripts/install_skill.py \
  --agent codex \
  --scope project \
  --project-root /caminho/do/projeto
```

Para uma instalação pessoal, disponível em todos os projetos do usuário:

```bash
python refactor-arch/scripts/install_skill.py \
  --agent codex \
  --scope user
```

O instalador não substitui uma cópia diferente sem autorização. Use `--check` para comparar a instalação com a fonte e `--force` somente quando quiser atualizá-la deliberadamente.

## Instalação manual, sem Python

Copie o diretório `refactor-arch` completo, preservando `SKILL.md`, `references/`, `templates/`, `scripts/` e `agents/`, para o local correspondente:

| Agente | Instalação no projeto | Instalação pessoal |
| --- | --- | --- |
| Codex | `.agents/skills/refactor-arch` | `~/.agents/skills/refactor-arch` |
| GitHub Copilot | `.github/skills/refactor-arch` | `~/.copilot/skills/refactor-arch` |
| Claude Code | `.claude/skills/refactor-arch` | `~/.claude/skills/refactor-arch` |

Exemplo para Codex em Linux ou macOS:

```bash
mkdir -p /caminho/do/projeto/.agents/skills
cp -R refactor-arch /caminho/do/projeto/.agents/skills/refactor-arch
```

No Windows, copie a pasta pelo Explorador de Arquivos ou use o equivalente no PowerShell. Depois da instalação, inicie uma nova sessão do agente. No Copilot CLI, também é possível executar `/skills reload`.

## Como usar

Abra o agente a partir do projeto que deseja analisar e invoque a skill:

### Codex

```text
Use $refactor-arch para analisar este projeto passo a passo.
Não modifique o código antes de apresentar o briefing da auditoria.
```

### GitHub Copilot

```text
Use a skill /refactor-arch para analisar este projeto passo a passo.
Não modifique o código antes de apresentar o briefing da auditoria.
```

### Claude Code

```text
/refactor-arch analise este projeto passo a passo.
Não modifique o código antes de apresentar o briefing da auditoria.
```

Também é possível informar escopo e identificador do relatório no primeiro pedido:

```text
Use a skill refactor-arch neste projeto.
Escopo: src/ e tests/.
Exclua migrations/ e arquivos gerados.
Use o identificador project-1 para o relatório.
Pare depois do briefing e aguarde minha autorização.
```

O identificador `project-1` produz o relatório `reports/audit-project-1.md`.

## O que acontece antes da refatoração

A skill deve apresentar:

- escopo analisado, cobertura e exclusões;
- arquitetura e fluxo atual da aplicação;
- testes, boot e endpoints executados na baseline;
- findings confirmados, evidências, severidades e impactos;
- candidatos descartados e itens não verificados;
- incrementos propostos e arquivos que poderão mudar;
- contratos que devem permanecer iguais;
- riscos, testes e estratégia de rollback.

Depois desse briefing, o agente deve parar e perguntar:

```text
A auditoria terminou. Você autoriza executar exatamente o plano apresentado
na Fase 3 e modificar este projeto? Responda "sim" ou "não".
```

Somente uma resposta afirmativa direta, enviada depois do briefing, autoriza a refatoração. Permissões de escrita, aprovações de ferramentas, modo automático, silêncio ou uma autorização dada antes do briefing não contam.

## Artefatos produzidos

Os arquivos são criados dentro do projeto analisado:

| Artefato | Finalidade |
| --- | --- |
| `docs/refactoring/workflow-state.md` | Fase, passo, decisões, cobertura e próxima ação permitida |
| `docs/refactoring/project-discovery.json` | Descoberta estruturada e confirmada do projeto |
| `docs/refactoring/hld-as-is.md` | Arquitetura existente antes da refatoração |
| `reports/audit-<identificador>.md` | Findings, severidades, evidências e plano proposto |
| `docs/refactoring/validation-report.md` | Comparação entre baseline e resultado final |

Resultados que não puderem ser comprovados são registrados como `NÃO VERIFICADO`, com o motivo.

## Interromper e retomar

Você pode interromper, corrigir o escopo ou pedir mais evidências em qualquer checkpoint. Para retomar em outra sessão, peça ao agente que use a skill e leia primeiro o estado salvo:

```text
Use a skill refactor-arch e retome a execução descrita em
docs/refactoring/workflow-state.md. Antes de continuar, confira se a revisão
e os arquivos analisados mudaram.
```

Se o projeto mudou desde o último checkpoint, o agente deve revalidar as evidências afetadas. Uma autorização anterior não cobre um plano materialmente diferente.

## Solução de problemas

### A skill não aparece

- Confirme se o arquivo se chama exatamente `SKILL.md`.
- Confirme se o diretório usado corresponde ao agente e contém a pasta `refactor-arch`.
- Reinicie a sessão do agente.
- No Copilot CLI, execute `/skills reload` e `/skills get refactor-arch`.
- Com Python disponível, execute o instalador com `--check`.

### O agente tentou alterar código antes da confirmação

Interrompa a execução. Peça para retornar à Fase 1 ou 2, atualizar `workflow-state.md`, apresentar o briefing completo e aguardar a confirmação. Alterações anteriores ao gate não fazem parte do fluxo autorizado da skill.

### Testes, boot ou endpoints não podem ser executados

A skill deve registrar o resultado como `NÃO VERIFICADO`, explicar o impedimento e continuar somente quando ainda houver evidência suficiente. Ela não deve declarar que endpoints funcionam sem execução real.

## Estrutura do pacote

```text
refactor-arch/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
├── scripts/
└── templates/
```

Detalhes de portabilidade e diretórios suportados estão em [references/compatibility.md](references/compatibility.md).
