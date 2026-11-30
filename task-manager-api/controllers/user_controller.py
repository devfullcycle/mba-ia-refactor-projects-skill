import logging
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload
from database import db
from models.user import User
from models.task import Task
from utils.helpers import (
    MIN_PASSWORD_LENGTH,
    VALID_ROLES,
    sanitize_string,
    validate_email,
)

logger = logging.getLogger(__name__)


class UserController:

    @staticmethod
    def get_all_users():
        """Recupera usuários e contagem de tarefas com query agregada única (sem N+1)."""
        rows = (
            db.session.query(User, func.count(Task.id).label('task_count'))
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .all()
        )
        result = []
        for user, task_count in rows:
            user_data = user.to_dict()
            user_data['task_count'] = task_count
            result.append(user_data)
        return result, 200

    @staticmethod
    def get_user_by_id(user_id: int):
        user = User.query.options(joinedload(User.tasks)).filter(User.id == user_id).first()
        if not user:
            return {'error': 'Usuário não encontrado'}, 404

        data = user.to_dict()
        data['tasks'] = [t.to_dict() for t in user.tasks]
        return data, 200

    @staticmethod
    def create_user(data: dict):
        if not isinstance(data, dict) or not data:
            return {'error': 'Dados inválidos'}, 400

        name = sanitize_string(data.get('name'))
        email = sanitize_string(data.get('email')).lower()
        password = data.get('password')
        role = data.get('role', 'user')

        if not name:
            return {'error': 'Nome é obrigatório'}, 400
        if not email:
            return {'error': 'Email é obrigatório'}, 400
        if not password:
            return {'error': 'Senha é obrigatória'}, 400

        if not validate_email(email):
            return {'error': 'Email inválido'}, 400

        if len(str(password)) < MIN_PASSWORD_LENGTH:
            return {'error': f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres'}, 400

        existing = User.query.filter_by(email=email).first()
        if existing:
            return {'error': 'Email já cadastrado'}, 409

        if role not in VALID_ROLES:
            return {'error': 'Role inválido'}, 400

        user = User()
        user.name = name
        user.email = email
        user.set_password(str(password))
        user.role = role

        try:
            db.session.add(user)
            db.session.commit()
            logger.info("Usuário criado com sucesso: ID %s - '%s'", user.id, user.name)
            return user.to_dict(), 201
        except SQLAlchemyError as exc:
            db.session.rollback()
            logger.error("Erro ao criar usuário: %s", exc, exc_info=True)
            return {'error': 'Erro ao criar usuário'}, 500

    @staticmethod
    def update_user(user_id: int, data: dict):
        user = db.session.get(User, user_id)
        if not user:
            return {'error': 'Usuário não encontrado'}, 404

        if not isinstance(data, dict) or not data:
            return {'error': 'Dados inválidos'}, 400

        if 'name' in data:
            name = sanitize_string(data['name'])
            if name:
                user.name = name

        if 'email' in data:
            email = sanitize_string(data['email']).lower()
            if not validate_email(email):
                return {'error': 'Email inválido'}, 400

            existing = User.query.filter_by(email=email).first()
            if existing and existing.id != user_id:
                return {'error': 'Email já cadastrado'}, 409
            user.email = email

        if 'password' in data:
            pwd = str(data['password']) if data['password'] is not None else ''
            if len(pwd) < MIN_PASSWORD_LENGTH:
                return {'error': 'Senha muito curta'}, 400
            user.set_password(pwd)

        if 'role' in data:
            role = data['role']
            if role not in VALID_ROLES:
                return {'error': 'Role inválido'}, 400
            user.role = role

        if 'active' in data:
            user.active = bool(data['active'])

        try:
            db.session.commit()
            logger.info("Usuário atualizado com sucesso: ID %s", user.id)
            return user.to_dict(), 200
        except SQLAlchemyError as exc:
            db.session.rollback()
            logger.error("Erro ao atualizar usuário %s: %s", user_id, exc, exc_info=True)
            return {'error': 'Erro ao atualizar'}, 500

    @staticmethod
    def delete_user(user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            return {'error': 'Usuário não encontrado'}, 404

        try:
            # Deleção atômica via cascade configurado no SQLAlchemy e ON DELETE CASCADE nativo
            db.session.delete(user)
            db.session.commit()
            logger.info("Usuário deletado com sucesso: ID %s", user_id)
            return {'message': 'Usuário deletado com sucesso'}, 200
        except SQLAlchemyError as exc:
            db.session.rollback()
            logger.error("Erro ao deletar usuário %s: %s", user_id, exc, exc_info=True)
            return {'error': 'Erro ao deletar'}, 500

    @staticmethod
    def get_user_tasks(user_id: int):
        user = db.session.get(User, user_id)
        if not user:
            return {'error': 'Usuário não encontrado'}, 404

        tasks = Task.query.filter_by(user_id=user_id).all()
        result = []
        for t in tasks:
            task_data = {
                'id': t.id,
                'title': t.title,
                'description': t.description,
                'status': t.status,
                'priority': t.priority,
                'created_at': str(t.created_at),
                'due_date': str(t.due_date) if t.due_date else None,
                'overdue': t.is_overdue()
            }
            result.append(task_data)
        return result, 200

    @staticmethod
    def login(data: dict):
        if not isinstance(data, dict) or not data:
            return {'error': 'Dados inválidos'}, 400

        email = sanitize_string(data.get('email')).lower()
        password = data.get('password')

        if not email or not password:
            return {'error': 'Email e senha são obrigatórios'}, 400

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(str(password)):
            return {'error': 'Credenciais inválidas'}, 401

        if not user.active:
            return {'error': 'Usuário inativo'}, 403

        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': f'fake-jwt-token-{user.id}'
        }, 200
