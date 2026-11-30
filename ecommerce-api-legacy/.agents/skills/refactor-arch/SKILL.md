---
name: refactor-arch
description: Skill de refatoração arquitetural automatizada para migração de código legado para o padrão MVC. Detecta stacks tecnológicas (Python, Node.js, etc.), audita anti-patterns e vulnerabilidades (SQL Injection, secrets expostas, God classes, queries em controllers, N+1 queries, complexidade ciclomática, APIs deprecated), gera relatórios estruturados e refatora a codebase em 3 fases sequenciais com validação de boot e integridade de endpoints. Use sempre que o usuário solicitar refatoração arquitetural, auditoria de código legado, migração para MVC ou ao executar /refactor-arch.
---

# Refactor Architecture Skill (`refactor-arch`)

Esta skill automatiza a análise, auditoria de qualidade/segurança e refatoração arquitetural de projetos de software legados para o padrão **MVC (Model-View-Controller)** de forma agnóstica de linguagem ou framework (Python/Flask, Node.js/Express, etc.).

A execução é estritamente dividida em **3 Fases Sequenciais**:
1. **Fase 1 — Análise de Projeto (Project Analysis)**
2. **Fase 2 — Auditoria Arquitetural (Architecture Audit)** *(com pausa obrigatória para aprovação humana)*
3. **Fase 3 — Refatoração e Validação (Refactoring & Validation)**

---

## Recursos de Referência

Ao executar qualquer fase, consulte os arquivos de conhecimento correspondentes localizados na subpasta `references/`:
- `references/project_analysis.md`: Heurísticas de detecção de linguagem, framework, banco de dados e arquitetura.
- `references/antipatterns_catalog.md`: Catálogo completo de anti-patterns, sinais de detecção e severidades (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, APIs deprecated).
- `references/report_template.md`: Template padronizado do relatório de auditoria da Fase 2.
- `references/mvc_guidelines.md`: Princípios arquiteturais do padrão MVC, responsabilidades de camadas e estrutura de pastas.
- `references/refactoring_playbook.md`: Padrões concretos de transformação com exemplos de código antes e depois.

---

## Fluxo de Execução

```
[Início]
   │
   ▼
┌───────────────────────────────────────────────┐
│ FASE 1: Project Analysis                      │
│ - Inspecionar arquivos e manifestos           │
│ - Detectar Linguagem, Framework e DB          │
│ - Imprimir resumo formatado                   │
└──────────────────────┬────────────────────────┘
                       │
                       ▼
┌───────────────────────────────────────────────┐
│ FASE 2: Architecture Audit                    │
│ - Cruzar código com catálogo de anti-patterns │
│ - Classificar achados por severidade          │
│ - Imprimir relatório seguindo o template      │
│ - Salvar em reports/audit-project-<ID>.md     │
│ - PAUSAR e solicitar confirmação do usuário   │
└──────────────────────┬────────────────────────┘
                       │ Resposta do usuário: "y"
                       ▼
┌───────────────────────────────────────────────┐
│ FASE 3: Refactoring & Validation              │
│ - Montar o Ledger de Recommendations          │
│   (cada cláusula = 1 ação obrigatória)        │
│ - Aplicar TODAS as ações do Ledger            │
│ - Reestruturar diretórios em MVC limpo        │
│ - Extrair config e centralizar error handling │
│ - Validar boot e execução de endpoints        │
│ - Re-auditoria: conferir cada ação e tentar   │
│   reproduzir cada Impact no código final      │
│   └─ algum Impact reproduzível? → corrigir e  │
│      repetir a re-auditoria                   │
│ - Exibir resumo da refatoração e checklist    │
└───────────────────────────────────────────────┘
```

---

### Fase 1 — Análise do Projeto

1. Inspecione o diretório do projeto e seus arquivos de configuração (`requirements.txt`, `package.json`, etc.) de acordo com as heurísticas de `references/project_analysis.md`.
2. Identifique:
   - Linguagem de programação e gerenciador de dependências.
   - Framework web utilizado e bibliotecas de persistência/banco de dados.
   - Domínio da aplicação e principais entidades/recursos.
   - Classificação arquitetural atual (ex: monolito não-estruturado, camadas parciais, etc.).
   - Contagem exata de arquivos de código-fonte analisados.
