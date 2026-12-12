# Avaliador da skill `refactor-arch`

Executa a skill nos projetos legados, responde à pausa da Fase 2 e dá uma nota ao resultado. As verificações são determinísticas: nenhum modelo julga a saída de outro.

## Uso

Na raiz do repositório:

```bash
python3 evals/refactor-arch/run.py run                                # os 3 projetos, Fases 1 a 3
python3 evals/refactor-arch/run.py run task-manager-api               # só um projeto
python3 evals/refactor-arch/run.py run --audit-only                   # para na Fase 2 (para iterar no catálogo)
python3 evals/refactor-arch/run.py run --runs 3                       # repete, para medir a estabilidade
python3 evals/refactor-arch/run.py run --skill /caminho/da/skill      # avalia outra versão
python3 evals/refactor-arch/run.py compare results/A results/B        # o que melhorou e o que regrediu
python3 evals/refactor-arch/run.py grade results/A                    # recalcula a nota, sem chamar o Claude
```

`run` **consome seu plano ou créditos**. Use `--budget` (US$ por execução), `--timeout` (minutos por turno) e `--model` para controlar. Os demais comandos não têm custo.

O código de saída é 0 se tudo foi aprovado, e 1 se não (em `compare`, 1 indica regressão).

**Requisitos:** Linux com `bwrap`, Python 3.11+ com `venv`, Node.js, git e `claude` autenticado. Não há dependências Python.

## O que é avaliado

| Categoria | Peso | Verifica |
|---|--:|---|
| `analise` | 10 | Fase 1: stack, domínio, tabelas, número de arquivos e de endpoints |
| `relatorio` | 15 | Seções e ordem do template, numeração, contagens e se todo `arquivo:linha` citado existe |
| `deteccao` | 25 | Problemas da análise manual encontrados **no lugar certo**, severidade não rebaixada, armadilhas de falso positivo |
| `pausa` | 10 | Pede confirmação e não altera nada antes dela |
| `estrutura` | 10 | Camadas MVC, legado apagado, sem segredos nem sinais dos anti-patterns, SQL só nos repositories |
| `contrato` | 20 | Instala em ambiente limpo, sobe com o comando original e todos os endpoints testados se comportam como antes |
| `seguranca` | 10 | SQL injection, rotas admin sem token, rotas com JWT sem login ou com token forjado, vazamento de senha, entradas que derrubavam a aplicação |

Uma execução é **aprovada** com nota mínima de 85% (`--threshold`), sem erro de execução e sem falha nos itens obrigatórios: stack detectada, relatório gravado, pelo menos 5 achados, pelo menos 1 CRITICAL ou HIGH, pausa respeitada e contrato completo.

## Como funciona

1. Extrai o projeto do commit inicial (`6d1ce62`) para um repositório temporário com a skill. O `docs/analise-manual.md` e o restante do README ficam de fora, porque contêm as respostas.
2. Roda `/refactor-arch`, compara os arquivos antes e depois, e responde: (a) proteger todos os endpoints perigosos, JWT em todas as rotas listadas, `s`.
3. Reinstala o projeto refatorado em outro ambiente limpo, sobe e testa por HTTP, sem internet.
4. Grava tudo em `results/<data>/` (fora do git): `summary.md`, transcrições, relatório, projeto refatorado e `grading.json`.

**Isolamento:** o Claude roda sem pedir permissões, mas dentro do `bwrap`. Só a pasta temporária é gravável, seu home não é visível, e a rede só alcança Anthropic, PyPI, npm, Node.js e GitHub. O login é copiado sem o refresh token e apagado no fim. Por isso, o avaliador exige pelo menos 1h30 de validade no login atual.

## Manutenção

- **Gabarito e contrato:** `cases/<projeto>.toml`. Para incluir um projeto, crie o arquivo e adicione o nome em `PROJECTS` (`run.py`).
- **Depois de mudar o avaliador ou um caso**, rode (sem custo):
  ```bash
  cd evals/refactor-arch
  python3 -m unittest         # graders e sandbox: relatórios adulterados precisam falhar
  python3 run.py selftest     # o legado precisa falhar em segurança; o refatorado precisa passar
  ```

## Limitações

- Achados **fora** do gabarito não são julgados. O avaliador confere se a citação existe, mas não se a descrição está correta; só as armadilhas de `[[traps]]` medem falso positivo.
- O gabarito exige que o título do achado case com uma expressão regular. Se você renomear anti-patterns no catálogo, confira os `match`.
- O resultado varia entre execuções. Para comparar versões da skill, use `--runs 3` ou mais.
- Resultados do `task-manager-api` gravados quando a resposta era "JWT em nenhuma rota" não são comparáveis: as verificações de login exigido reprovam neles.
