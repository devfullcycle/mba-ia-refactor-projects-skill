# Compatibilidade e instalação

Esta skill segue o formato aberto Agent Skills: diretório com `SKILL.md`, frontmatter `name`/`description` e recursos relativos. O fluxo principal evita campos de frontmatter, comandos de invocação e ferramentas exclusivos de um produto.

## Diretórios reconhecidos

| Host | Projeto | Usuário |
| --- | --- | --- |
| Codex | `.agents/skills/refactor-arch` | `~/.agents/skills/refactor-arch` |
| GitHub Copilot | `.github/skills/refactor-arch` | `~/.copilot/skills/refactor-arch` |
| Claude Code | `.claude/skills/refactor-arch` | `~/.claude/skills/refactor-arch` |

O Copilot também reconhece skills de projeto em `.agents/skills` e `.claude/skills`, mas a instalação separada torna o teste de cada host explícito. Não mantenha as cópias manualmente: trate o diretório fonte `refactor-arch/` como canônico e reinstale com o script.

Fontes oficiais:

- Codex: <https://developers.openai.com/codex/skills>
- GitHub Copilot: <https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills>
- Claude Code: <https://code.claude.com/docs/en/skills>
- Especificação aberta: <https://agentskills.io/specification>

## Instalação determinística

A partir do repositório que contém o diretório fonte:

```bash
python refactor-arch/scripts/install_skill.py \
  --agent all \
  --scope project \
  --project-root /caminho/do/projeto
```

O script se recusa a substituir uma instalação existente sem `--force`. Use `--check` para comparar uma instalação com a fonte sem escrever:

```bash
python refactor-arch/scripts/install_skill.py \
  --agent codex \
  --scope project \
  --project-root /caminho/do/projeto \
  --check
```

Para instalação pessoal, use `--scope user`; `--project-root` não é necessário. Reinicie a sessão do host quando a skill não aparecer imediatamente. No Copilot CLI, também é possível executar `/skills reload`.

## Invocação

- Codex: mencione `$refactor-arch` ou selecione a skill no host.
- GitHub Copilot: solicite `Use a skill /refactor-arch ...`.
- Claude Code: use `/refactor-arch` ou descreva uma tarefa que corresponda à descrição.

Independentemente do host, a primeira execução deve anunciar o preflight e criar o estado do workflow. Se o agente começar a editar fontes antes do briefing e da confirmação, a skill não foi seguida corretamente.

## Metadados específicos

`agents/openai.yaml` melhora a apresentação no ecossistema OpenAI, mas não faz parte do contrato necessário ao Copilot ou ao Claude. Os outros hosts devem ignorá-lo. Não mova regras essenciais para esse arquivo.
