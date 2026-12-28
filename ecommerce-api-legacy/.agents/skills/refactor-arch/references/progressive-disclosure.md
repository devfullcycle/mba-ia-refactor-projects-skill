# Protocolo de Progressive Disclosure

## Objetivo

Estabelecer um protocolo transversal de investigação incremental da codebase, reduzindo o consumo desnecessário de contexto e garantindo que as conclusões sejam fundamentadas em evidências verificáveis.

Este protocolo aplica-se a todas as etapas do workflow da skill.

## Aplicabilidade

O protocolo define **como investigar** a codebase, e não **o que investigar** ou **quais artefatos gerar**.

Cada etapa do workflow é responsável por definir:

- Objetivos da investigação.
- Escopo de análise.
- Entregáveis.
- Critérios de conclusão.

Os níveis de investigação representam profundidade de acesso à informação, não etapas sequenciais do workflow.

## Princípios

- Inicie pelo menor nível de profundidade necessário.
- Aumente a profundidade somente quando as informações forem insuficientes.
- Reutilize evidências coletadas anteriormente.
- Utilize o código-fonte e as configurações como fontes primárias da verdade.
- Diferencie indicadores heurísticos, hipóteses e evidências confirmadas.
- Mantenha a rastreabilidade das evidências.
- Não confunda profundidade de investigação com cobertura da análise.
- Encerre a investigação quando o objetivo atual for atendido.

## Convenções de execução

- `PROJECT_ROOT`: diretório raiz do projeto analisado.
- `SKILL_ROOT`: diretório raiz da skill.
- Resolva os caminhos antes de executar os scripts.
- Utilize caminhos relativos ao projeto nos registros de evidências.
- Respeite as regras de exclusão do projeto.
- Ignore dependências externas e arquivos gerados, salvo quando relevantes para a investigação.

## Níveis de investigação

### Nível 0 — Project Discovery

**Objetivo:** identificar a composição tecnológica e estrutural do projeto sem carregar integralmente os arquivos de código-fonte.

**Procedimento:**

1. Identifique a raiz do projeto.
2. Consulte os resultados de descobertas anteriores, quando disponíveis.
3. Execute a descoberta estrutural quando necessário.
4. Identifique informações relevantes para o objetivo atual.
5. Confirme seletivamente os indicadores tecnológicos encontrados.

**Comando:**

```bash
python "$SKILL_ROOT/scripts/codebase_disclosure.py" \
  discover --root "$PROJECT_ROOT"
```

**Informações disponíveis:**

- Linguagens de programação.
- Indicadores de frameworks.
- Estrutura de diretórios.
- Quantidade de arquivos.
- Arquivos de configuração.
- Manifests de dependências.
- Pontos de entrada candidatos.
- Indicadores de ferramentas de build e testes.

**Critério de escalonamento:**

Aprofunde a investigação quando as informações estruturais forem insuficientes para atender ao objetivo atual.

### Nível 1 — Architectural Investigation

**Objetivo:** compreender a organização estrutural, as responsabilidades e as relações arquiteturais relevantes para o objetivo atual.

**Procedimento:**

1. Consulte as informações estruturais disponíveis.
2. Investigue seletivamente manifests, configurações e pontos de entrada.
3. Identifique módulos, camadas e componentes relevantes.
4. Identifique responsabilidades e relações entre componentes.
5. Utilize níveis mais profundos quando necessário para confirmar as observações.

**Informações disponíveis:**

- Estilos e padrões arquiteturais.
- Responsabilidades dos componentes.
- Limites entre módulos e camadas.
- Direção das dependências.
- Fluxos principais de execução.
- Mecanismos de persistência.
- Integrações externas.
- Composição e injeção de dependências.

**Critério de escalonamento:**

Aprofunde a investigação quando as informações arquiteturais forem insuficientes para identificar elementos específicos ou confirmar relações e comportamentos.

### Nível 2 — Symbol Discovery

**Objetivo:** localizar símbolos relevantes sem carregar integralmente os arquivos de código-fonte.

**Procedimento:**

1. Selecione os arquivos relevantes.
2. Execute a extração de símbolos.
3. Identifique os símbolos relacionados ao objetivo atual.
4. Registre suas localizações.
5. Selecione os símbolos que exigem investigação adicional.

**Comando:**

```bash
python "$SKILL_ROOT/scripts/codebase_disclosure.py" \
  symbols --root "$PROJECT_ROOT" --file "<arquivo>"
```

**Informações disponíveis:**

- Classes.
- Interfaces.
- Métodos.
- Funções.
- Declarações.
- Localizações dos símbolos.

A extração de símbolos é heurística. Complemente-a com buscas direcionadas ou analisadores específicos da linguagem quando necessário.

**Critério de escalonamento:**

Avance para o Nível 3 quando a identificação dos símbolos não for suficiente para compreender ou confirmar seu comportamento.

