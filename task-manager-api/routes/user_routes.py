from flask import Blueprint

from models.user import ROLE_ADMIN, STAFF_ROLES

ADMIN_ONLY = (ROLE_ADMIN,)


def create_user_blueprint(controller, auth):
    blueprint = Blueprint('users', __name__)

    def add(path, name, handler, method):
        blueprint.add_url_rule(path, name, handler, methods=[method])

    add('/users', 'index', auth.require(controller.index, STAFF_ROLES), 'GET')
    add('/users', 'create', auth.optional(controller.create), 'POST')
    add('/users/<int:user_id>', 'show',
        auth.require(controller.show, STAFF_ROLES, allow_self=True), 'GET')
    add('/users/<int:user_id>', 'update',
        auth.require(controller.update, ADMIN_ONLY, allow_self=True), 'PUT')
    add('/users/<int:user_id>', 'delete', auth.require(controller.delete, ADMIN_ONLY), 'DELETE')
    add('/users/<int:user_id>/tasks', 'tasks',
        auth.require(controller.tasks, STAFF_ROLES, allow_self=True), 'GET')
    return blueprint
