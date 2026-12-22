# Template do relatório de auditoria

Use exatamente esta estrutura. Os títulos ficam em inglês, e o conteúdo, em português.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do diretório do projeto>
Stack:   <linguagem> + <framework e versão>
Files:   <N> analyzed | ~<linhas> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] AP-01: <título específico do problema>
File: <caminho>:<início>-<fim>, <caminho>:<início>-<fim>
Description: <o que o código faz, citando a função ou rota>
Impact: <consequência concreta neste projeto>
Recommendation: <correção e transformação T-NN do playbook>
Contract: <somente se a correção afeta uma resposta: a diferença permitida pelas guidelines, ou o que fica como pendência>

### [HIGH] AP-08: ...

================================
Total: <n> findings
================================
```

## Regras

- **Ordem:** CRITICAL, HIGH, MEDIUM, LOW. Dentro da severidade, o maior impacto primeiro.
- **Código:** use o `AP-NN` do catálogo. Um problema real fora do catálogo recebe `AP-00`, com a severidade justificada em `Impact`.
- **`File`:** caminho relativo à raiz do projeto e linhas reais. Para uma linha só, `arquivo:12`. Não use reticências nem "e outros".
- **Agrupamento:** a mesma causa em vários pontos é um único finding com todos os locais relevantes. Causas diferentes são findings separados, mesmo com o mesmo código.
- **Contagens:** cada número do `Summary` é igual à quantidade de findings daquela severidade, e o total é a soma.
- **Segredos:** cite o local, mas não copie o valor de senha, chave ou token para o relatório.
- **Severidade:** a do catálogo. Só altere quando o contexto justificar, e explique em `Impact`.
