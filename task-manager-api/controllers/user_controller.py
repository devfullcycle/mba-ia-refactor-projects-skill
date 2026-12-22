import logging

from controllers.request_data import get_required_json
from models import Task, User
from utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from utils.helpers import utc_now
from utils.validators import require, validate_email, validate_password, validate_role

logger = logging.getLogger(__name__)

USER_TASK_FIELDS = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date')
# Token de demonstração previsto no contrato: nenhuma rota o verifica.
DEMO_TOKEN_PREFIX = 'fake-jwt-token-'


def list_users():
    return [
        {**user.to_dict(), 'task_count': task_count}
        for user, task_count in User.list_with_task_count()
    ]


def get_user(user_id):
    user = find_user(user_id)
    return {**user.to_dict(), 'tasks': [task.to_dict() for task in Task.list_by_user(user_id)]}


def create_user():
    data = get_required_json()
    name = require(data.get('name'), 'Nome é obrigatório')
    email = require(data.get('email'), 'Email é obrigatório')
    password = require(data.get('password'), 'Senha é obrigatória')

    validate_email(email)
    validate_password(password, 'Senha deve ter no mínimo 4 caracteres')
    _ensure_email_available(email)

    user = User(name=name, email=email, role=validate_role(data.get('role', 'user')))
    user.set_password(password)
    user.save('Erro ao criar usuário')
    logger.info('usuário criado id=%s', user.id)
    return user.to_dict()


def update_user(user_id):
    user = find_user(user_id)
    data = get_required_json()

    if 'name' in data:
        user.name = data['name']
    if 'email' in data:
        email = validate_email(data['email'])
        _ensure_email_available(email, ignored_user_id=user_id)
        user.email = email
    if 'password' in data:
        user.set_password(validate_password(data['password'], 'Senha muito curta'))
    if 'role' in data:
        user.role = validate_role(data['role'])
    if 'active' in data:
        user.active = data['active']

    user.save('Erro ao atualizar')
    logger.info('usuário atualizado id=%s', user_id)
    return user.to_dict()


def delete_user(user_id):
    find_user(user_id).delete('Erro ao deletar')
    logger.info('usuário deletado id=%s', user_id)
    return {'message': 'Usuário deletado com sucesso'}


def list_user_tasks(user_id):
    find_user(user_id)
    now = utc_now()
    result = []
    for task in Task.list_by_user(user_id):
        task_data = task.to_dict()
        entry = {field: task_data[field] for field in USER_TASK_FIELDS}
        entry['overdue'] = task.is_overdue(now)
        result.append(entry)
    return result


def login():
    data = get_required_json()
    email = require(data.get('email'), 'Email e senha são obrigatórios')
    password = require(data.get('password'), 'Email e senha são obrigatórios')

    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    user.upgrade_legacy_password(password)
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    return {
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': f'{DEMO_TOKEN_PREFIX}{user.id}',
    }


def find_user(user_id):
    user = User.find(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def _ensure_email_available(email, ignored_user_id=None):
    existing = User.find_by_email(email)
    if existing and existing.id != ignored_user_id:
        raise ConflictError('Email já cadastrado')
