# Auditoria arquitetural — ecommerce-api-legacy

| Campo | Valor |
| --- | --- |
| Revisão | `feature/refactor-ecommerce-api-legacy` em `d61895d5c5e000c750c875a5b1069f8d68b109a8`. `.agents/` já estava sem rastreamento. |
| Stack | CommonJS, Node.js v22.23.5, Express 4.22.1 e sqlite3 5.1.7 observados |
| Escopo | Bootstrap, checkout, relatório financeiro, exclusão, persistência e proteção na camada HTTP |
| Cobertura | 3 de 3 fontes JavaScript elegíveis, mais manifest, lockfile, README e exemplos HTTP |
| Arquitetura | [HLD As-Is](../docs/refactoring/hld-as-is.md) e [inventário confirmado](../docs/refactoring/project-discovery.json) |
| Baseline | PASS em sintaxe, boot isolado e casos HTTP abaixo |

## Baseline

| Verificação | Resultado | Evidência |
| --- | --- | --- |
| Sintaxe e scripts | PASS | `node --check` nas três fontes. `npm run` listou `start`. |
| Build e suíte do projeto | NÃO VERIFICADO | Sem scripts de build ou teste e sem suíte elegível encontrada. |
| Boot | PASS | `src/app.js` carregado no Node. O harness ajustou apenas o bind para `127.0.0.1` em porta efêmera. Usou as dependências já instaladas e encerrou o processo ao final. |
| Relatório inicial | PASS | `200`, JSON. Clean Architecture com receita 997 e um aluno. Docker com receita 0 e nenhum aluno. |
| Checkout inválido ou curso ausente | PASS | Corpo vazio retornou `400 Bad Request`. Curso ausente retornou `404 Curso não encontrado`. |
| Recusa e novo aceite | PASS | Recusa retornou `400 Pagamento recusado`. Os totais ficaram iguais aos seeds. Aceite posterior com o mesmo e-mail e outro nome reaproveitou o usuário criado antes da recusa, confirmado no relatório. |
| Checkout aceito | PASS | Para usuário reaproveitado e usuário novo, retornou `200` com `msg: "Sucesso"` e IDs de matrícula 2 e 3 na instância de teste. O relatório passou a exibir receitas 1994 e 497, respectivamente para Clean Architecture e Docker. |
| Exclusão e relatório subsequente | PASS | A exclusão do usuário da fixture e de um ID ausente retornou `200` e a mesma mensagem textual. O relatório preservou receita e matrícula do usuário excluído, exibido como `Unknown`. |
| Ordem | Observada | Docker veio antes de Clean Architecture no relatório inicial. Após dois aceites, Clean Architecture veio antes de Docker. Nenhuma garantia de ordem foi estabelecida. |

Fixture sintética e banco em memória. O smoke exercitou casos usuais de contrato. A trilha de auditoria e o cache foram verificados por leitura, sem inspeção direta de suas gravações em runtime.

## Achados

**CRITICAL 1 · HIGH 4 · MEDIUM 4 · LOW 1 · Total 10.**

### [CRITICAL] ARC-001 — Rotas sensíveis sem controle local

- **Categoria e local** AP-03. `src/app.js:5–12` e `src/AppManager.js:80–83,131–136`.
- **Confirmado** O Express monta o relatório financeiro e a exclusão de usuário sem middleware local de autenticação ou autorização. O relatório inclui nomes e valores.
- **Impacto** A proteção dessas operações depende da fronteira externa quando houver uma. A distribuição e os controles externos são **NÃO VERIFICADOS**.
- **Direção e validação** Definir os papéis responsáveis e introduzir autorização na fronteira HTTP em trabalho aprovado separadamente. Validar permissões e os novos status acordados em testes defensivos de política.

### [HIGH] ARC-002 — HTTP, regras e persistência acoplados ao gerenciador

