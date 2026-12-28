# Catálogo de anti-patterns

Use os sinais para localizar candidatos. Confirme comportamento, alcance e linhas antes de criar um finding. A severidade é padrão; ajuste com [severity-classification.md](severity-classification.md).

| ID | Anti-pattern | Padrão | Sinais de detecção | Confirmação mínima | Direção de correção |
| --- | --- | --- | --- | --- | --- |
| AP-01 | Injeção de comando/SQL | CRITICAL | concatenação/interpolação de entrada em SQL, shell ou template executável | origem externa + execução no sink | parametrizar e validar; remover execução arbitrária |
| AP-02 | Segredo ou credencial hardcoded | CRITICAL | chaves, senhas, tokens e debug secret no fonte | valor sensível usado por runtime/integração | ambiente/secret store, rotação e fail-fast |
| AP-03 | Endpoint privilegiado sem controle | CRITICAL | reset, query, relatório/admin ou deleção sem autenticação/autorização | rota alcançável e ausência de guard | autenticação, autorização e menor privilégio |
| AP-04 | God Class/God Module | CRITICAL/HIGH | roteamento, banco, regras, integração e serialização no mesmo componente | ao menos três responsabilidades e alto acoplamento | extrair controllers, models/repositories e adapters |
| AP-05 | Regra de negócio em route/controller | HIGH | cálculos, loops de domínio, transações ou decisões complexas no handler | regra não-HTTP presa à entrada | mover para caso de uso/service; controller coordena |
| AP-06 | Senha/criptografia insegura | HIGH | MD5/SHA direto, senha em claro, algoritmo caseiro, log de cartão/token | dado sensível persistido/processado sem proteção adequada | algoritmo próprio para senha, redaction e integração segura |
| AP-07 | Operação multi-etapa sem transação | HIGH | várias escritas dependentes, retorno antecipado e ausência de rollback | falha intermediária deixa estado parcial | unidade transacional e compensação quando necessária |
| AP-08 | Estado global mutável/service locator | HIGH | conexão/cache singleton mutável, globals ou dependência construída internamente | estado compartilhado atravessa requests/testes | composição explícita e ciclo de vida controlado |
| AP-09 | N+1 queries | MEDIUM | query dentro de loop sobre resultados | uma consulta adicional por item | join/eager loading/batch query |
| AP-10 | Validação ausente ou inconsistente | MEDIUM | uso direto de body/query, regras duplicadas, campos não limitados | entrada inválida chega ao domínio/persistência | schema/DTO e validação na fronteira |
| AP-11 | Tratamento de erro disperso/genérico | MEDIUM | `except:`/catch amplo, stack/erro interno na resposta, rollback inconsistente | erros perdem contexto ou contrato varia | erros tipados + middleware/handler central |
| AP-12 | API ou dependência deprecated | MEDIUM | warning oficial, API marcada deprecated, pacote sem suporte ou lockfile com aviso | uso/versão confirmado em fonte oficial ou tooling local | equivalente moderno e teste de compatibilidade |
| AP-13 | Acoplamento forte sem inversão | HIGH | controller instancia banco/gateway; domínio importa framework | dependência concreta impede isolamento | portas/adapters ou injeção proporcional à stack |
| AP-14 | Duplicação de regra/serialização | MEDIUM | blocos equivalentes em rotas/modelos | mesma regra muda em múltiplos locais | extrair função, schema ou componente coeso |
| AP-15 | Magic values e nomes opacos | LOW | números/status/strings espalhados; `u`, `e`, `cc` | significado depende de contexto implícito | constantes, enums e nomes de domínio |
| AP-16 | Logging improvisado | LOW/MEDIUM | `print`/`console.log`, ausência de nível/correlação ou dados sensíveis | log operacional não estruturado ou vazamento | logger estruturado, níveis, redaction e correlation ID |

## APIs deprecated

Não confie apenas no nome ou na memória. Verifique ao menos uma fonte aplicável: warning do compilador/runtime, metadata do lockfile, linter, documentação instalada ou documentação oficial quando o acesso estiver disponível. Registre API atual, versão, substituto recomendado, impacto e evidência. Não atualize major versions durante refatoração arquitetural sem plano e autorização compatíveis.

## Regras de findings

- Um finding representa uma causa raiz; liste ocorrências relacionadas no mesmo item quando a correção for única.
- Use intervalo mínimo suficiente (`arquivo:linha` ou `arquivo:início-fim`).
- Separe evidência observada de impacto inferido.
- Não reporte “arquivo grande”, “sem MVC” ou “nome ruim” sem explicar a responsabilidade/risco concreto.
- Não transforme ausência de ferramenta ou teste em prova de defeito.
