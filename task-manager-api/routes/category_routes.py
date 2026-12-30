from flask import Blueprint

from models.user import STAFF_ROLES


def create_category_blueprint(controller, auth):
    blueprint = Blueprint('categories', __name__)

    def add(path, name, handler, method):
        blueprint.add_url_rule(path, name, handler, methods=[method])

    add('/categories', 'index', auth.require(controller.index), 'GET')
    add('/categories', 'create', auth.require(controller.create, STAFF_ROLES), 'POST')
    add('/categories/<int:category_id>', 'update', auth.require(controller.update, STAFF_ROLES), 'PUT')
    add('/categories/<int:category_id>', 'delete',
        auth.require(controller.delete, STAFF_ROLES), 'DELETE')
    return blueprint
