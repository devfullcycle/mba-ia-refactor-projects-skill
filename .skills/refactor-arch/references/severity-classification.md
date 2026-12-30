# Classificação de severidade

Classifique pelo impacto demonstrável no contexto, não apenas pelo nome do smell. A severidade do catálogo é inicial e pode subir ou descer com justificativa.

| Severidade | Critério | Exemplos |
| --- | --- | --- |
| CRITICAL | Exploração plausível, exposição de segredos/dados, corrupção/perda de dados, indisponibilidade grave ou colapso completo de responsabilidades | SQL injection alcançável; endpoint administrativo sem autenticação; credencial ativa no código; God Class que concentra roteamento, banco e regras críticas |
| HIGH | Violação forte de MVC/SOLID, segurança relevante ou acoplamento que impede teste/manutenção e cria alto risco de regressão | regra pesada em controller; hash inseguro de senha; estado global mutável; ausência de transação em fluxo financeiro |
| MEDIUM | Defeito localizado de qualidade, validação, desempenho ou padronização com impacto moderado | N+1; validação incompleta; tratamento de erro disperso; API deprecated com migração conhecida |
| LOW | Legibilidade e manutenção local sem impacto funcional imediato | nomes opacos; magic numbers; duplicação pequena; logging improvisado sem dado sensível |

## Fatores de ajuste

- **Explorabilidade:** entrada externa alcança o problema?
- **Blast radius:** quantos fluxos/dados são afetados?
- **Probabilidade:** o caminho ocorre em produção ou é apenas código morto?
- **Detectabilidade e recuperação:** há teste, transação, alerta ou rollback?
- **Evidência:** impacto confirmado, inferido ou não verificado?

Não reduza falhas de segurança somente porque o projeto é de demonstração. Não promova tamanho de arquivo isoladamente a God Class: confirme múltiplas responsabilidades e acoplamento. Dependência deprecated sem uso alcançável ou impacto conhecido costuma ser MEDIUM/LOW, não CRITICAL.
