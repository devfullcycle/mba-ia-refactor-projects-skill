# HLD — As-Is | <Nome do sistema>

| Campo | Valor |
| --- | --- |
| Projeto | <Nome do projeto> |
| Data da análise | <AAAA-MM-DD> |
| Revisão analisada | <Branch, commit SHA e indicação de alterações locais> |
| Status | Em análise / Validado / Parcial |
| Escopo | <Módulos e diretórios analisados> |
| Discovery | [project-discovery.json](./project-discovery.json) |

<!-- Orientações para o agente: documente somente a arquitetura existente. Use evidências da codebase, caminhos relativos e linhas quando aplicável. Diferencie Confirmado, Inferido e Não verificado. Não proponha refatorações nem presuma que o projeto já segue MVC. Não exponha segredos. Mantenha o documento conciso e remova exemplos e instruções de preenchimento na versão final. -->

## 1. Visão geral do sistema

- **Propósito:** <Problema resolvido pelo sistema; se desconhecido, indicar>
- **Funcionalidades principais:** <Capacidades identificadas>
- **Atores e consumidores:** <Usuários, clientes ou sistemas consumidores>
- **Limites do sistema:** <Contexto e responsabilidades externas>

## 2. Stack tecnológica

| Categoria | Tecnologia e versão | Evidência |
| --- | --- | --- |
| Linguagem | <Nome e versão declarada> | <arquivo:linha> |
| Framework | <Nome e versão> | <arquivo:linha> |
| Persistência | <Banco, ORM ou armazenamento> | <arquivo:linha> |
| Runtime e build | <Runtime e ferramenta de build> | <arquivo:linha> |
| Testes | <Framework de testes> | <arquivo:linha> |

## 3. Arquitetura atual

- **Estilo arquitetural identificado:** <MVC, monolito, camadas, híbrido ou outro>
- **Confiança:** <Confirmado / Inferido / Não verificado>
- **Justificativa:** <Evidências estruturais e direção das dependências>
- **Pontos de entrada:** <Arquivos de inicialização, rotas ou handlers>

```mermaid
flowchart TD
    A[Componente de entrada] --> B[Componente interno]
    B --> C[Persistência ou integração]
```

<!-- Substitua o diagrama ilustrativo por componentes e relações efetivamente identificados. -->

## 4. Estrutura do projeto

| Diretório ou módulo | Responsabilidade atual | Arquivos representativos |
| --- | --- | --- |
| <caminho relativo> | <Responsabilidade observada> | <arquivos> |

<!-- Inclua apenas diretórios relevantes. Não reproduza toda a árvore da codebase. -->

## 5. Componentes principais

| ID | Componente | Responsabilidade atual | Localização | Dependências diretas |
| --- | --- | --- | --- | --- |
| CMP-01 | <Nome> | <Responsabilidade> | <arquivo:linha> | <IDs ou módulos> |

### 5.1. Mapeamento das responsabilidades MVC

| Responsabilidade | Implementação existente | Evidência | Situação |
| --- | --- | --- | --- |
| Model — dados e regras de domínio | <Componentes> | <arquivo:linha> | <Separada / Misturada / Não encontrada / Não aplicável> |
| View — apresentação ou representação da resposta | <Componentes> | <arquivo:linha> | <Situação> |
| Controller — entrada e coordenação | <Componentes> | <arquivo:linha> | <Situação> |

<!-- Descreva responsabilidades reais, não apenas nomes de pastas. Uma API pode não possuir uma View tradicional. Não force correspondências. -->

## 6. Fluxos de execução

### 6.1. <Nome do fluxo representativo>

- **Gatilho:** <Rota, evento ou ação>
- **Resultado:** <Comportamento observado>
- **Evidências:** <Arquivos e símbolos envolvidos>

```mermaid
sequenceDiagram
    participant E as Entrada
    participant C as Componente
    participant P as Persistência
    E->>C: Solicitação
    C->>P: Operação
    P-->>C: Resultado
    C-->>E: Resposta
```

<!-- Substitua o exemplo. Repita somente para fluxos essenciais; registre ramificações e efeitos colaterais relevantes. -->

## 7. Dependências arquiteturais

| Origem | Destino | Tipo de dependência | Evidência | Confiança |
| --- | --- | --- | --- | --- |
| <Componente> | <Componente> | <Import, chamada, DI, referência de projeto> | <arquivo:linha> | <Confirmado / Inferido> |

- **Composição e injeção de dependências:** <Como os componentes são instanciados e conectados>
- **Dependências cíclicas ou acoplamentos observados:** <Evidências ou Não verificado>

## 8. Persistência e integrações externas

| Recurso | Finalidade | Componente responsável | Evidência |
| --- | --- | --- | --- |
| <Banco, API, fila ou serviço> | <Finalidade> | <Componente> | <arquivo:linha> |

- **Configuração e ambientes:** <Arquivos relevantes, sem valores sensíveis>
- **Fronteiras transacionais e efeitos colaterais:** <Quando identificados>

## 9. Build, execução e testes

| Operação | Comando identificado | Evidência | Estado |
| --- | --- | --- | --- |
| Instalação de dependências | <Comando> | <arquivo ou documentação> | <Não executado / Sucesso / Falha> |
| Build | <Comando> | <evidência> | <Estado> |
| Execução | <Comando> | <evidência> | <Estado> |
| Testes | <Comando> | <evidência> | <Estado> |

- **Pré-requisitos:** <Runtime, serviços ou configuração necessária>
- **Limitações conhecidas:** <Impedimentos de execução ou cobertura aparente>

<!-- Não declare que testes passaram sem executá-los. A baseline detalhada pertence à etapa de validação. -->

## 10. Cobertura e pontos de investigação

| Módulo | Estado da análise | Próxima investigação |
| --- | --- | --- |
| <Módulo> | <Analisado / Parcial / Pendente / Excluído> | <Símbolos, caminhos ou justificativa> |

| ID | Observação ou hipótese | Evidência inicial | O que verificar |
| --- | --- | --- | --- |
| INV-01 | <Questão em aberto ou possível problema> | <arquivo:linha> | <Investigação necessária> |

- **Exclusões e limitações:** <Dependências externas, arquivos gerados, linguagens não suportadas ou acessos indisponíveis>
- **Lacunas de conhecimento:** <Informações ainda não confirmadas>

<!-- Hipóteses não são achados confirmados. A classificação de severidade e as recomendações pertencem ao relatório de auditoria. Preserve este HLD como retrato da revisão original; se a arquitetura mudar, registre o To-Be ou gere uma nova revisão explicitamente. -->
