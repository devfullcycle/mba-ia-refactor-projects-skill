# Template do Relatório de Auditoria — Fase 2

O relatório é impresso no terminal **e** gravado em `reports/` (ver `SKILL.md`, Fase 2, passo 7). O arquivo é Markdown: siga o modelo abaixo **na ordem e com os títulos exatos**, sem remover seções. Quando uma seção não tiver conteúdo, mantenha o título e escreva a frase indicada para o caso vazio.

## 1. Regras de preenchimento

1. **Achados ordenados por severidade:** todos os CRITICAL, depois HIGH, MEDIUM e LOW. Dentro da mesma severidade, ordene pelo ID do catálogo (AP-01, AP-02...).
2. **Numeração contínua:** os achados são numerados de 1 a N na ordem do relatório (`#1`, `#2`...). As outras seções citam os achados por esse número.
3. **Arquivo e linhas exatos:** use caminhos relativos à raiz do projeto, no formato `arquivo:linha`, `arquivo:inicio-fim` ou `arquivo:l1, l2, l3`. Várias ocorrências do mesmo anti-pattern vão no mesmo achado, separadas por `;`. Confira cada linha relendo o arquivo antes de gravar.
4. **Resumo consistente:** as contagens do Resumo devem bater com os achados listados, e o `Total` deve ser a soma delas.
5. **Recomendação acionável:** diga **o que** fazer e **onde** vai ficar no MVC, citando o padrão do playbook (`PB-xx`).
6. **APIs deprecated:** cada uso deprecated aparece como achado (AP-21) **e** também na tabela da seção "APIs deprecated".
7. **Mudanças de contrato:** liste toda correção que muda status HTTP, campos da resposta, campos aceitos na requisição, autenticação exigida ou existência de rotas. O smoke test da Fase 3 só aceita as diferenças listadas aqui.
8. **Endpoints perigosos:** toda rota que executa SQL/código vindo da requisição, apaga/reseta dados em massa ou é administrativa sem autenticação.
9. **Data:** use a data atual no formato `AAAA-MM-DD`.
10. O bloco **"Decisões do usuário"** é gravado com `_pendente_` e preenchido só depois da resposta do usuário na pausa.

## 2. Modelo

````markdown
# Relatório de Auditoria de Arquitetura — <nome-da-pasta-do-projeto>

```
================================
RELATÓRIO DE AUDITORIA DE ARQUITETURA
================================
Projeto:   <nome-da-pasta-do-projeto>
Stack:     <Linguagem> + <Framework e versão>
Arquivos:  <N> analisados | ~<L> linhas de código
Data:      <AAAA-MM-DD>
================================
```

## Resumo

CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Achados

### #1 [CRITICAL] <Nome do anti-pattern> (AP-xx)
- **Arquivo:** `<arquivo:linhas>`; `<arquivo:linhas>`
- **Descrição:** <o que acontece neste projeto, citando a construção concreta encontrada>
- **Impacto:** <consequência concreta para segurança, funcionamento, manutenção ou performance>
- **Recomendação:** <o que fazer e em qual camada/arquivo do MVC vai ficar> (PB-xx)

### #2 [HIGH] <Nome> (AP-xx)
- **Arquivo:** ...
- **Descrição:** ...
- **Impacto:** ...
- **Recomendação:** ... (PB-xx)

<... demais achados, ordenados CRITICAL → HIGH → MEDIUM → LOW ...>

## APIs deprecated

| Uso deprecated | Ocorrências | Equivalente moderno | Desde | Achado |
|---|---|---|---|:-:|
| `<api>` | `<arquivo:linhas>` | `<substituto>` | <versão> | #n |

<Caso vazio: "Nenhuma API deprecated encontrada para as versões declaradas (<runtime e framework>).">

## Mudanças de contrato da API

| # | Endpoint | Antes | Depois | Achado |
|:-:|---|---|---|:-:|
| C1 | `<MÉTODO /rota>` | <comportamento atual> | <comportamento após a Fase 3> | #n |

<Caso vazio: "Nenhuma mudança de contrato: todos os endpoints mantêm status e formato de resposta.">

