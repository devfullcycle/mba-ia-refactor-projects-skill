# Validação da refatoração

A validação compara o mesmo comportamento antes e depois. Não escolha comandos destrutivos nem faça smoke tests contra produção.

## 1. Baseline

Antes de modificar:

- identifique instalação, lint, build, testes, start e health check a partir de manifests/documentação;
- registre revisão Git e alterações locais sem sobrescrevê-las;
- use banco/fixtures descartáveis quando endpoints escrevem dados;
- inventarie rotas: método, caminho, autenticação, input, status e shape essencial;
- execute testes existentes;
- suba a aplicação em porta disponível e ambiente de teste;
- exercite health e ao menos um fluxo representativo de leitura e escrita, quando seguro;
- registre comando, código de saída e resultado como PASS, FAIL ou NÃO VERIFICADO.

Falha preexistente pertence à baseline; não declare regressão nem sucesso sem distingui-la.

## 2. Validação incremental

Após cada transformação:

1. sintaxe/typecheck/lint do arquivo afetado;
2. teste unitário ou de caracterização mais próximo;
3. teste de integração do fluxo afetado;
4. comparação de contrato;
5. inspeção de diff para mudanças acidentais, segredos e artefatos.

Se falhar, pare, preserve a evidência e corrija ou reverta somente o incremento.

## 3. Validação final obrigatória

- instalação/build reproduzível, quando aplicável;
- suite de testes;
- aplicação inicia sem erro;
- health check responde;
- rotas da baseline continuam registradas;
- smoke tests repetidos com mesmos inputs;
- status e payloads essenciais equivalentes;
- escritas e efeitos colaterais esperados confirmados;
- configuração não contém segredos hardcoded;
- findings corrigidos reinvestigados nas linhas atuais;
- nenhuma dependência/arquivo gerado foi incluído por engano.

“Endpoints funcionando” requer execução real. Se a rede, banco ou dependência impedir, marque NÃO VERIFICADO.

## Seleção genérica de smoke tests

Derive os casos exclusivamente dos contratos descobertos na aplicação. Quando existirem e forem seguros, cubra:

- endpoint de saúde ou inicialização;
- uma leitura representativa;
- uma escrita bem-sucedida em armazenamento descartável;
- uma entrada inválida e seu contrato de erro;
- um fluxo autenticado ou autorizado;
- uma falha de dependência controlada.

Não presuma nomes de rotas, entidades, frameworks ou comandos. Não execute operações destrutivas contra dados reais.

## Relatório

Gere `docs/refactoring/validation-report.md`:

```markdown
# Validation Report

| Campo | Baseline | Após refatoração | Resultado |
| --- | --- | --- | --- |
| Build/lint | <evidência> | <evidência> | PASS/FAIL/NÃO VERIFICADO |
| Testes | <n pass/fail> | <n pass/fail> | ... |
| Boot | <comando/resultado> | <comando/resultado> | ... |
| Endpoints | <casos> | <casos> | ... |

## Contract comparison
<rotas, status, payloads e efeitos>

## Findings verification
<ID: resolvido/parcial/pendente + evidência atual>

## Limitations
<serviços indisponíveis, testes ausentes, riscos residuais>
```

A conclusão deve separar: comprovado, falha preexistente, regressão, não verificado e risco residual.