### Nível 3 — Targeted Investigation

**Objetivo:** investigar implementações específicas por meio da leitura direcionada de código-fonte.

**Procedimento:**

1. Selecione um arquivo ou símbolo relevante.
2. Determine o intervalo de linhas necessário.
3. Carregue somente o trecho correspondente.
4. Analise as informações relacionadas ao objetivo atual.
5. Amplie o intervalo quando o contexto for insuficiente.
6. Registre as evidências encontradas.

**Comando:**

```bash
python "$SKILL_ROOT/scripts/codebase_disclosure.py" \
  inspect --root "$PROJECT_ROOT" --file "<arquivo>" \
  --start <linha_inicial> --end <linha_final>
```

Respeite o limite de 150 linhas por consulta.

**Informações disponíveis:**

- Comportamento da implementação.
- Regras de negócio.
- Responsabilidades dos componentes.
- Dependências utilizadas.
- Violações arquiteturais.
- Anti-patterns e code smells.
- Possíveis riscos de regressão.

**Critério de escalonamento:**

Avance para o Nível 4 quando a compreensão ou confirmação de uma observação depender de outros componentes, fluxos de execução ou dependências.

### Nível 4 — Deep Analysis

**Objetivo:** investigar relações entre componentes, dependências e impactos sistêmicos relevantes para o objetivo atual.

**Procedimento:**

1. Identifique o componente central da investigação.
2. Localize suas referências e dependências.
3. Investigue os componentes relacionados.
4. Reutilize os níveis anteriores conforme necessário.
5. Mapeie os fluxos de execução relevantes.
6. Identifique impactos, riscos e efeitos colaterais.
7. Registre dependências e limitações.
8. Encerre a investigação quando houver evidências suficientes.

Utilize buscas direcionadas, referências de projeto e analisadores específicos da linguagem quando disponíveis.

O script atual não oferece resolução semântica de dependências ou análise automatizada de impacto.

**Informações disponíveis:**

- Dependências diretas e transitivas.
- Referências entre componentes.
- Fluxos de execução.
- Regras de negócio compartilhadas.
- Efeitos colaterais.
- Acoplamentos arquiteturais.
- Riscos de regressão.
- Impactos de alterações.

**Critério de conclusão:**

A investigação deve fornecer evidências suficientes para atender ao objetivo atual, confirmar ou descartar hipóteses ou identificar limitações que impeçam uma conclusão confiável.

## Regras de escalonamento

- Inicie pelo nível adequado à informação necessária e ao conhecimento já disponível.
- Não execute obrigatoriamente todos os níveis.
- Não avance de nível sem justificativa.
- Retorne aos níveis anteriores quando necessário.
- Aplique diferentes níveis de profundidade a diferentes componentes.
- Não aprofunde investigações sem relação com o objetivo atual.
- Encerre a investigação assim que houver evidências suficientes.

## Registro de evidências

Registre, quando aplicável:

| Campo | Descrição |
|---|---|
| Arquivo | Caminho relativo ao projeto |
| Localização | Intervalo de linhas |
| Símbolo | Elemento investigado |
| Nível | Profundidade utilizada |
| Observação | Informação identificada |
| Classificação | Confirmada, inferida ou não verificada |

Não apresente hipóteses ou relações inferidas como fatos confirmados.

## Controle de contexto

- Não carregue toda a codebase simultaneamente.
- Consulte informações coletadas anteriormente antes de repetir investigações.
- Priorize informações estruturadas e resumidas.
- Descarte informações irrelevantes para o objetivo atual.
- Leia arquivos integralmente somente quando necessário para compreender corretamente seu comportamento.
- Reinvestigue componentes modificados quando necessário.
- Invalide evidências que não correspondam mais ao estado atual do código.

## Controle de cobertura

Mantenha o registro dos componentes investigados dentro do escopo definido pela etapa atual.

| Componente | Nível alcançado | Status | Evidências |
|---|---|---|---|
| Componente investigado | L0–L4 | Status atual | Referências |

**Status possíveis:**

- Pendente.
- Parcialmente analisado.
- Analisado.
- Excluído com justificativa.

O nível de profundidade alcançado não determina, isoladamente, se um componente foi completamente analisado.

A cobertura deve ser avaliada conforme os objetivos e critérios de conclusão da etapa atual.

## Encerramento da investigação

Encerre a investigação quando:

- O objetivo atual estiver atendido.
- As conclusões estiverem fundamentadas em evidências suficientes.
- Os componentes relevantes estiverem analisados ou devidamente justificados.
- As limitações e informações não verificadas estiverem registradas.

Retorne as informações e evidências coletadas à etapa responsável pela investigação.

A geração de artefatos e a decisão de avançar no workflow são responsabilidades da etapa solicitante, não deste protocolo.