3. Imprima no terminal o resumo padronizado:
   ```
   ================================
   PHASE 1: PROJECT ANALYSIS
   ================================
   Language:      <Linguagem detectada>
   Framework:     <Framework detectado>
   Dependencies:  <Principais dependências>
   Domain:        <Domínio da aplicação>
   Architecture:  <Diagnóstico arquitetural>
   Source files:  <Quantidade de arquivos analisados>
   DB tables:     <Tabelas encontradas>
   ================================
   ```

---

### Fase 2 — Auditoria Arquitetural

1. Realize uma varredura minuciosa em todos os arquivos de código-fonte, confrontando cada trecho contra o catálogo em `references/antipatterns_catalog.md`.
2. Para cada problema detectado, registre:
   - **Severidade**: `CRITICAL`, `HIGH`, `MEDIUM` ou `LOW`.
   - **Anti-Pattern**: Nome e identificador.
   - **File**: Caminho do arquivo e intervalo exato de linhas.
   - **Description**: Explicação clara do problema.
   - **Impact**: Consequência para segurança, manutenibilidade ou desempenho, descrita como um **cenário concreto e reproduzível** (quem faz o quê, por qual caminho, e o que acontece). Ex.: "qualquer cliente não autenticado envia `POST /admin/reset-db` e apaga as tabelas `itens_pedido`, `pedidos`, `produtos` e `usuarios`". É esse cenário que a re-auditoria da Fase 3 tentará reproduzir.
   - **Recommendation**: Ação recomendada para correção, redigida como uma lista de ações verificáveis (uma por cláusula). Cada sub-problema citado na Description (ex.: credencial hardcoded **e** endpoint destrutivo aberto **e** fallback de senha trivial) deve ter a sua própria ação na Recommendation.
3. Ordene **obrigatoriamente** todos os achados em ordem decrescente de severidade (`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`).
4. Garanta a identificação de **no mínimo 5 findings**, com pelo menos 1 de severidade `CRITICAL` ou `HIGH`.
5. Apresente o relatório estruturado na tela conforme `references/report_template.md`.
6. Salve o relatório no diretório `reports/` correspondente (`audit-project-1.md`, `audit-project-2.md`, ou `audit-project-3.md`).
7. **PAUSA OBRIGATÓRIA**:
   - Finalize a Fase 2 emitindo estritamente a pergunta de confirmação:
     `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]`
   - **NÃO** modifique nenhum arquivo do projeto antes de receber a confirmação explícita do usuário.

---

### Fase 3 — Refatoração e Validação

Após a confirmação positiva do usuário (`y` ou `sim`):

1. **Ledger de Recommendations (obrigatório, antes de editar qualquer arquivo)** — siga a seção *"Regra 0"* de `references/refactoring_playbook.md`:
   - Para **cada** finding do relatório, decomponha a `Recommendation` em ações atômicas numeradas (`SEC-002.a`, `SEC-002.b`, ...). Cada verbo, cada item separado por vírgula, `e`, `;` ou `Além disso`, e cada sub-problema citado na `Description` gera **uma ação própria**.
   - Para cada ação, registre o **critério de aceite verificável** (o que deve deixar de existir no código ou o que deve passar a acontecer em runtime).
   - Alternativas do tipo **"proteger ou eliminar"**, **"remover ou restringir"** exigem que você **escolha explicitamente uma opção e a implemente por completo**. Docstrings, comentários, renomeações ("de forma controlada", "desativado") ou mudança de mensagem **não** contam como proteção.
   - "Eliminar X" significa que o padrão X não pode mais ser encontrado no código-fonte (verifique com busca textual), inclusive em aliases, facades de compatibilidade e arquivos legados mantidos.
   - Uma ação só pode ser descartada com justificativa técnica explícita registrada no relatório e aprovada pelo usuário; caso contrário, o finding **não** pode ser marcado como resolvido.
2. Crie a estrutura de diretórios do padrão MVC conforme as diretrizes de `references/mvc_guidelines.md`:
   - `config/`: Extração de parâmetros de ambiente e segredos hardcoded.
   - `models/`: Entidades e persistência encapsulada com queries parametrizadas (eliminando SQL Injection e N+1).
   - `controllers/`: Orquestração de regras e fluxo de negócio (sem código SQL direto).
   - `views/` ou `routes/`: Roteamento explícito com métodos HTTP declarados.
   - `middlewares/`: Tratamento centralizado de erros, exceções não tratadas e guardas de acesso (autenticação de rotas administrativas).
   - Entry point limpo (`app.py` ou `src/app.js`).
