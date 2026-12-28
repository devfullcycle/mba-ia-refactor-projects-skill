---
name: refactor-arch
description: Analisa e refatora incrementalmente aplicações legadas, com walkthrough passo a passo, achados rastreáveis, briefing e confirmação antes de alterar código, e validação de contratos. Use para auditoria arquitetural, code smells, segurança ou separação MVC adequada à stack; não use para mudanças funcionais sem objetivo arquitetural.
---

# Refatoração arquitetural

Conduza o trabalho em três fases sequenciais e visíveis. Preserve contratos observáveis e regras de negócio; MVC é uma separação de responsabilidades, não uma árvore de pastas rígida.

## Acompanhamento step-by-step

Leia [references/step-by-step-workflow.md](references/step-by-step-workflow.md) antes de qualquer análise e aplique-o em todas as fases.

- Antes de agir, publique `FASE n — PASSO x/y`, objetivo, fonte que será consultada e saída esperada.
- Depois de agir, publique resultado, evidências, incertezas e próximo passo. Diferencie `CONFIRMADO`, `INFERIDO` e `NÃO VERIFICADO`.
- Mantenha `docs/refactoring/workflow-state.md` a partir de [templates/workflow-state.md](templates/workflow-state.md). Atualize-o ao concluir cada passo para permitir revisão, interrupção e retomada por qualquer agente compatível.
- Nunca execute silenciosamente uma fase inteira. Agrupe apenas leituras independentes e preserve um checkpoint compreensível para cada passo.
- Permita que o usuário interrompa, corrija o escopo ou peça evidências adicionais em qualquer checkpoint.

## Portabilidade

As instruções usam o formato aberto `SKILL.md` e não dependem de comandos exclusivos de um host. Para instalar ou verificar a skill no Codex, GitHub Copilot ou Claude, leia [references/compatibility.md](references/compatibility.md). Durante uma auditoria/refatoração comum, não carregue esse guia.

## Regras invariantes

- Resolva `PROJECT_ROOT` e `SKILL_ROOT` antes de executar comandos.
- Leia [references/progressive-disclosure.md](references/progressive-disclosure.md) antes da investigação e aumente a profundidade apenas quando houver uma pergunta concreta.
- Respeite `.gitignore`; exclua dependências, artefatos gerados e segredos dos resultados.
- Trate scanners e padrões textuais como pistas. Confirme cada finding no código e cite caminho e linhas exatas.
- Registre arquivos analisados, pendentes e excluídos. Não alegue cobertura total sem evidência.
- Nunca incorpore à skill nomes, stacks, rotas, entidades, domínios ou regras da aplicação analisada. Salve evidências e artefatos somente no `PROJECT_ROOT`.
- Não modifique código, configuração ou dependências nas Fases 1 e 2.
- Estabeleça a baseline executável antes da refatoração. Preserve status, payloads, efeitos colaterais e regras de negócio, salvo autorização explícita para mudar contratos.
- Não force MVC quando a stack já oferece separação equivalente. Mapeie responsabilidades para os conceitos nativos do framework.

## Fase 1 — Análise do projeto

1. **Preflight:** resolva raízes, escopo, exclusões, revisão Git, identificador do relatório e restrições. Crie o estado do workflow sem alterar fontes.
2. **Inventário:** leia [references/discovery.md](references/discovery.md) e execute:

   ```bash
   python "$SKILL_ROOT/scripts/codebase_disclosure.py" discover --root "$PROJECT_ROOT"
   ```

3. **Stack e execução:** confirme seletivamente manifests, versões, entry points e comandos de build, teste e boot.
4. **Arquitetura e domínio:** confirme rotas, fluxos representativos, responsabilidades, persistência, integrações e limites. Use `symbols` e `inspect` apenas quando a pergunta atual exigir.
5. **Artefatos As-Is:** gere `docs/refactoring/project-discovery.json` com o resultado confirmado e `docs/refactoring/hld-as-is.md` usando [templates/hld-as-is.md](templates/hld-as-is.md). Não inclua valores de segredos.
6. **Checkpoint da Fase 1:** apresente o resumo obrigatório de descoberta, cobertura, hipóteses e lacunas. Explique em linguagem direta quais componentes e fluxos serão auditados na Fase 2.

Não avance enquanto stack, entry point e estratégia de baseline não estiverem suficientemente confirmados.

## Fase 2 — Auditoria

1. **Critérios:** leia [references/severity-classification.md](references/severity-classification.md), [references/anti-patterns.md](references/anti-patterns.md) e [references/audit-report-template.md](references/audit-report-template.md). Declare as categorias aplicáveis ao escopo.
2. **Baseline:** registre comandos disponíveis, resultado de testes, boot e smoke tests seguros dos endpoints. Se algo não puder ser executado, registre `NÃO VERIFICADO` e o motivo.
3. **Inspeção:** cruze evidências confirmadas com o catálogo por componente ou fluxo. Ao concluir cada bloco, apresente achados candidatos, descartados e pendentes.
4. **Consolidação:** deduplique pela causa raiz, ordene por CRITICAL, HIGH, MEDIUM e LOW e gere `reports/audit-<identificador>.md`. Use exatamente o identificador definido no preflight; por exemplo, `project-1` gera `reports/audit-project-1.md`.
5. **Plano proposto:** converta somente findings confirmados em incrementos, com arquivos previstos, contrato preservado, risco, teste e rollback.
6. **Briefing pré-refatoração:** apresente o walkthrough definido no protocolo step-by-step: escopo e cobertura, arquitetura As-Is, baseline, findings, sequência proposta, arquivos que podem mudar, contratos preservados, riscos e itens não verificados.
7. **Gate humano:** pare e pergunte isoladamente: `A auditoria terminou. Você autoriza executar exatamente o plano apresentado na Fase 3 e modificar este projeto? Responda "sim" ou "não".`

Somente uma resposta afirmativa direta do usuário após o briefing libera a Fase 3. Aprovação de ferramenta, modo automático, permissão de escrita, mensagem anterior ou silêncio não contam. Resposta ambígua ou negativa mantém o estado `AGUARDANDO_APROVACAO` e encerra sem alterar fontes. Em execução não interativa, gere os artefatos e pare nesse estado. Se projeto, escopo, contratos ou plano mudarem materialmente, apresente novo briefing e solicite nova confirmação.

## Fase 3 — Refatoração e validação

Inicie somente após confirmação explícita registrada no estado do workflow.

1. **Preparar:** leia [references/mvc-pattern.md](references/mvc-pattern.md), [references/refactoring-strategy.md](references/refactoring-strategy.md) e [references/validation.md](references/validation.md). Revalide o primeiro incremento aprovado.
2. **Executar incremento:** antes de editar, mostre finding, arquivos, mudança, contrato, risco, teste e rollback. Implemente o menor incremento coerente e invalide evidências afetadas.
3. **Validar incremento:** rode o teste mais próximo, inspecione o diff e publique `PASS`, `FAIL` ou `NÃO VERIFICADO`. Em falha, pare e corrija ou reverta somente o incremento.
4. **Repetir:** avance um incremento por vez. Não introduza correções fora do plano sem novo briefing e autorização.
5. **Validar o conjunto:** execute build/testes, inicialize a aplicação e repita os smoke tests da baseline. Compare rotas, status, payloads essenciais e efeitos persistentes.
6. **Encerrar:** gere `docs/refactoring/validation-report.md` e apresente estrutura final, findings resolvidos/pendentes, resultados comprovados, regressões e limitações.

Nunca declare “zero anti-patterns”, “todos os endpoints funcionam” ou equivalentes sem executar verificações que sustentem a afirmação.
