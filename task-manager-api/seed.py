"""Script para popular o banco com dados iniciais.

Apaga os dados existentes. As contas e senhas servem só para desenvolvimento.
"""
from datetime import timedelta

from app import create_app
from database import db, transaction
from models import Category, Task, User
from models.user import ROLE_ADMIN, ROLE_MANAGER, ROLE_USER
from utils.helpers import utc_now


def build_user(name, email, password, role):
    user = User(name=name, email=email, role=role)
    user.set_password(password)
    return user


def build_tasks(admin, member, manager, backend, frontend, devops, bug):
    now = utc_now()
    tasks_data = [
        {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user_id': admin.id, 'category_id': backend.id, 'due_date': now - timedelta(days=3)},
        {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user_id': member.id, 'category_id': frontend.id, 'due_date': now + timedelta(days=5)},
        {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user_id': manager.id, 'category_id': devops.id, 'tags': 'devops,ci,github'},
        {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user_id': admin.id, 'category_id': bug.id, 'due_date': now - timedelta(days=1)},
        {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user_id': admin.id, 'category_id': backend.id, 'due_date': now + timedelta(days=10)},
        {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user_id': member.id, 'category_id': backend.id},
        {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user_id': manager.id, 'category_id': backend.id},
        {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user_id': member.id, 'category_id': backend.id, 'tags': 'refactor,tech-debt'},
        {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user_id': manager.id, 'category_id': devops.id, 'due_date': now + timedelta(days=20)},
        {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user_id': admin.id, 'category_id': backend.id, 'tags': 'improvement,validation'},
    ]
    return [Task(**task_data) for task_data in tasks_data]


def seed_data():
    with create_app().app_context():
        with transaction() as session:
            for model in (Task, User, Category):
                session.execute(db.delete(model))

            admin = build_user('João Silva', 'joao@email.com', '1234', ROLE_ADMIN)
            member = build_user('Maria Santos', 'maria@email.com', 'abcd', ROLE_USER)
            manager = build_user('Pedro Oliveira', 'pedro@email.com', 'pass', ROLE_MANAGER)
            users = [admin, member, manager]

            backend = Category(name='Backend', description='Tarefas de backend', color='#3498db')
            frontend = Category(name='Frontend', description='Tarefas de frontend', color='#2ecc71')
            devops = Category(name='DevOps', description='Tarefas de infraestrutura', color='#e74c3c')
            bug = Category(name='Bug', description='Correção de bugs', color='#e67e22')
            categories = [backend, frontend, devops, bug]

            session.add_all(users + categories)
            session.flush()  # gera os ids usados pelas tasks
            session.add_all(build_tasks(*users, *categories))

        print("Seed concluído com sucesso!")
        print(f"  {User.count()} usuários")
        print(f"  {Category.count()} categorias")
        print(f"  {Task.count()} tasks")


if __name__ == '__main__':
    seed_data()
