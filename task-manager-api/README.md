# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. O código segue uma organização MVC: `routes/` mapeia URLs, `controllers/` conduz os casos de uso, `models/` acessa o banco, `services/` calcula os relatórios, `middlewares/` trata erros e `config/` lê o ambiente.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração

Todas as variáveis são opcionais e podem ficar em um arquivo `.env` (veja `.env.example`):

| Variável | Função | Sem ela |
| --- | --- | --- |
| `SECRET_KEY` | chave da aplicação Flask | valor aleatório a cada início, com aviso no log |
| `APP_DEBUG` | `1` ou `true` liga o modo debug | debug desligado |

Bancos criados pela versão anterior continuam funcionando: o hash antigo da senha é trocado pelo novo no primeiro login do usuário.
