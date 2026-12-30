from flask import g, jsonify, request

from utils.errors import NotFoundError
from validators.user_validator import validate_new_user, validate_user_changes


class UserController:
    def __init__(self, user_model, task_model, user_service):
        self.user_model = user_model
        self.task_model = task_model
        self.user_service = user_service

    def index(self):
        users = self.user_service.list_with_task_count()
        return jsonify([{**user.to_dict(), 'task_count': count} for user, count in users]), 200

    def show(self, user_id):
        user = self._get_user(user_id)
        tasks = self.task_model.find_by_user(user_id)
        return jsonify({**user.to_dict(), 'tasks': [task.to_dict() for task in tasks]}), 200

    def create(self):
        data = validate_new_user(request.get_json())
        user = self.user_service.create(data, actor=g.current_user)
        return jsonify(user.to_dict()), 201

    def update(self, user_id):
        user = self._get_user(user_id)
        changes = validate_user_changes(request.get_json())
        self.user_service.update(user, changes, actor=g.current_user)
        return jsonify(user.to_dict()), 200

    def delete(self, user_id):
        self.user_service.delete(self._get_user(user_id))
        return jsonify({'message': 'Usuário deletado com sucesso'}), 200

    def tasks(self, user_id):
        self._get_user(user_id)
        tasks = self.task_model.find_by_user(user_id)
        return jsonify([task.to_user_task_dict() for task in tasks]), 200

    def _get_user(self, user_id):
        user = self.user_model.find_by_id(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')
        return user
