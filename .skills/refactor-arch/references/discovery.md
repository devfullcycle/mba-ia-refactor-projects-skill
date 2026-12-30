# Análise e descoberta do projeto

Use este guia na Fase 1. O script fornece indicadores; confirme versões e relações nos arquivos primários.

## Ordem de investigação

1. Inventário: `.gitignore`, manifests, lockfiles, árvore rasa, linguagens e contagem de fontes.
2. Stack: runtime, framework, versões, build, testes e comandos de execução.
3. Entry points: criação da aplicação, registro de rotas, composição de dependências e inicialização do banco.
4. Arquitetura: módulos, direção das dependências e mistura/separação entre entrada, fluxo, domínio, persistência e apresentação.
5. Domínio: substantivos recorrentes em rotas, modelos, tabelas e documentação; confirme pelo menos um fluxo representativo.
6. Operação: configuração, variáveis de ambiente, serviços externos, migrações e observabilidade.

## Evidências por ecossistema

| Sinal | O que pode indicar | Como confirmar |
| --- | --- | --- |
| `requirements.txt`, `pyproject.toml`, `Pipfile` | Python e dependências | imports, lockfile e comando de execução |
| `package.json`, lockfile | Node.js/JavaScript/TypeScript | scripts, `engines`, imports e entry point |
| Flask/FastAPI/Django, Express/Nest | framework web | dependência + criação da app + rotas |
| SQLAlchemy, sqlite3, pg, mongoose | persistência | inicialização, modelos, queries e configuração |
| `app.py`, `main.py`, `src/app.js`, `server.*` | entry point candidato | bloco de inicialização ou script do manifest |
| `models`, `routes`, `controllers`, `services` | arquitetura declarada | responsabilidades reais e imports, não nomes |

Para outras stacks, aplique a mesma triangulação: manifest, uso no código e comando de execução. Versão ausente ou intervalos como `^4.18.2` devem ser descritos honestamente; prefira o lockfile para a versão instalada.

O campo `domain_candidates` produzido pelo script é heurístico e deriva apenas da aplicação atual. Confirme o domínio cruzando ao menos dois sinais independentes, como rota + entidade, tabela + caso de uso ou documentação + fluxo executável. Não copie candidatos, exemplos ou achados para os arquivos da skill.

## Mapeamento arquitetural

Registre:

- componentes e responsabilidades observadas;
- entrada → coordenação → domínio/persistência → resposta;
- dependências diretas e estado compartilhado;
- tabelas/coleções e integrações externas;
- testes existentes e lacunas;
- componentes analisados, parciais, pendentes ou excluídos.

Uma pasta `models/` não comprova MVC. Uma API sem HTML pode usar a camada View como serialização/representação HTTP. Serviços podem continuar existindo quando encapsulam casos de uso ou integrações.

## Resumo obrigatório da Fase 1

```text
PHASE 1: PROJECT ANALYSIS
Project:       <nome>
Language:      <linguagem e versão ou NÃO VERIFICADO>
Framework:     <framework e versão ou NÃO VERIFICADO>
Dependencies:  <principais>
Domain:        <descrição confirmada>
Architecture:  <estilo atual e evidência resumida>
Source files:  <N analisados de M elegíveis>
Persistence:   <banco/ORM/tabelas ou NÃO VERIFICADO>
Entry point:   <arquivo:linha>
Limitations:   <lacunas relevantes>
```

Use [../templates/hld-as-is.md](../templates/hld-as-is.md) para o HLD. O HLD descreve somente o estado atual, sem recomendações.