- **Categoria e local** AP-04, AP-05, AP-13 e AP-15. `src/app.js:8–10` e `src/AppManager.js:5–21,25–137`.
- **Confirmado** A classe instancia SQLite, prepara dados, registra rotas, aplica regras de pagamento e monta respostas e relatório. Os handlers usam SQL e `req`/`res` na mesma cadeia de callbacks.
- **Impacto** **INFERIDO:** alterar o transporte, o esquema ou a política de checkout amplia o risco de regressão. Testar regras isoladamente exige carregar ou simular HTTP e banco.
- **Direção e validação** Compor dependências no bootstrap e extrair handlers e operações com interfaces pequenas. Rodar as mesmas verificações HTTP, de retorno e de estado antes e depois de cada extração.

### [HIGH] ARC-003 — Registro de dados sensíveis no pagamento

- **Categoria e local** AP-06 e AP-16. `src/AppManager.js:43–46` e `src/utils.js:1–7`.
- **Confirmado** O handler envia ao console o campo de cartão recebido e um valor literal de configuração associado ao gateway. O código de decisão de pagamento é local.
- **Impacto** O registro pode levar dados recebidos a coletores de logs. A retenção, a exposição real e a validade da chave são **NÃO VERIFICADAS**.
- **Direção e validação** Propor registro com campos permitidos e retirar valores literais sem consumidor legítimo. Verificar a saída de log com valores sintéticos e usar uma fixture que detecte sua presença acidental.

### [HIGH] ARC-004 — Representação de senha definida pelo próprio projeto

- **Categoria e local** AP-06. `src/AppManager.js:66–71` e `src/utils.js:17–22`.
- **Confirmado** A criação de usuário usa uma senha padrão quando não há valor informado e grava em `users.pass` o resultado de uma transformação própria.
- **Impacto** A criação de usuários depende de uma política implícita de credenciais. O projeto analisado não registra rota de autenticação que verifique esse campo.
- **Direção e validação** Definir se o checkout deve criar credenciais e, caso necessário, usar mecanismo estabelecido da biblioteca aprovada para armazenamento de senhas. Validar criação, compatibilidade com consumidores identificados e comportamento de registros legados com dados sintéticos.

### [HIGH] ARC-005 — Escritas dependentes no checkout sem unidade atômica

- **Categoria e local** AP-07. `src/AppManager.js:43–61,66–74`.
- **Confirmado** Usuário, matrícula, pagamento e auditoria são gravados em etapas sem transação explícita. O retorno por recusa ocorre depois da criação do usuário quando ele é novo, comportamento confirmado no smoke.
- **Impacto** **INFERIDO:** uma falha de pagamento depois da matrícula pode deixar uma gravação parcial. Falha induzida e concorrência são **NÃO VERIFICADAS**.
- **Direção e validação** Caracterizar falhas e aprovar o limite transacional e a política para usuário criado antes da recusa. Validar injeção de falhas de persistência, duas solicitações concorrentes e efeitos da recusa em SQLite isolado.

### [MEDIUM] ARC-006 — Consultas multiplicadas no relatório

- **Categoria e local** AP-09. `src/AppManager.js:83–106`.
- **Confirmado** No caminho de sucesso, o código executa uma consulta de cursos, uma por curso e duas por matrícula. Para C cursos e M matrículas, são `1 + C + 2M` consultas.
- **Impacto** **INFERIDO:** o volume de trabalho cresce com cursos e matrículas. Latência e volume reais são **NÃO VERIFICADOS**.
- **Direção e validação** Considerar leitura em lote depois de caracterizar ordem, pagamentos múltiplos, matrículas sem usuário e cursos vazios. Comparar conteúdo, ordem observada quando relevante e contagem de consultas.

### [MEDIUM] ARC-007 — Falhas de persistência recebem tratamento desigual

