# Template Padronizado de Relatório de Auditoria (Fase 2)

Este documento estabelece a estrutura rigorosa que a Fase 2 (Auditoria) da skill `refactor-arch` deve gerar e exibir para o usuário, bem como salvar no arquivo correspondente em `reports/audit-project-<ID>.md`.

---

## Formato do Relatório

Todo relatório de auditoria gerado deve seguir fielmente o seguinte padrão Markdown:

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome-do-projeto>
Stack:   <Linguagem> + <Framework>
Files:   <X> analyzed | ~<Y> lines of code

## Summary
CRITICAL: <C> | HIGH: <H> | MEDIUM: <M> | LOW: <L>

## Findings

### [<SEVERITY>] <Nome do Anti-Pattern>
File: <caminho_do_arquivo>:<linha_inicio>-<linha_fim>
Description: <Descrição clara e objetiva do problema encontrado no código.>
Impact: <Impacto arquitetural, de segurança, de desempenho ou manutenibilidade.>
Recommendation: <Ação corretiva concreta a ser executada na Fase 3.>

[... repetir para cada finding ordenado obrigatoriamente por severidade: CRITICAL -> HIGH -> MEDIUM -> LOW ...]

================================
Total: <Total> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

---

## Regras de Preenchimento Obrigatórias

1. **Ordenação Decrescente de Severidade**:
   - Primeiro todos os findings **CRITICAL**
   - Depois todos os findings **HIGH**
   - Depois todos os findings **MEDIUM**
   - Por fim todos os findings **LOW**

2. **Precisão de Arquivo e Linhas**:
   - O campo `File:` deve apontar para o arquivo real e o intervalo de linhas exato onde a anomalia reside (ex.: `models.py:48-52` ou `src/utils.js:1-7`).

3. **Mínimo de Findings**:
   - O relatório deve conter **no mínimo 5 findings**, garantindo pelo menos 1 de severidade `CRITICAL` ou `HIGH`.

4. **Pausa para Confirmação Humana**:
   - A skill **NUNCA** deve iniciar a Fase 3 automaticamente. Ela deve imprimir a pergunta final:
     `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]`
     e aguardar a resposta explícita do usuário antes de criar ou modificar qualquer arquivo.

5. **Impact e Recommendation verificáveis**:
   - `Impact` descreve um cenário concreto e reproduzível (ator, caminho, consequência).
   - `Recommendation` cobre **todos** os sub-problemas citados na `Description`, uma ação por cláusula.

---

## Formato da Re-auditoria (anexada ao final da Fase 3)

Ao final da Fase 3 a skill acrescenta (ou substitui, em re-execuções) a seção abaixo no mesmo arquivo `reports/audit-project-<ID>.md`. A seção da auditoria inicial **nunca** é apagada.

```markdown
# Re-Auditoria Pós-Refatoração

================================
ARCHITECTURE AUDIT REPORT (POST-REFACTOR)
================================
Project: <nome-do-projeto>
Stack:   <Linguagem> + <Framework> (MVC Architecture)
Files:   <X> analyzed | ~<Y> lines of code

## Summary
RESOLVIDO: <n> | PARCIAL: <n> | NÃO RESOLVIDO: <n>
Remaining: CRITICAL: <C> | HIGH: <H> | MEDIUM: <M> | LOW: <L>

## Findings Status & Verification

### <n>. [<SEVERITY>] <Nome do Anti-Pattern> (<ID>)
Status: RESOLVIDO | PARCIAL | NÃO RESOLVIDO

Ledger da Recommendation:
| Ação | Recommendation (trecho) | Implementação escolhida | Evidência no código atual | OK |
|---|---|---|---|:---:|
| <ID>.a | "<trecho literal da Recommendation>" | <o que foi feito / opção escolhida> | `arquivo:linha` | ✔/✘ |
| <ID>.b | ... | ... | ... | ✔/✘ |

Verificação do Impact:
- Impact original: "<cenário do relatório inicial>"
- Varredura estática: `<comando de busca>` → <N> ocorrências (<onde>)
- Reprodução dinâmica: `<requisição/cenário executado>` → <status HTTP / estado observado>
- Conclusão: Impact <não reproduzível | ainda reproduzível porque ...>

[... repetir para todos os findings, na mesma ordem do relatório inicial ...]

## Validação de Regressão
- Boot: <comando> → <resultado>
- Endpoints principais: <lista de chamadas e status>
- Testes automatizados (se houver): <comando> → <resultado>

================================
Total: <N> remaining findings
================================
```

### Regras da Re-auditoria
- `Status: RESOLVIDO` exige **todas** as linhas do Ledger com `✔` **e** Impact não reproduzível.
- A coluna *Evidência* aponta para o código **atual**, com `arquivo:linha` conferido após reabrir o arquivo.
- Docstrings, comentários e mensagens de retorno não são evidência de correção.
- `Total: 0 remaining findings` só pode ser emitido se nenhum finding estiver `PARCIAL` ou `NÃO RESOLVIDO`.
