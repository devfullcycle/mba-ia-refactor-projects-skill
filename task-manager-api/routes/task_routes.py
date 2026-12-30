from flask import Blueprint


def create_task_blueprint(controller, auth):
    blueprint = Blueprint('tasks', __name__)

    def add(path, name, handler, method):
        blueprint.add_url_rule(path, name, auth.require(handler), methods=[method])

    add('/tasks', 'index', controller.index, 'GET')
    add('/tasks', 'create', controller.create, 'POST')
    add('/tasks/search', 'search', controller.search, 'GET')
    add('/tasks/stats', 'stats', controller.stats, 'GET')
    add('/tasks/<int:task_id>', 'show', controller.show, 'GET')
    add('/tasks/<int:task_id>', 'update', controller.update, 'PUT')
    add('/tasks/<int:task_id>', 'delete', controller.delete, 'DELETE')
    return blueprint