- **Categoria e local** AP-11. `src/AppManager.js:37–41,57–60,83–106,131–135`.
- **Confirmado** A consulta do curso reúne erro e ausência sob `404`. O relatório trata o erro da consulta inicial e ignora erros em callbacks internos. O resultado da gravação de auditoria e o erro da exclusão são ignorados pelo código.
- **Impacto** Uma resposta pode esconder uma falha interna. Formato exato de resposta, término do processo e estado após falhas internas são **NÃO VERIFICADOS** em runtime.
- **Direção e validação** Caracterizar as falhas em testes isolados. Elaborar um mapeamento explícito de falhas para revisão antes de alterar status, corpo ou política de auditoria.

### [MEDIUM] ARC-008 — Validação do checkout concentrada em presença

- **Categoria e local** AP-10. `src/AppManager.js:28–38,43–48,66–69`.
- **Confirmado** O handler verifica a presença de quatro campos e usa os valores em operações de curso, pagamento e criação de usuário. A validação atual não declara tipos nem formato.
- **Impacto** **INFERIDO:** é difícil estabilizar respostas de erro para entrada malformada e mudar as regras sem afetar clientes legados.
- **Direção e validação** Primeiro preservar o adaptador HTTP e os nomes originais. Propor tipos e respostas apenas após caracterização de entradas e aprovação da mudança de contrato.

### [MEDIUM] ARC-009 — Exclusão deixa histórico sem referência de usuário

- **Categoria e local** Integridade referencial. `src/AppManager.js:12–16,104–115,131–136`.
- **Confirmado** A exclusão modifica a tabela de usuários. O histórico retido continua no relatório com `Unknown` e o valor anterior, confirmado no smoke.
- **Impacto** A relação com o usuário deixa de existir. A retenção do histórico pode ser desejada. A política de retenção e anonimização é **NÃO VERIFICADA**.
- **Direção e validação** Formalizar a política de exclusão e retenção antes de alterar o schema. Cobrir exclusão existente, ausente e preservação de receita.

### [LOW] ARC-010 — Estado de módulo com responsabilidade pouco definida

- **Categoria e local** AP-08. `src/utils.js:9–15,25` e `src/AppManager.js:2,57–60`.
- **Confirmado** O checkout atualiza o cache por usuário em escopo de módulo. Nenhuma leitura foi encontrada nas três fontes analisadas. `totalRevenue` é declarado, exportado e importado sem uso no fluxo.
- **Impacto** **INFERIDO:** o ciclo de vida implícito dificulta isolamento de instâncias. Consumidores externos e impacto de memória são **NÃO VERIFICADOS**.
- **Direção e validação** Tornar explícito o acesso ao cache no checkout mantendo a implementação legada. Verificar a mesma chamada, chave e valor de cache com teste de colaboração. Avaliar remoção só depois de mapear consumidores.

## Depreciações e candidatos descartados

| Candidato | Resultado |
| --- | --- |
| API deprecated alcançável | Nenhuma confirmada nas fontes e no boot observado. O lockfile marca nove dependências transitivas, incluindo `glob@7.2.3` e `tar@6.2.1`. A utilização de APIs depreciadas pelo projeto e o impacto não foram verificados. |
| Integração ativa de pagamento ou SMTP | Descartada nas fontes analisadas. O pagamento é decidido localmente, e a configuração SMTP não tem consumidor identificado. |
| Interpolação de entradas no texto das consultas analisadas | Descartada por leitura. Os parâmetros externos dos caminhos revisados são vinculados por argumentos de SQLite. |
| Credenciais comprovadamente ativas | NÃO VERIFICADO. O relatório registra literais de configuração e o caminho ao log em ARC-003, sem afirmar validade fora do código. |

## Cobertura e limitações

- **Analisados** `src/app.js`, `src/AppManager.js` e `src/utils.js`, com rastreio entre os módulos. `package.json`, `package-lock.json`, `README.md` e `api.http` consultados para escopo, stack, inicialização e contratos.
- **Excluídos** Projetos irmãos, regras internas da skill como objeto de auditoria, código de dependências, arquivos ignorados, artefatos gerados e valores de segredos.
- **NÃO VERIFICADO** Concorrência, falhas induzidas, carga, ordem contratual das listas, política de autenticação externa, consumidores do campo de senha, retenção e serviços fora do repositório.

