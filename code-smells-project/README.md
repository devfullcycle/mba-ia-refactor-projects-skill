# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo. As senhas são gravadas com hash; as de um banco criado por versões anteriores são convertidas no início.

## Configuração

Todas as variáveis de ambiente são opcionais. Veja também o `.env.example`.

| Variável | Uso | Sem ela |
| --- | --- | --- |
| `SECRET_KEY` | chave secreta do Flask | valor aleatório a cada início |
| `ADMIN_TOKEN` | token das rotas `/admin`, enviado no cabeçalho `X-Admin-Token` | as rotas `/admin` respondem 403 |
| `APP_DEBUG` | `1` ou `true` ativa o modo debug | debug desligado |
| `DATABASE_PATH` | caminho do banco SQLite | `loja.db` |

## Estrutura

- `app.py`: monta as camadas e abre a porta
- `config/`: leitura das variáveis de ambiente
- `routes/`: URLs e leitura da requisição
- `controllers/`: validação e condução de cada caso de uso
- `services/`: criação de pedido, relatório de vendas e notificações
- `models/`: esquema e acesso ao banco
- `middlewares/`: token administrativo e tratamento de erros
