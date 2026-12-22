import logging

from flask import request

from controllers.request_data import get_required_json
from models import Category
from utils.errors import NotFoundError
from utils.helpers import DEFAULT_COLOR
from utils.validators import require

logger = logging.getLogger(__name__)

UPDATABLE_FIELDS = ('name', 'description', 'color')


def list_categories():
    return [
        {**category.to_dict(), 'task_count': task_count}
        for category, task_count in Category.list_with_task_count()
    ]


def create_category():
    data = get_required_json()
    category = Category(
        name=require(data.get('name'), 'Nome é obrigatório'),
        description=data.get('description', ''),
        color=data.get('color', DEFAULT_COLOR),
    )
    category.save('Erro ao criar categoria')
    logger.info('categoria criada id=%s', category.id)
    return category.to_dict()


def update_category(category_id):
    category = _find_category(category_id)
    # Corpo vazio é aceito nesta rota: devolve a categoria sem alterações.
    data = request.get_json()
    for field in UPDATABLE_FIELDS:
        if field in data:
            setattr(category, field, data[field])
    category.save('Erro ao atualizar')
    logger.info('categoria atualizada id=%s', category_id)
    return category.to_dict()


def delete_category(category_id):
    _find_category(category_id).delete('Erro ao deletar')
    logger.info('categoria deletada id=%s', category_id)
    return {'message': 'Categoria deletada'}


def _find_category(category_id):
    category = Category.find(category_id)
    if not category:
        raise NotFoundError('Categoria não encontrada')
    return category