## Plano proposto para a Fase 3

O objetivo é criar pontos de teste e reduzir o acoplamento entre Express, casos de uso e SQLite. O recorte de implementação cobre ARC-002 e parte de ARC-010. A caracterização produzida também orienta as decisões sobre ARC-005 a ARC-009. Os demais achados têm encaminhamento e validação indicados acima. A aprovação do plano autoriza somente os quatro incrementos desta seção.

### 1. Fixar os contratos observados

- **Achados** ARC-002, ARC-005, ARC-006, ARC-007, ARC-008 e ARC-009.
- **Arquivos** Novo `test/contracts.test.js`. Usar `node:test` e o harness de boot local, sem dependência adicional.
- **Mudança** Automatizar os casos da baseline e registrar status, tipo de conteúdo, corpo essencial e mudanças visíveis no relatório. Usar fixtures sintéticas e nova instância por cenário que exige isolamento. Checar as sequências das fixtures de referência e registrar a ordem separadamente do conteúdo.
- **Contrato** Três rotas, respostas em texto ou JSON, chaves e efeitos de persistência observados.
- **Risco e teste** Seeds e IDs podem vazar entre cenários. Executar `node --test test/contracts.test.js` duas vezes com processos isolados e comparar os resultados. Uma diferença sem explicação bloqueia as extrações.
- **Rollback** Reverter o diff do novo teste.

### 2. Extrair a composição do banco e o fluxo de exclusão

- **Achados** ARC-002, ARC-007 e ARC-009.
- **Arquivos** `src/app.js`, `src/AppManager.js`; novos `src/database.js` e `src/deleteUserHandler.js`.
- **Mudança** Mover a criação da conexão e os seeds para `database.js`, mantendo o agendamento original. Injetar a mesma conexão no gerenciador pelo bootstrap. Isolar o adaptador HTTP de exclusão e receber nele a operação de exclusão por callback. Manter o bootstrap como composição das dependências.
- **Contrato** Mesmo comando de boot, porta padrão, mesma instância SQLite em memória por processo, mesmos seeds, SQL de exclusão, resposta textual e retenção.
- **Risco e teste** Alterar a ordem de inicialização ou criar mais de uma conexão quebra o relatório inicial. Rodar checagem sintática, suíte de contratos e exclusão de existente e ausente. Conferir que a receita e a matrícula vêm da mesma conexão após a exclusão.
- **Rollback** Reverter o diff deste incremento e remover somente os módulos que ele criou, mantendo o teste do incremento 1.

### 3. Isolar a geração do relatório

- **Achados** ARC-002, ARC-006 e ARC-007. Este incremento cria o ponto de teste para otimização futura.
- **Arquivos** `src/AppManager.js`; novo `src/financialReport.js`, com montagem do relatório independente de `req`/`res`; `test/contracts.test.js` se a caracterização precisar de uma fixture adicional.
- **Mudança** Extrair a operação de leitura que recebe a conexão, mantendo consultas, ordem de agendamento dos callbacks, agregação e ponto de tradução para resposta HTTP.
- **Contrato** Mesmos campos `course`, `revenue`, `students[].student` e `students[].paid`. Preservar cursos vazios, matrícula sem usuário, soma apenas de `PAID` e semântica de seleção de pagamento. Conservar a montagem pela ordem de conclusão atual.
- **Risco e teste** Paralelizar, ordenar ou juntar linhas nesta etapa pode mudar as listas e os totais. Rodar contratos de relatório inicial, após compra e após exclusão. Comparar conteúdo e sequência nas fixtures de referência.
- **Rollback** Reverter a extração do relatório e seus ajustes de teste, mantendo a composição do banco e a exclusão extraída.

