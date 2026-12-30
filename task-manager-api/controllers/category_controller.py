import logging

from flask import jsonify, request

from utils.errors import NotFoundError
from validators.category_validator import validate_category_changes, validate_new_category

logger = logging.getLogger(__name__)


class CategoryController:
    def __init__(self, category_model, task_model):
        self.category_model = category_model
        self.task_model = task_model

    def index(self):
        task_counts = self.task_model.count_by_category()
        return jsonify([
            {**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
            for category in self.category_model.find_all()
        ]), 200

    def create(self):
        category = self.category_model(**validate_new_category(request.get_json()))
        category.save()
        logger.info('Categoria criada: category_id=%s', category.id)
        return jsonify(category.to_dict()), 201

    def update(self, category_id):
        category = self._get_category(category_id)
        category.apply_changes(validate_category_changes(request.get_json()))
        category.save()
        logger.info('Categoria atualizada: category_id=%s', category.id)
        return jsonify(category.to_dict()), 200

    def delete(self, category_id):
        self._get_category(category_id).delete()
        logger.info('Categoria deletada: category_id=%s', category_id)
        return jsonify({'message': 'Categoria deletada'}), 200

    def _get_category(self, category_id):
        category = self.category_model.find_by_id(category_id)
        if not category:
            raise NotFoundError('Categoria não encontrada')
        return category