## Endpoints perigosos

| # | Endpoint | Risco | Opções |
|:-:|---|---|---|
| E1 | `<MÉTODO /rota>` | <o que um atacante consegue fazer> | (a) manter e proteger com token de admin · (b) remover |

<Caso vazio: "Nenhum endpoint perigoso encontrado.">

## Escopo do JWT

| # | Rota sem autenticação | Motivo para exigir JWT |
|:-:|---|---|
| J1 | `<MÉTODO /rota>` | <altera dados / expõe dados pessoais> |

<Caso vazio: "Não se aplica: o projeto não tem login com token." ou "Nenhuma rota nessa situação.">

## Dependências novas

| Pacote | Versão | Motivo | Achado |
|---|---|---|:-:|
| `<pacote>` | `<versão>` | <para que será usado> | #n |

<Caso vazio: "Nenhuma dependência nova será adicionada.">

## Plano da Fase 3

**Estrutura proposta:**

```
<árvore de diretórios alvo, conforme mvc-guidelines.md, com um comentário por arquivo>
```

**Etapas** (na ordem de `mvc-guidelines.md`, cada uma seguida de verificação de boot):

1. <etapa> — corrige #n, #n
2. <etapa> — corrige #n
<...>

**Arquivos removidos ao final:** `<lista dos arquivos originais>`
**Comando de execução mantido:** `<comando>`
**Banco de dados:** <arquivo> será apagado e recriado pelo seed.

```
================================
Total: <N> achados
================================
```

## Decisões do usuário

- **Endpoints perigosos:** _pendente_
- **Escopo do JWT:** _pendente_ (ou "não se aplica")
- **Prosseguir com a Fase 3:** _pendente_
````

## 3. Pausa (impressa no terminal, não gravada)

Depois de imprimir e gravar o relatório, imprima:

```
Relatório gravado em: <caminho>

Decisões necessárias antes da Fase 3:
  E1 <MÉTODO /rota> — (a) manter e proteger com token de admin  (b) remover
  E2 ...
  JWT — exigir token de login em: J1 <MÉTODO /rota>, J2 ...?  (todas / nenhuma / lista)

Fase 2 concluída. Prosseguir com a refatoração (Fase 3)? [s/n]
```

Omita as linhas que não se aplicarem. Se não houver nenhuma decisão, omita o bloco "Decisões necessárias". Depois da resposta, substitua os `_pendente_` da seção "Decisões do usuário" no arquivo gravado, por exemplo:

```markdown
- **Endpoints perigosos:** E1 `POST /internal/run-sql` → (b) remover; E2 `POST /internal/purge` → (a) manter com token
- **Escopo do JWT:** J1, J3
- **Prosseguir com a Fase 3:** sim (<AAAA-MM-DD>)
```

## 4. Exemplo de achado preenchido

```markdown
### #1 [CRITICAL] SQL Injection (AP-01)
- **Arquivo:** `data.py:15, 33-36, 60-62`; `search.py:12-20`
- **Descrição:** As queries são montadas concatenando valores da requisição. Na função de login (`data.py:60-62`), o email entra direto na string SQL.
- **Impacto:** `email = "' OR 1=1 --"` contorna o login; a busca por nome permite ler ou apagar qualquer tabela.
- **Recomendação:** Usar queries parametrizadas (`?`) em todos os acessos, concentrados nos models em `src/models/` (PB-01).
```

## 5. Checklist antes de gravar

- [ ] Todas as seções presentes, na ordem do modelo
- [ ] Achados ordenados CRITICAL → HIGH → MEDIUM → LOW e numerados de 1 a N
- [ ] Todo achado tem arquivo e linhas exatos, conferidos no código
- [ ] Resumo e Total batem com os achados listados
- [ ] Deprecated verificados e listados na tabela (ou frase de caso vazio)
- [ ] Toda correção que muda a API está em "Mudanças de contrato"
- [ ] Todo endpoint perigoso está listado com as opções (a)/(b)
- [ ] Plano da Fase 3 cita, para cada achado, a etapa que o corrige
