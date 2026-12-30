import logging

from flask import jsonify, request

from utils.errors import NotFoundError
from utils.helpers import utc_now
from validators.task_validator import (
    validate_new_task,
    validate_task_changes,
    validate_task_search,
)

logger = logging.getLogger(__name__)


class TaskController:
    def __init__(self, task_model, user_model, category_model, report_service):
        self.task_model = task_model
        self.user_model = user_model
        self.category_model = category_model
        self.report_service = report_service

    def index(self):
        tasks = self.task_model.find_all_with_relations()
        return jsonify([task.to_list_dict() for task in tasks]), 200

    def show(self, task_id):
        return jsonify(self._get_task(task_id).to_detail_dict()), 200

    def create(self):
        data = validate_new_task(request.get_json())
        self._ensure_references_exist(data)
        task = self.task_model(**data)
        task.save()
        logger.info('Task criada: task_id=%s', task.id)
        return jsonify(task.to_dict()), 201

    def update(self, task_id):
        task = self._get_task(task_id)
        changes = validate_task_changes(request.get_json())
        self._ensure_references_exist(changes)
        task.apply_changes({**changes, 'updated_at': utc_now()})
        task.save()
        logger.info('Task atualizada: task_id=%s', task.id)
        return jsonify(task.to_dict()), 200

    def delete(self, task_id):
        self._get_task(task_id).delete()
        logger.info('Task deletada: task_id=%s', task_id)
        return jsonify({'message': 'Task deletada com sucesso'}), 200

    def search(self):
        filters = validate_task_search(request.args)
        return jsonify([task.to_dict() for task in self.task_model.search(**filters)]), 200

    def stats(self):
        return jsonify(self.report_service.task_stats()), 200

    def _get_task(self, task_id):
        task = self.task_model.find_by_id(task_id)
        if not task:
            raise NotFoundError('Task não encontrada')
        return task

    def _ensure_references_exist(self, data):
        user_id, category_id = data.get('user_id'), data.get('category_id')
        if user_id is not None and not self.user_model.find_by_id(user_id):
            raise NotFoundError('Usuário não encontrado')
        if category_id is not None and not self.category_model.find_by_id(category_id):
            raise NotFoundError('Categoria não encontrada')