3. Aplique **todas as ações do Ledger**, usando as transformações de `references/refactoring_playbook.md`:
   - Corrigir todas as vulnerabilidades `CRITICAL` (SQL Injection, chaves hardcoded, endpoints arbitrários, **endpoints administrativos destrutivos sem guarda** — Padrão 12).
   - Corrigir todas as violações `HIGH` (remoção de queries de controllers, hashing seguro de senhas, **eliminação de fallbacks de senha triviais** — Padrão 13, remoção de senhas de DTOs, eliminação de estado global mutável, integridade referencial).
   - Corrigir violações `MEDIUM` (eliminar N+1 via JOINs, simplificar condicionais aninhadas, remover falhas silenciosas, otimizar health checks pesados para validação atômica de conectividade, validar e desvincular registros dependentes antes de excluir entidades com relacionamentos opcionais).
   - Corrigir violações `LOW` (atualizar APIs deprecated como `datetime.utcnow()`, declarar verbos HTTP explícitos, limpar dead code e imports não utilizados).
   - Aplicar o padrão do playbook que corresponde ao **anti-pattern principal** de um finding **não** encerra o finding: as demais ações do Ledger daquele finding continuam obrigatórias.
4. **Validação da Aplicação**:
   - Execute o boot da aplicação refatorada em ambiente local para garantir que inicializa sem erros de sintaxe ou dependência.
   - Execute chamadas de teste aos endpoints principais para certificar que os contratos de API e retornos continuam respondendo corretamente.
5. **Re-auditoria por Impact (obrigatória)** — siga a seção *"Protocolo de Re-auditoria"* de `references/refactoring_playbook.md`:
   - Releia o código **final** (não o diff nem a memória do que foi feito) e, para cada finding, confira **cada ação do Ledger** com evidência `arquivo:linha` do estado atual.
   - **Tente reproduzir o `Impact`** de cada finding contra o código refatorado: (a) busca textual pelos sinais citados na `Description` (literais, rotas, funções, padrões); (b) quando o Impact for observável em runtime, execute a requisição/cenário descrito (ex.: `POST /admin/reset-db` sem credenciais e conferir se as tabelas continuam populadas; checkout sem senha e conferir que nenhum usuário é criado com senha padrão).
   - Status permitido por finding: `RESOLVIDO` (todas as ações ✔ **e** Impact não reproduzível), `PARCIAL` ou `NÃO RESOLVIDO`. É **proibido** marcar `RESOLVIDO` com evidência que cubra apenas parte da Recommendation.
   - Se qualquer finding ficar `PARCIAL` ou `NÃO RESOLVIDO`, volte ao passo 3, corrija e repita os passos 4 e 5 até que todos estejam `RESOLVIDO` (ou com descarte justificado e aprovado).
   - Acrescente ao relatório `reports/audit-project-<ID>.md` a seção de re-auditoria no formato de `references/report_template.md` (Ledger por finding + verificação do Impact).
6. Imprima o resumo final de conclusão da Fase 3 com a nova estrutura de pastas, o checklist de validação e a tabela de status da re-auditoria.

---

### Re-execução da Skill em Projeto já Refatorado

Quando `reports/audit-project-<ID>.md` já contém a auditoria inicial e o projeto já passou por uma Fase 3 anterior:
1. **Fase 1** roda normalmente sobre o código atual.
2. **Fase 2** **preserva** a seção da auditoria inicial (ela é o registro do código legado e a fonte das Recommendations) e revalida cada finding contra o código atual, sinalizando os que ainda têm ações pendentes ou Impact reproduzível. Novos problemas encontrados no código atual são acrescentados como findings adicionais. Mantém a pausa obrigatória.
3. **Fase 3** monta o Ledger a partir de **todos** os findings (iniciais + adicionais), aplica apenas as ações pendentes e **substitui** a seção de re-auditoria anterior por uma nova, gerada pelo Protocolo de Re-auditoria.
