# Arquitetura MVC alvo

Use MVC como separação de responsabilidades adaptada ao framework. Preserve camadas úteis já existentes, como services, repositories, schemas, adapters e middlewares.

## Responsabilidades

| Camada | Deve fazer | Não deve fazer |
| --- | --- | --- |
| Model | representar domínio/dados, invariantes e operações de persistência coesas | conhecer request/response, status HTTP ou renderização |
| View/Route | declarar rotas, ligar middleware e representar/serializar a resposta | conter regras de negócio, transações ou queries |
| Controller | traduzir entrada, invocar caso de uso/model e escolher resposta | implementar persistência detalhada ou integração concreta |
| Service/Use case | orquestrar regra de negócio reutilizável e fronteira transacional | depender de detalhes HTTP |
| Repository/Adapter | encapsular banco e integrações externas | decidir política de negócio |
| Config/Composition root | carregar configuração e conectar dependências | espalhar globals mutáveis |
| Error middleware | mapear erros tipados para respostas consistentes | ocultar falhas ou vazar detalhes internos |

Em APIs, “View” pode ser a combinação de route + serializer/DTO; não crie templates HTML artificiais. Em frameworks opinionados, mantenha nomenclatura e mecanismos nativos quando as responsabilidades estiverem separadas.

## Direção de dependências

```text
route/view -> controller -> service/use case -> model/repository
                         -> ports <- external adapters
composition root constrói e conecta as dependências
```

O domínio não deve importar o framework web. Controllers podem depender de abstrações ou componentes coesos; introduza interfaces somente quando houver múltiplas implementações, necessidade de isolamento ou fronteira externa relevante.

## Estruturas possíveis

Flask pequeno:

```text
src/
  app.py
  config.py
  routes/
  controllers/
  models/
  services/
  errors.py
```

Express pequeno:

```text
src/
  app.js
  server.js
  routes/
  controllers/
  models/
  services/
  repositories/
  middleware/
  config/
```

Essas árvores são exemplos, não requisitos. Prefira mudança incremental à renomeação massiva.

## Critérios arquiteturais

- entry point claro e sem regra de negócio;
- rotas finas e contratos HTTP preservados;
- controllers coordenam, não acumulam algoritmo de domínio;
- persistência isolada de HTTP;
- configuração externa, validada no startup e sem valores secretos padrão;
- erros centralizados e observáveis;
- dependências criadas no composition root;
- transações delimitam operações atômicas;
- serialização não expõe campos sensíveis;
- testes podem exercitar regra de negócio sem subir servidor ou banco real quando apropriado.

Uma refatoração não está concluída só porque novas pastas existem. Verifique imports, responsabilidades e fluxo real.
