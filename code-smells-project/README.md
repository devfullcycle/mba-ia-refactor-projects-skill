# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: sem ele, a aplicação usa os valores padrão
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Configuração

As variáveis ficam em `.env` e estão descritas em `.env.example`. Defina `SECRET_KEY` para que os tokens continuem válidos depois de reiniciar o servidor. Por padrão, o servidor só aceita conexões locais e nenhuma origem CORS.

## Autenticação

`POST /login` retorna um `token`, válido por 1 hora. Envie-o nas rotas protegidas:

```
Authorization: Bearer <token>
```

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Próprio usuário ou admin | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `POST /pedidos` |
| Somente admin | as demais |

O usuário admin vem dos dados de exemplo (`src/database/seed.py`). A senha dele é conhecida: troque-a antes de expor a aplicação.

## Estrutura

```
app.py              entrada: carrega .env e inicia o servidor
src/app.py          monta a aplicação e as dependências
src/config/         leitura das variáveis de ambiente
src/database/       conexão, tabelas e dados de exemplo
src/models/         acesso a dados
src/services/       regras de negócio, autenticação e notificações
src/controllers/    fluxo de cada requisição
src/validators/     validação de entrada
src/views/          rotas e serialização
src/middlewares/    autenticação e tratamento de erros
```
