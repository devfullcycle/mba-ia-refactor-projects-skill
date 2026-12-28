# HLD — As-Is do ecommerce-api-legacy

| Campo | Valor |
| --- | --- |
| Data | 2026-12-20 |
| Revisão | `feature/refactor-ecommerce-api-legacy` em `d61895d5c5e000c750c875a5b1069f8d68b109a8`. `.agents/` já estava sem rastreamento. |
| Status | Confirmado por leitura. Baseline executável registrada na auditoria. |
| Escopo | Três fontes JavaScript, manifest, lockfile, README e exemplos HTTP. |
| Discovery | [Inventário confirmado](project-discovery.json) |

## 1. Visão geral

O projeto expõe uma API de LMS para checkout de cursos, consulta financeira e exclusão de usuário. `README.md:3`, `api.http:3–31` e `src/AppManager.js:12–21` confirmam o domínio. Os consumidores identificados são os clientes das rotas HTTP. A identidade dos consumidores reais e controles externos ao processo são **NÃO VERIFICADOS**.

## 2. Stack tecnológica

| Categoria | Tecnologia | Evidência |
| --- | --- | --- |
| Linguagem e execução | JavaScript CommonJS, Node.js v22.23.5 observado, npm 10.9.9 | `package.json:5–8`, `src/app.js:1–3`, comandos de versão |
| Framework | Express 4.22.1 carregado, faixa ^4.18.2 declarada | `package.json:10`, `package-lock.json:641`, `src/app.js:1–6` |
| Persistência | sqlite3 5.1.7 carregado, faixa ^5.1.6 declarada, SQL direto | `package.json:11`, `package-lock.json:2021`, `src/AppManager.js:1–21` |
| Testes | Exemplos HTTP manuais | `package.json:6–8`, `api.http:3–31` |

## 3. Arquitetura atual

**CONFIRMADO** por imports e chamadas. Um processo Express cria um `AppManager`, agenda a inicialização do banco, monta os handlers e abre a porta configurada. O mesmo gerenciador recebe entrada HTTP, executa as regras de checkout, dispara SQL e gera respostas.

```mermaid
flowchart TD
    HTTP[Cliente HTTP] --> Express[Express e parser JSON]
    Express --> Manager[AppManager e handlers]
    Manager --> SQLite[(SQLite em memória)]
    Manager --> Utils[Configuração, log, cache e processamento de senha]
```

## 4. Estrutura do projeto

| Caminho | Responsabilidade |
| --- | --- |
| `src/` | Bootstrap, handlers, regras, banco e utilitários |
| `package.json`, `package-lock.json` | Script de execução e dependências |
| `README.md`, `api.http` | Instruções de execução e exemplos das três rotas |

## 5. Componentes principais

| Componente | Responsabilidade atual | Evidência | Dependências |
| --- | --- | --- | --- |
| Bootstrap | Configura Express, cria o gerenciador e escuta a porta | `src/app.js:1–14` | Express, AppManager, utils |
| AppManager | Inicializa o banco e implementa três handlers | `src/AppManager.js:4–137` | sqlite3, utils |
| utils | Configuração local, cache em memória, logging e transformação de senha | `src/utils.js:1–25` | Estado de módulo e Buffer |

### Responsabilidades MVC

| Responsabilidade | Situação |
| --- | --- |
| Model | Regras e persistência misturadas aos handlers em `src/AppManager.js:35–75,83–122,133–135` |
| View | Representações JSON e texto produzidas nos handlers em `src/AppManager.js:35–60,87–121,135` |
| Controller | Entradas HTTP e coordenação no mesmo `setupRoutes` em `src/AppManager.js:25–137` |

## 6. Fluxos de execução

- **Checkout** (`src/AppManager.js:28–78`). Lê `usr`, `eml`, `pwd`, `c_id` e `card`, valida campos exigidos, procura curso ativo e usuário por e-mail, cria usuário quando necessário e simula a autorização. O caminho aceito grava matrícula, pagamento e audit log, atualiza o cache e retorna `200` com `msg` e `enrollment_id`. A recusa retorna `400` após a possível criação do usuário.
- **Relatório** (`src/AppManager.js:80–129`). Percorre cursos e matrículas, busca usuário e um pagamento por matrícula, soma os pagamentos `PAID` e retorna `course`, `revenue` e `students`. Matrícula sem usuário aparece como `Unknown`. As listas são montadas por conclusão de callbacks e as consultas não declaram ordenação.
- **Exclusão** (`src/AppManager.js:131–137`). Usa o ID da URL para apagar a linha de usuário e envia resposta textual. Matrículas e pagamentos continuam consultáveis pelo relatório.

## 7. Dependências arquiteturais

`src/app.js:1–10` é a composição da aplicação. O gerenciador instancia a conexão em `src/AppManager.js:5–8` e fecha sobre ela nos handlers. `src/AppManager.js:1–2` depende diretamente de sqlite3 e utils. Os três módulos locais analisados não apresentam ciclo de importação. O cache tem escopo de módulo em `src/utils.js:9–15`.

## 8. Persistência e integrações

SQLite em memória com tabelas `users`, `courses`, `enrollments`, `payments` e `audit_logs` e dados iniciais em cada boot (`src/AppManager.js:7–21`). O trecho de checkout `src/AppManager.js:37–75` encadeia gravações sem transação explícita. A configuração vive em `src/utils.js:1–7`. A decisão de pagamento é local (`src/AppManager.js:43–48`). As fontes analisadas não mostram chamadas a gateway ou SMTP.

## 9. Build, execução e testes

| Operação | Comando ou fonte | Estado na descoberta |
| --- | --- | --- |
| Dependências | `npm install` em `README.md:8`; módulos já instalados | Carregamento das versões confirmado |
| Build | `package.json:6–8` | Sem script declarado |
| Execução | `npm start` em `package.json:7` | Boot previsto para a Fase 2 |
| Testes | `api.http:3–31` | Exemplos manuais; sem suíte de projeto identificada |

## 10. Cobertura e pontos de investigação

As três fontes elegíveis foram analisadas integralmente quanto às responsabilidades. README, manifest, lockfile e exemplos HTTP foram consultados seletivamente. Projetos irmãos, conteúdo da skill como objeto de auditoria, código de dependências, arquivos ignorados e artefatos gerados ficaram fora do escopo. Valores sensíveis foram omitidos deste documento.

| ID | Ponto de investigação | Evidência inicial | Estado |
| --- | --- | --- | --- |
| INV-01 | Respostas e efeito do checkout e da exclusão sobre o relatório | `src/AppManager.js:28–137` | Smoke pendente na descoberta |
| INV-02 | Falhas de escrita e concorrência | `src/AppManager.js:37–75` | NÃO VERIFICADO |
| INV-03 | Ordem de cursos e alunos e comportamento com dados anômalos | `src/AppManager.js:83–126` | Ordem contratual NÃO VERIFICADA |
