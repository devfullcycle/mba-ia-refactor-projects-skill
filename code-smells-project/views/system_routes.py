from flask import Blueprint
from controllers.health_controller import HealthController
from controllers.system_controller import SystemController
from middlewares.auth import require_admin_token

system_bp = Blueprint("system", __name__)

system_bp.route("/", methods=["GET"])(HealthController.index)
system_bp.route("/health", methods=["GET"])(HealthController.health_check)
system_bp.route("/metrics", methods=["GET"])(HealthController.metrics)
system_bp.route("/admin/reset-db", methods=["POST"])(
    require_admin_token(SystemController.reset_database)
)
system_bp.route("/admin/query", methods=["POST"])(SystemController.query_bloqueada)
