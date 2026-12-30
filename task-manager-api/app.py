import logging

from flask import Flask
from flask_cors import CORS

from config.settings import load_settings
from controllers.auth_controller import AuthController
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.system_controller import SystemController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import db
from middlewares.auth import AuthMiddleware
from middlewares.error_handler import register_error_handlers
from models import Category, Task, User
from routes.auth_routes import create_auth_blueprint
from routes.category_routes import create_category_blueprint
from routes.report_routes import create_report_blueprint
from routes.system_routes import register_system_routes
from routes.task_routes import create_task_blueprint
from routes.user_routes import create_user_blueprint
from services.auth_service import AuthService
from services.report_service import ReportService
from services.user_service import UserService


def create_app(settings=None):
    """Monta a aplicação. Sem settings, lê a configuração do ambiente e do .env."""
    logging.basicConfig(
        level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s'
    )
    settings = settings or load_settings()

    flask_app = Flask(__name__)
    flask_app.config['SECRET_KEY'] = settings.secret_key
    flask_app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_url
    # Os valores enviados ao banco não aparecem em logs nem em exceções.
    flask_app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'hide_parameters': True}

    if settings.cors_origins:
        CORS(flask_app, origins=list(settings.cors_origins))
    db.init_app(flask_app)
    register_error_handlers(flask_app, rollback=db.session.rollback)
    _register_routes(flask_app, settings)

    with flask_app.app_context():
        db.create_all()
    return flask_app


def _register_routes(flask_app, settings):
    auth_service = AuthService(User, settings.secret_key)
    user_service = UserService(User, Task)
    report_service = ReportService(Task, User, Category)
    auth = AuthMiddleware(auth_service)

    task_controller = TaskController(Task, User, Category, report_service)
    user_controller = UserController(User, Task, user_service)
    category_controller = CategoryController(Category, Task)
    report_controller = ReportController(User, report_service)

    register_system_routes(flask_app, SystemController())
    flask_app.register_blueprint(create_auth_blueprint(AuthController(auth_service)))
    flask_app.register_blueprint(create_task_blueprint(task_controller, auth))
    flask_app.register_blueprint(create_user_blueprint(user_controller, auth))
    flask_app.register_blueprint(create_category_blueprint(category_controller, auth))
    flask_app.register_blueprint(create_report_blueprint(report_controller, auth))


def __getattr__(name):
    """Cria `app` só quando alguém o pede (`from app import app`, `gunicorn app:app`).

    Assim, importar create_app em um teste não abre o banco real.
    """
    if name == 'app':
        globals()['app'] = create_app()
        return globals()['app']
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


if __name__ == '__main__':
    app_settings = load_settings()
    create_app(app_settings).run(
        host=app_settings.host, port=app_settings.port, debug=app_settings.debug
    )