### 4. Isolar o caso de uso de checkout

- **Achados** ARC-002 e ARC-010. Mantém os comportamentos catalogados em ARC-003, ARC-004, ARC-005, ARC-007 e ARC-008 até uma decisão específica.
- **Arquivos** `src/AppManager.js`, `src/app.js`; novo `src/checkout.js` e, se necessário para testar os efeitos internos, `test/checkout.test.js`.
- **Mudança** Manter leitura do corpo e conversão para resposta no handler. Mover a coordenação de curso, usuário, pagamento simulado, matrícula, auditoria e cache para uma operação que recebe a conexão e os colaboradores existentes. Passar o atual `logAndCache` pela composição, preservando a implementação e seu estado. Manter callbacks do sqlite3 durante a extração para preservar o ID retornado por `lastID` e a ordem das operações.
- **Contrato** Preservar os campos `usr`, `eml`, `pwd`, `c_id` e `card`, critérios atuais, status e textos, vinculação por e-mail, criação de usuário antes da recusa quando aplicável, ordem das gravações, continuidade quando o callback de auditoria recebe erro e passagem de chave e título ao cache. Manter a chave `enrollment_id` com o ID da matrícula.
- **Risco e teste** O maior risco é trocar a origem do ID, antecipar uma resposta ou mover a criação relativa à recusa. Rodar a suíte HTTP e, para as colaborações internas, checar a sequência do checkout aceito e da recusa com fixtures isoladas. Conferir a receita por curso e o efeito no cache.
- **Rollback** Reverter apenas os diffs de checkout e seus testes, preservando banco, exclusão e relatório já validados.

### Análise de ordem e aceite

A sequência começa pela caracterização porque o projeto não tem suíte e dois efeitos pouco óbvios foram comprovados em runtime. Extrair exclusão e composição primeiro reduz a superfície inicial. Em seguida, o relatório separa a leitura sem antecipar uma otimização que poderia mudar a ordenação. O checkout fica por último porque concentra gravações encadeadas e respostas dependentes de callback. Uma reescrita conjunta tornaria difícil localizar e reverter a origem de uma divergência.

O aceite de cada incremento exige verificar seu diff, rodar `node --check` nas fontes afetadas e executar `node --test`. No fechamento, repetir o boot e os casos HTTP, comparando status, representações, IDs retornados, receitas, comportamento de recusa e histórico após exclusão. Os casos não caracterizados devem permanecer sinalizados. Uma divergência de contrato interrompe a sequência para correção ou rollback do último incremento.

### Decisões fora desta execução

| Achados | Decisão pendente | Efeito de implementar agora |
| --- | --- | --- |
| ARC-001 | Confirmar a fronteira de autenticação e quem pode consultar ou excluir | Controle local pode ajustar consumidores e introduzir `401`/`403` |
| ARC-003 e ARC-004 | Revisar telemetria sensível e contrato de criação de credenciais | Redação muda a saída de log. Credenciais exigem política de compatibilidade e eventual migração |
| ARC-005 e ARC-007 | Definir atomicidade, retenção do usuário na recusa e tratamento de falhas | Pode mudar efeitos parciais, status e continuidade da auditoria |
| ARC-006 | Caracterizar ordem e cardinalidade em casos adicionais antes de reduzir consultas | Uma consulta em lote pode alterar sequência, duplicidade ou seleção de pagamento |
| ARC-008 e ARC-009 | Acordar tipos, falhas de entrada e política de retenção | Pode mudar o conjunto de respostas e o histórico financeiro |
| ARC-010 | Identificar consumidores do estado exportado e decidir seu ciclo de vida | Remover ou alterar o estado poderia mudar o compartilhamento de cache |

## Gate humano

As Fases 1 e 2 registraram somente artefatos de documentação da auditoria. A execução dos quatro incrementos depende da aprovação expressa após o briefing. Nenhuma alteração de dependência, schema, configuração ou contrato faz parte da proposta.
