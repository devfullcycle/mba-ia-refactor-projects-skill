# Refactoring Workflow State

| Campo | Valor |
| --- | --- |
| Projeto | <nome e caminho> |
| Revisão inicial | <branch, commit e dirty state> |
| Identificador do relatório | <identificador usado em reports/audit-identificador.md> |
| Escopo autorizado | <diretórios, componentes e exclusões> |
| Fase atual | <1, 2 ou 3> |
| Passo atual | <número e nome> |
| Status | EM_ANDAMENTO / BLOQUEADO / AGUARDANDO_APROVACAO / CONCLUÍDO |
| Última atualização | <data e hora com fuso> |

## Checkpoints

| Fase.Passo | Status | Resultado e evidência | Artefatos | Próximo passo |
| --- | --- | --- | --- | --- |
| 1.1 | <status> | <resumo com caminhos/linhas> | <caminhos> | <ação> |

## Cobertura atual

| Componente | Profundidade | Estado | Evidências ou justificativa |
| --- | --- | --- | --- |
| <componente> | <L0–L4> | Pendente / Parcial / Analisado / Excluído | <referências> |

## Decisões e autorizações

| Momento | Decisão do usuário | Escopo da decisão | Efeito no workflow |
| --- | --- | --- | --- |
| <data/hora> | <resumo fiel> | <projeto/plano> | <prosseguir, revisar ou parar> |

## Lacunas e bloqueios

- <item NÃO VERIFICADO, motivo e impacto>

## Próxima ação permitida

<uma única ação ou `Nenhuma: aguardando aprovação do usuário`.>

<!-- Remova os placeholders conforme preencher. Não registre segredos nem cole saídas extensas. -->
