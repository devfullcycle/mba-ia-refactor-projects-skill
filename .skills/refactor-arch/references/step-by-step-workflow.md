# Protocolo step-by-step

Este protocolo torna a investigação compreensível antes de qualquer refatoração e cria checkpoints portáteis entre Codex, GitHub Copilot e Claude. Use comunicação textual e arquivos Markdown; não dependa de recursos exclusivos de um host.

## Ciclo de cada passo

Antes de executar um passo, apresente:

```text
FASE <n> — PASSO <x>/<total>: <nome>
Objetivo: <pergunta que este passo responderá>
Fontes: <arquivos, símbolos ou comandos previstos>
Saída: <evidência ou artefato esperado>
```

Depois de executar, apresente:

```text
RESULTADO DO PASSO <x>
Confirmado: <fatos com arquivo:linha ou comando/resultado>
Inferido: <hipóteses ainda não confirmadas>
Não verificado: <lacunas e motivo>
Cobertura: <componentes analisados, parciais, pendentes e excluídos>
Próximo: <passo seguinte e por que ele é necessário>
```

Se o host permite mensagens intermediárias, publique os blocos durante a execução. Caso não permita, conclua no máximo um passo autônomo por resposta, atualize `docs/refactoring/workflow-state.md` e devolva o checkpoint ao usuário. Nunca omita o gate humano por limitação da interface.

## Estado persistente

Crie `docs/refactoring/workflow-state.md` a partir do template da skill. Esse arquivo é o registro operacional da execução, não substitui o HLD, o relatório de auditoria nem o relatório de validação.

Atualize-o ao concluir cada passo com:

- revisão e dirty state observados;
- fase, passo e status;
- escopo e identificador do relatório;
- evidências produzidas e seus caminhos;
- cobertura e lacunas;
- decisões do usuário;
- próxima ação permitida.

Ao retomar uma execução, leia o estado, confira se a revisão ou os arquivos relevantes mudaram e revalide evidências afetadas. Não confie cegamente em um estado desatualizado.

## Briefing obrigatório antes da Fase 3

Apresente, em linguagem direta e nesta ordem:

1. **O que foi analisado:** escopo, cobertura, exclusões e profundidade alcançada.
2. **Como o sistema funciona hoje:** entry point, componentes, fluxo representativo, persistência e integrações.
3. **O que foi executado:** baseline de testes, boot e endpoints, com PASS, FAIL ou NÃO VERIFICADO.
4. **O que foi encontrado:** findings por severidade, causa raiz, evidência e impacto; separe candidatos descartados.
5. **O que se pretende alterar:** incrementos na ordem proposta e findings cobertos.
6. **Onde haverá alterações:** arquivos existentes previstos, arquivos novos e dependências/configurações afetadas.
7. **O que deve permanecer igual:** rotas, status, payloads, regras de negócio, persistência e efeitos colaterais.
8. **Como será provado:** testes por incremento, comparação final e rollback.
9. **O que ainda não se sabe:** riscos, serviços indisponíveis e itens não verificados.

O briefing deve ser consistente com o HLD e o relatório de auditoria. Não esconda detalhes relevantes apenas para tornar o plano mais curto.

## Gate humano portátil

Depois do briefing, faça somente a pergunta de autorização definida em `SKILL.md` e pare.

Aceite como confirmação apenas uma resposta direta do usuário que seja inequivocamente afirmativa, como `sim`, `autorizo` ou `pode executar o plano apresentado`. Uma confirmação com ressalvas altera o plano: incorpore as ressalvas, reapresente as partes afetadas e peça nova confirmação.

Não trate como confirmação:

- permissão de ferramenta, shell, filesystem ou modo autônomo;
- autorização dada antes de o briefing existir;
- resposta a outra pergunta;
- ausência de resposta;
- confirmação de outro projeto, escopo ou plano.

Registre no estado a decisão sem inventar citações. Se não houver canal interativo, marque `AGUARDANDO_APROVACAO`, informe como retomar e encerre.

## Checkpoint de incremento da Fase 3

Antes de cada incremento, mostre:

```text
INCREMENTO <n>: <objetivo>
Findings: <IDs>
Arquivos: <previstos>
Mudança: <responsabilidades antes/depois>
Contrato preservado: <comportamento observável>
Risco e rollback: <risco + como desfazer somente este incremento>
Validação: <comandos/casos>
```

Depois, informe arquivos realmente alterados, resumo do diff, testes e resultado. Se o incremento precisar exceder materialmente o plano aprovado, não o execute; volte ao briefing e ao gate.
