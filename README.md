## Análise manual

### code-smells-project

#### [CRITICAL] Vulnerabilidade de SQL Injection

Em vários lugares está simplemente concatenando strings para construir queries SQL, o que permite que um atacante injete código SQL malicioso.


#### [MEDIUM] Código duplicado

Em vários trechos do código, existem duplicação de código como por exemplo nos métodos: get_todos_pedidos e get_pedidos_usuario


#### [MEDIUM] Validação ausente ou inconsistente

Em vários lugares existem uma validação do input do usuário, mas não é o suficiente para garantir que o input seja seguro e consistente. Por exemplo, é possível atualizar um produto com quantidade negativa.


#### Magic numbers na regra de desconto

Magic numbers estão soltos no código o que fica difícil de entender o que eles representam e difícil de manter. Exemplo no models.py tem valores 10000, 5000 e 1000. 

#### `print` no lugar de logging

Utilizar `print` para depuração em produção é uma prática ruim e pode expor informações sensíveis.


### ecommerce-api-legacy

#### [CRITICAL] Credenciais hardcoded

As credenciais de acesso do banco de dados estão hardcoded no código, o que representa um risco de segurança significativo.


#### [MEDIUM] Queries N+1 no relatório financeiro

Em algumas partes do código, está sendo feito uma consulta ao banco de dados dentro de um loop, o que pode gerar muitas consultas desnecessárias e impactar a performance do sistema. Por exemplo, na rota: /api/admin/financial-report 

#### [MEDIUM] Checkout sem transação

Ao fazer um checkout, rota: /api/checkout, cada operação é feita de forma independente, sem uma transação que garanta a consistência dos dados.

#### [LOW] Variáveis com nomes pouco descritivos

Em várias partes do código existem variáveis com nomes pouco descritivos, como por exemplo: `u`, `u`, `p`, o que dificulta a compreensão do código.

#### [LOW] Importações não utilizadas

Em alguns casos algumas importações são feitas, como no caso de `totalRevenue` no `src/AppManager.js` mas nunca é utilizado.


### task-manager-api

#### [CRITICAL] Autenticação falsa

Em `routes/user_routes.py` ao realizar um login, é retornado um token `fake-jwt-token-<id>`, o que não é nada seguro e fácil de burlar.


#### [MEDIUM] Regra de "task atrasada" duplicada

Existem códigos duplicados e espalhados como por exemplo em relação
a lógica para validar se uma task está `overdue`.


#### [MEDIUM] Validação de entrada incompleta

Nem todas as validações de entrada estão sendo feitas, como por exemplo, na validação de criar uma categoria, não está validando o conteúdo da cor.

#### [LOW] Condicionais verbosas

Em alguns trechos do código, existem condicionais verbosas que poderiam ser simplificadas, como por exemplo em `models/task.py`.

#### dependências sem uso

Existem dependências adicionadas ao projeto como por exemplo `marshmallow` que não estão sendo utilizadas em nenhum lugar do código.