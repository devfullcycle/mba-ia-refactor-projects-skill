import logging

from flask import request

from controllers.request_data import get_required_json
from models import Category, Task, User
from services import report_service
from utils.errors import NotFoundError
from utils.helpers import DEFAULT_PRIORITY, utc_now
from utils.validators import (
    join_tags,
    parse_due_date,
    require,
    validate_priority,
    validate_status,
    validate_title,
)

logger = logging.getLogger(__name__)


def list_tasks():
    now = utc_now()
    return [
        {
            **task.to_dict(),
            'overdue': task.is_overdue(now),
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        }
        for task in Task.list_with_relations()
    ]


def get_task(task_id):
    task = _find_task(task_id)
    return {**task.to_dict(), 'overdue': task.is_overdue(utc_now())}


def create_task():
    data = get_required_json()

    task = Task(
        title=validate_title(require(data.get('title'), 'Título é obrigatório')),
        description=data.get('description', ''),
        status=validate_status(data.get('status', 'pending')),
        priority=validate_priority(data.get('priority', DEFAULT_PRIORITY)),
        user_id=_validate_user_id(data.get('user_id')),
        category_id=_validate_category_id(data.get('category_id')),
    )
    if data.get('due_date'):
        task.due_date = parse_due_date(
            data['due_date'], 'Formato de data inválido. Use YYYY-MM-DD'
        )
    if data.get('tags'):
        task.tags = join_tags(data['tags'])

    task.save('Erro ao criar task')
    logger.info('task criada id=%s', task.id)
    return task.to_dict()


def update_task(task_id):
    task = _find_task(task_id)
    data = get_required_json()

    if 'title' in data:
        task.title = validate_title(data['title'])
    if 'description' in data:
        task.description = data['description']
    if 'status' in data:
        task.status = validate_status(data['status'])
    if 'priority' in data:
        task.priority = validate_priority(data['priority'])
    if 'user_id' in data:
        task.user_id = _validate_user_id(data['user_id'])
    if 'category_id' in data:
        task.category_id = _validate_category_id(data['category_id'])
    if 'due_date' in data:
        due_date = data['due_date']
        task.due_date = parse_due_date(due_date, 'Formato de data inválido') if due_date else None
    if 'tags' in data:
        task.tags = join_tags(data['tags'])

    # Explícito porque onupdate não dispara quando nenhum outro campo muda.
    task.updated_at = utc_now()
    task.save('Erro ao atualizar')
    logger.info('task atualizada id=%s', task_id)
    return task.to_dict()


def delete_task(task_id):
    _find_task(task_id).delete('Erro ao deletar')
    logger.info('task deletada id=%s', task_id)
    return {'message': 'Task deletada com sucesso'}


def search_tasks():
    priority = request.args.get('priority')
    user_id = request.args.get('user_id')
    tasks = Task.search(
        text=request.args.get('q'),
        status=request.args.get('status'),
        priority=int(priority) if priority else None,
        user_id=int(user_id) if user_id else None,
    )
    return [task.to_dict() for task in tasks]


def get_stats():
    return report_service.build_task_stats(utc_now())


def _find_task(task_id):
    task = Task.find(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    return task


def _validate_user_id(user_id):
    if user_id and not User.find(user_id):
        raise NotFoundError('Usuário não encontrado')
    return user_id


def _validate_category_id(category_id):
    if category_id and not Category.find(category_id):
        raise NotFoundError('Categoria não encontrada')
    return category_id
