"""Dados iniciais de desenvolvimento. Apaga o conteúdo atual antes de popular."""
from datetime import timedelta

from src.config.database import db, transacao
from src.models import Category, Task, User
from src.utils.datas import utc_agora

USUARIOS = [
    {"name": "João Silva", "email": "joao@email.com", "senha": "1234", "role": "admin"},
    {"name": "Maria Santos", "email": "maria@email.com", "senha": "abcd", "role": "user"},
    {"name": "Pedro Oliveira", "email": "pedro@email.com", "senha": "pass", "role": "manager"},
]

CATEGORIAS = [
    {"name": "Backend", "description": "Tarefas de backend", "color": "#3498db"},
    {"name": "Frontend", "description": "Tarefas de frontend", "color": "#2ecc71"},
    {"name": "DevOps", "description": "Tarefas de infraestrutura", "color": "#e74c3c"},
    {"name": "Bug", "description": "Correção de bugs", "color": "#e67e22"},
]

# usuario e categoria são posições nas listas acima; prazo_dias é relativo a hoje.
TASKS = [
    {"title": "Implementar autenticação JWT", "description": "Adicionar autenticação real com JWT", "status": "pending", "priority": 1, "usuario": 0, "categoria": 0, "prazo_dias": -3},
    {"title": "Criar tela de login", "description": "Tela de login responsiva", "status": "in_progress", "priority": 2, "usuario": 1, "categoria": 1, "prazo_dias": 5},
    {"title": "Configurar CI/CD", "description": "Pipeline com GitHub Actions", "status": "done", "priority": 2, "usuario": 2, "categoria": 2, "tags": "devops,ci,github"},
    {"title": "Corrigir bug no filtro de busca", "description": "Filtro não funciona com caracteres especiais", "status": "pending", "priority": 1, "usuario": 0, "categoria": 3, "prazo_dias": -1},
    {"title": "Adicionar paginação na API", "description": "Endpoints retornam todos os registros", "status": "pending", "priority": 3, "usuario": 0, "categoria": 0, "prazo_dias": 10},
    {"title": "Escrever testes unitários", "description": "Cobertura mínima de 80%", "status": "pending", "priority": 2, "usuario": 1, "categoria": 0},
    {"title": "Documentar API com Swagger", "description": "Gerar documentação automática", "status": "cancelled", "priority": 4, "usuario": 2, "categoria": 0},
    {"title": "Refatorar models", "description": "Melhorar organização dos models", "status": "in_progress", "priority": 3, "usuario": 1, "categoria": 0, "tags": "refactor,tech-debt"},
    {"title": "Configurar monitoramento", "description": "Prometheus + Grafana", "status": "pending", "priority": 4, "usuario": 2, "categoria": 2, "prazo_dias": 20},
    {"title": "Melhorar validações de input", "description": "Usar marshmallow ou pydantic", "status": "pending", "priority": 3, "usuario": 0, "categoria": 0, "tags": "improvement,validation"},
]


def popular(gerar_hash):
    """Recria os dados numa única transação e devolve as quantidades inseridas."""
    agora = utc_agora()
    with transacao():
        for model in (Task, User, Category):
            db.session.execute(db.delete(model))

        usuarios = [
            User(
                name=dados["name"],
                email=dados["email"],
                password=gerar_hash(dados["senha"]),
                role=dados["role"],
            )
            for dados in USUARIOS
        ]
        categorias = [Category(**dados) for dados in CATEGORIAS]
        for entidade in usuarios + categorias:  # um flush por vez mantém a ordem dos ids
            db.session.add(entidade)
            db.session.flush()

        for dados in TASKS:
            prazo = dados.get("prazo_dias")
            db.session.add(
                Task(
                    title=dados["title"],
                    description=dados["description"],
                    status=dados["status"],
                    priority=dados["priority"],
                    user_id=usuarios[dados["usuario"]].id,
                    category_id=categorias[dados["categoria"]].id,
                    due_date=agora + timedelta(days=prazo) if prazo is not None else None,
                    tags=dados.get("tags"),
                )
            )
            db.session.flush()
    return {"usuários": len(USUARIOS), "categorias": len(CATEGORIAS), "tasks": len(TASKS)}
