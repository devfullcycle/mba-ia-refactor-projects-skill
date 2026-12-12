# Análise Manual — ecommerce-api-legacy

**Stack:** Node.js + Express ^4.18.2 · SQLite em memória (`sqlite3` ^5.1.6, callbacks)
**Domínio:** LMS (cursos, matrículas, pagamentos) com fluxo de checkout e relatório financeiro
**Arquitetura atual:** 3 arquivos. `app.js` é o bootstrap; `AppManager.js` é uma classe única com conexão, schema, seed, rotas e regras; `utils.js` mistura config, cache global e "crypto".

Escala de severidade: a definida em [Definição de Severidades](../../README.md#definição-de-severidades) (CRITICAL, HIGH, MEDIUM, LOW). Critério de desempate: quando um problema se encaixa em mais de uma severidade, vale a mais alta (pior cenário).

## Resumo

| CRITICAL | HIGH | MEDIUM | LOW | Total |
|:-:|:-:|:-:|:-:|:-:|
| 6 | 2 | 2 | 2 | **12** |

## Problemas

| # | Severidade | Problema | Arquivo:linha | Justificativa |
|:-:|:-:|---|---|---|
| 1 | CRITICAL | God Class `AppManager` | `src/AppManager.js:4-139` | Uma única classe abre a conexão (7), cria o schema e faz o seed (10-23), registra todas as rotas (25-138) e contém as regras de checkout, pagamento, auditoria e relatório. É o exemplo literal de CRITICAL do desafio: banco, lógica e roteamento no mesmo arquivo. Impossível testar qualquer parte isoladamente. |
| 2 | CRITICAL | Credenciais de produção hardcoded | `src/utils.js:1-7` | `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_..."` e `smtpUser` estão versionados no código. Devem vir de variáveis de ambiente. |
| 3 | CRITICAL | Número de cartão e chave do gateway gravados em log | `src/AppManager.js:45` | `console.log` imprime o número completo do cartão e a chave do gateway a cada checkout. Vaza dados sensíveis (viola PCI-DSS) para qualquer agregador de logs. |
| 4 | CRITICAL | "Hash" de senha inseguro e senha padrão | `src/utils.js:17-23`, `src/AppManager.js:68`, `src/AppManager.js:18` | `badCrypto` só repete os 2 primeiros caracteres do base64 da senha e trunca em 10. É trivialmente reversível, e senhas com o mesmo prefixo geram o mesmo valor. Se `pwd` não for enviado, o usuário é criado com a senha `"123456"`. O seed grava `'123'` em texto puro. Deveria usar bcrypt/argon2 e tornar a senha obrigatória. |
| 5 | CRITICAL | Endpoints administrativos sem autenticação | `src/AppManager.js:80`, `src/AppManager.js:131` | `GET /api/admin/financial-report` expõe nome de alunos e valores pagos, e `DELETE /api/users/:id` apaga qualquer usuário. Nenhum dos dois tem autenticação ou autorização. |
| 6 | CRITICAL | Erros ignorados que derrubam a aplicação, sem tratamento centralizado | `src/AppManager.js:57, 92-93, 104, 106, 133-135` | O `err` é descartado em vários callbacks. Na linha 93, se a query falhar, `enrollments.length` lança TypeError dentro de um callback assíncrono. Como não há middleware de erro, a exceção não é capturada e **derruba o processo**, tirando a API inteira do ar. Isso impede o funcionamento correto, por isso CRITICAL. Além disso, `DELETE /users/:id` responde 200 mesmo em erro, e as respostas misturam texto puro e JSON. |
| 7 | HIGH | Checkout em "callback hell" sem transação | `src/AppManager.js:37-77` | 5 níveis de callbacks aninhados executam INSERT de usuário → matrícula → pagamento → audit sem `BEGIN/COMMIT`. Uma falha no meio deixa matrícula sem pagamento. A decisão de pagamento (`cc.startsWith("4")`, linha 46) está dentro da rota. Deveria ser async/await, com um service de checkout e transação. |
| 8 | HIGH | Estado global mutável compartilhado sem DI | `src/utils.js:9-15, 25`; `src/AppManager.js:2, 59` | `globalCache` e `totalRevenue` são estado de módulo exportado e importado diretamente, sem injeção de dependência. Qualquer módulo que fizer `require('./utils')` passa a compartilhar e alterar o mesmo objeto, o que acopla tudo a um singleton implícito e impede isolar testes. `globalCache` só cresce (vazamento de memória), e `totalRevenue` é exportado como primitivo, então quem importa recebe uma cópia que nunca é atualizada. Hoje o uso é pequeno, mas no pior cenário o padrão se espalha pela aplicação. |
| 9 | MEDIUM | Queries N+1 no relatório financeiro | `src/AppManager.js:83-128` | São feitas 1 query de cursos, 1 de matrículas por curso e 2 por matrícula (usuário + pagamento), controladas por contadores manuais. Deveria ser um único `JOIN` com `GROUP BY`. |
| 10 | MEDIUM | Exclusão sem integridade referencial | `src/AppManager.js:131-136`, `src/AppManager.js:12-15` | O delete de usuário deixa matrículas e pagamentos órfãos (a própria mensagem admite isso). O schema não tem `FOREIGN KEY`/`ON DELETE`, então o relatório passa a mostrar "Unknown". |
| 11 | LOW | Nomenclatura ruim (variáveis e contrato da API) | `src/AppManager.js:29-33`, `src/utils.js:17`, `src/app.js:13` | Variáveis `u`, `e`, `p`, `cid`, `cc`; campos do body `usr`, `eml`, `pwd`, `c_id`; função `badCrypto`; log "Frankenstein LMS". Prejudica a leitura e a documentação da API. |
| 12 | LOW | Magic numbers/strings e código morto | `src/utils.js:19`; `src/AppManager.js:46, 48, 54, 108`; `src/AppManager.js:2, 26` | `10000` iterações, prefixo `"4"`, status `'PAID'`/`'DENIED'` literais; import de `totalRevenue` sem uso; `const self = this` misturado com arrow functions e `this` (50-54). |

## Observações para a skill

- Sinais de detecção (JS): `console.log` com variáveis de cartão ou senha; objeto `config` com literais `pass`/`key`; callbacks aninhados em 3 ou mais níveis; `db.get/all` dentro de `forEach`; `app.get/post` registrados dentro de uma classe de domínio; `(err) => {` sem uso de `err`.
- APIs deprecated: nenhuma bloqueante. O padrão de callbacks do `sqlite3` pode ser modernizado para Promises/async-await, e o Express 4 tem sucessor (5.x); são recomendações, não falhas.
- O banco em memória é intencional (README do projeto), por isso não foi listado como problema.
