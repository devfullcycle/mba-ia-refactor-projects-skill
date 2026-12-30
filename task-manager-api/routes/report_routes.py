from flask import Blueprint

from models.user import STAFF_ROLES


def create_report_blueprint(controller, auth):
    blueprint = Blueprint('reports', __name__)
    blueprint.add_url_rule(
        '/reports/summary', 'summary', auth.require(controller.summary, STAFF_ROLES), methods=['GET']
    )
    blueprint.add_url_rule(
        '/reports/user/<int:user_id>', 'user_report',
        auth.require(controller.user_report, STAFF_ROLES, allow_self=True), methods=['GET']
    )
    return blueprint
