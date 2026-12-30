# Template do relatório de auditoria

Salve como `reports/audit-<identificador>.md`, usando exatamente o identificador definido no preflight. Por exemplo, `project-1` gera `reports/audit-project-1.md`. Remova instruções e placeholders da versão final.

```markdown
# Architecture Audit Report — <projeto>

| Campo | Valor |
| --- | --- |
| Revisão | <branch/commit e dirty state> |
| Stack | <linguagem + framework + persistência> |
| Escopo | <diretórios/componentes> |
| Cobertura | <N analisados de M elegíveis; exclusões> |
| Baseline | <PASS/FAIL/NÃO VERIFICADO + referência> |

## Summary

CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n> | Total: <n>

## Findings

### [CRITICAL] ARC-001 — <título específico>

- **Categoria:** <AP-ID ou categoria contextual>
- **Local:** `caminho/arquivo.ext:linha-inicial-linha-final`
- **Evidência:** <o que o código comprovadamente faz; sem segredo literal>
- **Impacto:** <consequência e alcance>
- **Recomendação:** <resultado desejado, proporcional ao contexto>
- **Validação sugerida:** <teste que prova a correção>
- **Confiança:** Confirmado

<!-- repetir em ordem CRITICAL, HIGH, MEDIUM, LOW -->

## Deprecated APIs

| API/dependência | Local/versão | Evidência de depreciação | Substituto | Finding |
| --- | --- | --- | --- | --- |
| <ou “Nenhuma confirmada”> | | | | |

## Coverage and limitations

- **Analisados:** <componentes>
- **Parciais/pendentes:** <componentes e motivo>
- **Excluídos:** <gerados, vendors etc.>
- **Não verificado:** <serviços/comandos indisponíveis>

## Proposed refactoring sequence

1. <incremento, findings cobertos, risco e validação>

## Phase gate

Nenhum arquivo-fonte foi modificado durante as Fases 1 e 2.
```

IDs devem ser estáveis dentro do relatório. Não use checkmarks para verificações não executadas. Se não houver API deprecated confirmada, mantenha a seção e declare isso explicitamente.
